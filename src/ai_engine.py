#.\src\ai_engine.py

"""
MÓDULO: Motor de Inferencia (Side-Car Process) - DELISABORES
DESCRIPCIÓN: Pipeline de visión artificial aislado de la GUI. Ejecuta captura,
detección, reconocimiento y registro de entradas/salidas del personal.
"""

import os

# Silencia logs de TensorFlow (también al ejecutar el motor de forma directa).
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '3')

import cv2
import numpy as np
import time
import datetime
import unicodedata
import multiprocessing
from src.security_manager import SecurityManager
from src.persistence import PersistenceManager, DIAS_MAP

import psutil

# DeepFace se importa de forma perezosa: así la interfaz y la cámara abren
# rápido y el modelo pesado se carga con un aviso visible para el usuario.
DeepFace = None


def _get_deepface():
    global DeepFace
    if DeepFace is None:
        from deepface import DeepFace as _df
        DeepFace = _df
    return DeepFace

# CONFIGURACIÓN CENTRALIZADA
CONFIG = {
    "brightness_min": 45,
    "brightness_max": 235,
    "sharpness_min": 20,
    "face_size_ratio": 0.11,
    "skip_frames": 5,
    "enroll_dup_threshold": 0.78,
    "matching_level_threshold": 0.75,
    "presence_sim": 0.50,
    "cooldown_sec": 8,
    "absence_reset_sec": 10,
    "min_seconds_between_events": 15,
    "debug_mode": False
}

DEBUG_MODE = CONFIG["debug_mode"]


def _clean_text(text):
    """Elimina tildes y eñes para compatibilidad con OpenCV."""
    if not text:
        return ""
    return ''.join(
        c for c in unicodedata.normalize('NFD', text)
        if unicodedata.category(c) != 'Mn'
    ).replace('ñ', 'n').replace('Ñ', 'N').replace('á', 'a')


def _cosine_similarity(a, b):
    """Similitud coseno entre dos embeddings faciales."""
    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


_FACE_CASCADE = None


def _get_face_cascade():
    """Carga una sola vez el detector Haar de OpenCV (mucho más rápido que DeepFace por frame)."""
    global _FACE_CASCADE
    if _FACE_CASCADE is None:
        cascade_path = os.path.join(cv2.data.haarcascades,
                                    "haarcascade_frontalface_default.xml")
        _FACE_CASCADE = cv2.CascadeClassifier(cascade_path)
    return _FACE_CASCADE


def _detect_faces(gray):
    """Detección rápida de rostros para la vista previa de la cámara."""
    cascade = _get_face_cascade()
    if cascade.empty():
        return []
    return cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(80, 80))


def _represent_faces(frame):
    """
    Devuelve la lista de rostros detectados en el cuadro como
    [{"embedding": ndarray, "facial_area": dict, "face_confidence": float}]
    y una lista vacía si MediaPipe no detecta ningún rostro.

    IMPORTANTE: se usa align=False. Con align=True (el valor por defecto de
    DeepFace) la imagen se amplía con un borde negro y se entrega a MediaPipe
    en BGR; en ese formato MediaPipe no detecta el rostro y DeepFace, en modo
    tolerante, devuelve la IMAGEN COMPLETA (el fondo) como si fuera la cara.
    Eso producía vectores basura y el sistema no reconocía a nadie.
    """
    try:
        df = _get_deepface()
        results = df.represent(
            frame, model_name="ArcFace",
            detector_backend="mediapipe",
            enforce_detection=False,
            align=False,
        )
    except Exception as e:
        print(f"[ERROR REPRESENT] {e}")
        return []

    if not results:
        return []

    h, w = frame.shape[:2]
    valid = []
    for res in results:
        area = res.get("facial_area") or {}
        conf = float(res.get("face_confidence") or 0.0)
        w_f, h_f = int(area.get("w", 0)), int(area.get("h", 0))
        # Sin rostro detectado DeepFace devuelve todo el cuadro con confianza 0.
        if conf <= 0 or w_f <= 0 or h_f <= 0 or (w_f >= w - 2 and h_f >= h - 2):
            continue
        valid.append({
            "embedding": np.array(res["embedding"]),
            "facial_area": area,
            "face_confidence": conf,
        })
    return valid


def ai_camera_worker(mode, name, code, cargo, dias, result_queue, stop_event,
                     matching_threshold=None):
    """
    Worker de cámara para los modos 'enroll' y 'attendance'.

    En modo 'attendance' reconoce a los trabajadores registrados y decide
    automáticamente si la marcación corresponde a ENTRADA o SALIDA.
    """
    security = SecurityManager()
    persistence = PersistenceManager(security)

    threshold = float(matching_threshold) if matching_threshold is not None \
        else CONFIG["matching_level_threshold"]

    win_title = "DELISABORES | REGISTRO DE TRABAJADOR" if mode == "enroll" \
        else "DELISABORES | CONTROL DE ASISTENCIA"

    # En Windows, DirectShow abre la cámara bastante más rápido que el backend por defecto.
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap.release()
        cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        result_queue.put({
            "status": "error",
            "message": "No se pudo abrir la cámara.\nVerifique que esté conectada y que ninguna otra aplicación la esté usando."
        })
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)

    import threading

    # Ventana de carga inmediata: la cámara ya abrió, pero el modelo aún se está cargando.
    loading = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(loading, "CARGANDO MODELO DE RECONOCIMIENTO...", (40, 220),
                cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
    cv2.putText(loading, "Por favor espere unos segundos", (150, 260),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    cv2.imshow(win_title, loading)
    cv2.waitKey(1)
    result_queue.put({
        "status": "info",
        "message": "Cargando modelo de reconocimiento facial (puede tardar unos segundos)..."
    })

    load_state = {"done": False, "error": None}

    def _load_model():
        try:
            _get_deepface()
            dummy = np.zeros((480, 640, 3), dtype=np.uint8)
            DeepFace.represent(dummy, model_name="ArcFace",
                               detector_backend="mediapipe", enforce_detection=False,
                               align=False)
            load_state["done"] = True
        except Exception as exc:
            load_state["error"] = exc

    threading.Thread(target=_load_model, daemon=True).start()

    spinner = 0
    while not load_state["done"] and load_state["error"] is None and not stop_event.is_set():
        loading = np.zeros((480, 640, 3), dtype=np.uint8)
        puntos = "." * (spinner % 4)
        cv2.putText(loading, f"CARGANDO MODELO DE RECONOCIMIENTO{puntos}",
                    (40, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(loading, "La ventana se activara automaticamente al terminar",
                    (60, 260), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)
        cv2.imshow(win_title, loading)
        k = cv2.waitKey(200) & 0xFF
        if k == 27 or cv2.getWindowProperty(win_title, cv2.WND_PROP_VISIBLE) < 1:
            result_queue.put({"status": "cancelled"})
            cap.release()
            cv2.destroyAllWindows()
            return
        spinner += 1

    if stop_event.is_set():
        cap.release()
        cv2.destroyAllWindows()
        return

    if load_state["error"] is not None:
        result_queue.put({
            "status": "error",
            "message": f"No se pudo cargar el modelo de reconocimiento facial:\n{load_state['error']}"
        })
        cap.release()
        cv2.destroyAllWindows()
        return

    for _ in range(3):
        cap.read()

    enroll_vectors = []
    enroll_stage = 0
    stages_text = ["Mire al frente", "Giro leve a la izquierda", "Giro leve a la derecha"]
    last_capture_time = 0
    is_processing = False

    all_profiles = persistence.load_profiles()

    if mode == "attendance" and not all_profiles:
        result_queue.put({
            "status": "error",
            "message": "No hay trabajadores registrados. Registre al menos uno primero."
        })
        cap.release()
        cv2.destroyAllWindows()
        return

    already_marked = set()
    today_status = persistence.get_today_status_map() if mode == "attendance" else {}
    # Controla que una persona deba retirarse de la cámara antes de una nueva marcación.
    presence_state = {}
    COOLDOWN_SEC = CONFIG["cooldown_sec"]
    frame_counter = 0
    skip_frames = CONFIG["skip_frames"]
    last_time = time.time()

    status_bar_msg = "ESPERANDO ROSTRO..."
    status_bar_color = (255, 255, 255)

    while not stop_event.is_set():
        ret, frame = cap.read()
        if not ret:
            break

        display_frame = frame.copy()
        h, w = frame.shape[:2]
        key = cv2.waitKey(1) & 0xFF
        now_dt = datetime.datetime.now()

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        brightness = gray.mean()
        sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()

        light_ok = CONFIG["brightness_min"] < brightness < CONFIG["brightness_max"]
        sharp_ok = sharpness > CONFIG["sharpness_min"]

        face_ready = False
        faces = _detect_faces(gray)
        if len(faces) > 0 and max(f[2] for f in faces) > (w * CONFIG["face_size_ratio"]):
            face_ready = True

        if DEBUG_MODE:
            print(f"[FRAME {frame_counter}] Luz:{brightness:.1f} | Enfoque:{sharpness:.1f} | "
                  f"Rostros:{len(faces)} | "
                  f"Skip:{frame_counter % CONFIG['skip_frames']}")

        if not light_ok:
            status_color = (0, 165, 255)
            cv2.putText(display_frame, "ADVERTENCIA: POCA LUZ", (20, h-60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        elif not sharp_ok:
            status_color = (0, 165, 255)
            cv2.putText(display_frame, "ADVERTENCIA: ENFOQUE POBRE", (20, h-60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        else:
            status_color = (0, 255, 0) if face_ready else (0, 0, 255)

        cv2.ellipse(display_frame, (w//2, h//2),
                    (int(w*0.22), int(h*0.35)), 0, 0, 360, status_color, 2)

        # Reloj y fecha en pantalla
        fecha_txt = now_dt.strftime("%d/%m/%Y")
        hora_txt = now_dt.strftime("%H:%M:%S")
        dia_txt = DIAS_MAP[now_dt.weekday()].capitalize()
        cv2.putText(display_frame, f"{fecha_txt}  {hora_txt}  {dia_txt}",
                    (20, h - 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        # ---------------- REGISTRO / ENROLAMIENTO ----------------
        if mode == "enroll":
            if enroll_stage < 3:
                txt_stage = f"ETAPA {enroll_stage+1}/3: {stages_text[enroll_stage]}"
                cv2.putText(display_frame, txt_stage, (20, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
                cv2.putText(display_frame, f"TRABAJADOR: {_clean_text(name)}",
                            (20, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

                if face_ready:
                    cv2.putText(display_frame, "[PRESIONE ESPACIO PARA CAPTURAR]",
                                (w//2 - 190, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                    if key == ord(' ') and not is_processing:
                        is_processing = True
                        try:
                            detected = _represent_faces(frame)
                            if not detected:
                                raise RuntimeError("no se detecto el rostro")
                            emb = detected[0]["embedding"]

                            duplicate = False
                            if enroll_stage == 0:
                                for uid, data in all_profiles.items():
                                    stored = data.get("vector")
                                    if stored is None:
                                        stored = data.get(b"vector")
                                    if stored is not None:
                                        search_list = np.array(stored)
                                        if search_list.ndim == 1:
                                            search_list = [search_list]
                                        for v in search_list:
                                            sim = _cosine_similarity(emb, v)
                                            print(f"[DEBUG] Comparando con {uid}: Similitud = {sim:.4f}")
                                            if sim > CONFIG["enroll_dup_threshold"]:
                                                print(f"!!! POSIBLE DUPLICADO DETECTADO: {sim:.4f}")
                                                duplicate = True
                                                break
                                    if duplicate:
                                        break

                            if duplicate:
                                result_queue.put({"status": "duplicate"})
                                break
                            else:
                                enroll_vectors.append(emb)
                                enroll_stage += 1
                        except Exception as e:
                            print(f"Error técnico en represent: {e}")
                            result_queue.put({
                                "status": "info",
                                "message": "No se detectó el rostro. Acérquese, mire al frente "
                                           "y verifique la luz antes de volver a presionar ESPACIO."
                            })
                        is_processing = False
                else:
                    msg = "ACERQUESE O MEJORE LUZ" if not face_ready else "ESTABILICE LA CAMARA"
                    cv2.putText(display_frame, msg, (20, h-20),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            else:
                current_registry = persistence.load_profiles()
                final_vector = np.mean(enroll_vectors, axis=0).astype(np.float32)
                final_vector = final_vector / np.linalg.norm(final_vector)

                current_registry[str(code)] = {
                    "nombre": name,
                    "vector": final_vector,
                    "cargo": cargo or "Sin cargo",
                    "dias": list(dias) if dias else [],
                    "fecha_registro": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
                }
                if persistence.save_profiles(current_registry):
                    result_queue.put({
                        "status": "enrolled",
                        "nombre": name,
                        "codigo": str(code),
                        "cargo": cargo or "Sin cargo",
                    })
                    enroll_vectors = []
                    enroll_stage = 0
                else:
                    result_queue.put({
                        "status": "error",
                        "message": "No se pudo guardar el perfil biométrico."
                    })
                break

        # ---------------- CONTROL DE ASISTENCIA ----------------
        elif mode == "attendance":
            cv2.putText(display_frame, "DELISABORES · ENTRADAS Y SALIDAS",
                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
            cv2.putText(display_frame,
                        f"Matching Level minimo: {threshold*100:.0f}%",
                        (20, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 2)
            cv2.rectangle(display_frame, (0, h - 50), (w, h), (0, 0, 0), -1)

            try:
                for (x, y, w_f, h_f) in faces:
                    cv2.rectangle(display_frame, (x, y), (x + w_f, y + h_f), (0, 255, 0), 2)

                if len(faces) == 0:
                    status_bar_msg, status_bar_color = "CAMARA VACIA", (200, 200, 200)

                # El reconocimiento se hace sobre el cuadro completo con MediaPipe.
                # Recortar el rostro con Haar y usar "skip" producía embeddings
                # incompatibles con los guardados en el registro.
                if len(faces) > 0 and frame_counter % skip_frames == 0:
                    results = _represent_faces(frame)
                    if not results:
                        status_bar_msg = "ROSTRO NO DETECTADO · ACERQUESE O MEJORE LUZ"
                        status_bar_msg_color = (0, 165, 255)

                    for face_result in results:
                        emb = np.array(face_result["embedding"])
                        area = face_result.get("facial_area", {})
                        x = int(area.get("x", 0))
                        y = int(area.get("y", 0))
                        w_f = int(area.get("w", 0))
                        h_f = int(area.get("h", 0))

                        cv2.rectangle(display_frame, (x, y), (x + w_f, y + h_f), (0, 255, 0), 2)

                        best_dist, match_id, match_name = 0.0, None, None
                        # Mejor similitud sin exigir el umbral: sirve para saber si la
                        # persona sigue frente a la cámara aunque no se pueda marcar aún.
                        best_any, any_id = 0.0, None
                        match_cargo = "Sin cargo"
                        match_dias = []

                        for uid, data in all_profiles.items():
                            stored = data.get("vector") if data.get("vector") is not None \
                                else data.get(b"vector")
                            if stored is not None:
                                v_arr = np.array(stored)
                                vectors_to_check = v_arr if v_arr.ndim > 1 else [v_arr]
                                for v_vec in vectors_to_check:
                                    sim = _cosine_similarity(emb, v_vec)
                                    if sim > best_any:
                                        best_any = sim
                                        any_id = str(uid)
                                    if sim > threshold and sim > best_dist:
                                        best_dist = sim
                                        match_id = str(uid)
                                        match_name = data.get("nombre")
                                        match_cargo = data.get("cargo") or "Sin cargo"
                                        match_dias = data.get("dias") or []

                        now = time.time()

                        # NOTA: el control de presencia (last_seen) se actualiza
                        # DESPUÉS de evaluar la marcación, nunca antes. Si se
                        # actualizara antes, la diferencia de tiempo con el cuadro
                        # anterior sería siempre 0 y la SALIDA nunca se re-armaría.
                        if match_id:
                            clean_name = _clean_text(match_name)
                            ml_pct = round(float(best_dist) * 100, 1)
                            now = time.time()

                            # Una persona debe retirarse de la cámara y volver a aparecer
                            # para que se registre una nueva marcación (por ejemplo, la salida).
                            pstate = presence_state.setdefault(match_id, {
                                "armed": True, "last_seen": 0.0, "last_event": 0.0
                            })
                            previous_seen = pstate["last_seen"]
                            if not pstate["armed"] and previous_seen and \
                                    (now - previous_seen) > CONFIG["absence_reset_sec"]:
                                pstate["armed"] = True
                            pstate["last_seen"] = now

                            cv2.putText(display_frame, f"{clean_name} ({ml_pct:.1f}%)",
                                        (x, max(y - 10, 20)), cv2.FONT_HERSHEY_SIMPLEX,
                                        0.55, (0, 255, 0), 2)

                            state = today_status.get(match_id, {"entrada": None, "salida": None})
                            if not state.get("entrada"):
                                tipo = "ENTRADA"
                            elif not state.get("salida"):
                                tipo = "SALIDA"
                            else:
                                tipo = None

                            if tipo is None:
                                status_bar_msg = f"{clean_name} · JORNADA COMPLETADA"
                                status_bar_color = (255, 255, 0)
                            elif not pstate["armed"]:
                                entrada_txt = state.get("entrada") or ""
                                status_bar_msg = (f"{clean_name} · ENTRADA {entrada_txt} registrada. "
                                                  f"Retírese y vuelva para la SALIDA.")
                                status_bar_color = (255, 255, 0)
                            elif pstate["last_event"] and \
                                    (now - pstate["last_event"] < CONFIG["min_seconds_between_events"]):
                                restante = int(CONFIG["min_seconds_between_events"] - (now - pstate["last_event"]))
                                status_bar_msg = f"{clean_name} · Espere {restante}s para otra marcación"
                                status_bar_color = (255, 255, 0)
                            else:
                                success = persistence.log_attendance_event({
                                    "codigo": match_id,
                                    "nombre": match_name,
                                    "cargo": match_cargo,
                                    "matching_level": ml_pct,
                                }, tipo)

                                if success:
                                    if tipo == "ENTRADA":
                                        state["entrada"] = now_dt.strftime("%H:%M:%S")
                                    else:
                                        state["salida"] = now_dt.strftime("%H:%M:%S")
                                    today_status[match_id] = state
                                    already_marked.add(match_id)
                                    pstate["armed"] = False
                                    pstate["last_event"] = now

                                    hora = now_dt.strftime("%H:%M:%S")
                                    status_bar_msg = f"{tipo}: {clean_name} · {match_cargo} · ML {ml_pct:.1f}%"
                                    status_bar_color = (0, 255, 0) if tipo == "ENTRADA" else (0, 200, 255)
                                    print(f"[ASISTENCIA] {tipo} - {clean_name} - ML {ml_pct:.1f}%")

                                    result_queue.put({
                                        "status": "success",
                                        "tipo": tipo,
                                        "codigo": match_id,
                                        "nombre": match_name,
                                        "cargo": match_cargo,
                                        "matching_level": ml_pct,
                                        "hora": hora,
                                    })
                                else:
                                    status_bar_msg = f"Error al guardar: {clean_name}"
                                    status_bar_color = (0, 0, 255)

                            if match_dias and DIAS_MAP[now_dt.weekday()] not in match_dias:
                                status_bar_msg += " · DIA NO ASIGNADO"
                                status_bar_color = (0, 165, 255)
                        else:
                            status_bar_msg = "ROSTRO NO REGISTRADO"
                            status_bar_color = (0, 0, 255)

                        # PRESENCIA: si el rostro se parece a un trabajador (aunque
                        # esté por debajo del Matching Level mínimo), esa persona
                        # sigue dentro de la cámara. Se marca la última vez que se
                        # vio DESPUÉS de evaluar la marcación, para que la ausencia
                        # se mida desde el último avistamiento real y la SALIDA
                        # solo se re-arme cuando la persona se retira de verdad.
                        if any_id and best_any >= CONFIG["presence_sim"]:
                            p_any = presence_state.setdefault(any_id, {
                                "armed": True, "last_seen": now, "last_event": 0.0
                            })
                            p_any["last_seen"] = now

                cv2.putText(display_frame, status_bar_msg, (20, h - 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.75, status_bar_color, 2)
            except Exception as e:
                print(f"[ERROR ATTENDANCE] {e}")
                status_bar_msg = "ERROR DE RECONOCIMIENTO"
                status_bar_color = (0, 0, 255)
                cv2.putText(display_frame, status_bar_msg, (20, h - 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.75, status_bar_color, 2)

        cv2.imshow(win_title, display_frame)
        if key == 27 or cv2.getWindowProperty(win_title, cv2.WND_PROP_VISIBLE) < 1:
            result_queue.put({"status": "cancelled"})
            break

        if CONFIG["debug_mode"] and frame_counter % 10 == 0:
            now = time.time()
            delta = now - last_time
            fps = 10 / delta if delta > 0 else 0
            cpu = psutil.cpu_percent(interval=0.01)
            ram_mb = psutil.virtual_memory().used / 1024 / 1024
            print(f"[PERF] CPU:{cpu:.1f}% | RAM:{ram_mb:.0f}MB | FPS_REAL:{fps:.1f}")
            last_time = now
        frame_counter += 1

    cap.release()
    cv2.destroyAllWindows()
