# src/persistence.py
"""
Capa de persistencia local para DELISABORES.

Orquesta la escritura/lectura de:
  * Perfiles biométricos cifrados (AES-256 / Fernet + Msgpack).
  * Eventos de entrada y salida del personal (CSV append-only con HMAC-SHA256).
  * Auditoría administrativa cifrada.

El diseño mantiene el principio append-only para los registros de asistencia,
de modo que cada marcación (entrada o salida) es inmutable y verificable.
"""

import msgpack
import msgpack_numpy as m
import os
import pandas as pd
import hmac
import hashlib
from datetime import datetime
import numpy as np


m.patch()

# Rutas absolutas basadas en la ubicación del proyecto, para que la aplicación
# funcione igual sin importar desde qué carpeta se ejecute.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

# Días en español usados en toda la aplicación.
DIAS_SEMANA = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
DIAS_MAP = {
    0: "lunes",
    1: "martes",
    2: "miercoles",
    3: "jueves",
    4: "viernes",
    5: "sabado",
    6: "domingo",
}

EMPLOYEE_LOG_COLUMNS = [
    "timestamp", "fecha", "dia", "hora", "codigo_empleado",
    "nombre", "cargo", "tipo_evento", "matching_level", "signature"
]


class PersistenceManager:
    """
    Gestiona la persistencia con capas de seguridad HMAC y cifrado AES.
    """

    def __init__(self, security_manager):
        """Inicializa rutas de archivos, instancia el gestor criptográfico y asegura la creación de directorios."""
        self.sm = security_manager

        self.profiles_path = os.path.join(DATA_DIR, 'profiles', 'encrypted_registry.bin')
        self.employee_log_path = os.path.join(DATA_DIR, 'attendance', 'employee_log.csv')
        # Ruta legada conservada para no perder los datos del prototipo anterior.
        self.log_path = os.path.join(DATA_DIR, 'attendance', 'master_log.csv')
        self.audit_path = os.path.join(DATA_DIR, 'meta', 'admin_audit.bin')

        for path in [self.profiles_path, self.employee_log_path, self.audit_path]:
            os.makedirs(os.path.dirname(path), exist_ok=True)

    # ------------------------------------------------------------------
    # PERFILES BIOMÉTRICOS
    # ------------------------------------------------------------------
    def load_profiles(self):
        """Descifra y deserializa el registro biométrico desde encrypted_registry.bin."""
        if not os.path.exists(self.profiles_path):
            return {}
        try:
            with open(self.profiles_path, 'rb') as f:
                encrypted_data = f.read()
            decrypted_data = self.sm.decrypt_data(encrypted_data)
            return msgpack.unpackb(decrypted_data, raw=False)
        except Exception as e:
            print(f"[ERROR PERSISTENCE] No se pudo cargar biometría: {e}")
            return {}

    def save_profiles(self, profiles_dict):
        """Serializa los perfiles (vector, nombre, cargo y días) y los persiste cifrados."""
        serializable_profiles = {}
        for uid, data in profiles_dict.items():
            vector = data.get("vector")
            if isinstance(vector, np.ndarray):
                vector_lista = vector.tolist()
            else:
                vector_lista = vector

            dias = data.get("dias", [])
            if dias is None:
                dias = []

            serializable_profiles[str(uid)] = {
                "nombre": data.get("nombre", ""),
                "vector": vector_lista,
                "fecha_registro": data.get(
                    "fecha_registro",
                    datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
                ),
                "cargo": data.get("cargo", "Sin cargo") or "Sin cargo",
                "dias": list(dias),
            }

        try:
            packed_data = msgpack.packb(serializable_profiles)
            encrypted_data = self.sm.encrypt_data(packed_data)
            with open(self.profiles_path, 'wb') as f:
                f.write(encrypted_data)
            return True
        except Exception as e:
            print(f"[ERROR PERSISTENCE] No se pudo guardar biometría: {e}")
            return False

    def update_profile_metadata(self, code, cargo=None, dias=None):
        """Actualiza cargo y/o días laborables de un perfil sin alterar su vector biométrico."""
        profiles = self.load_profiles()
        code = str(code)
        if code not in profiles:
            return False
        if cargo is not None:
            profiles[code]["cargo"] = cargo or "Sin cargo"
        if dias is not None:
            profiles[code]["dias"] = list(dias)
        return self.save_profiles(profiles)

    def delete_profile(self, student_code):
        """Elimina un perfil biométrico del diccionario en memoria y reescribe el archivo cifrado."""
        profiles = self.load_profiles()
        if student_code in profiles:
            del profiles[student_code]
            self.save_profiles(profiles)
            return True
        return False

    def get_cargos(self):
        """Devuelve la lista ordenada de cargos existentes en perfiles e historial."""
        profiles = self.load_profiles()
        cargos = {
            (info.get("cargo") or "Sin cargo")
            for info in profiles.values()
        }
        events = self._read_employee_events()
        if not events.empty:
            cargos.update(events['cargo'].dropna().astype(str).unique().tolist())
        return sorted(cargos)

    # ------------------------------------------------------------------
    # ASISTENCIA DEL PERSONAL (ENTRADAS Y SALIDAS)
    # ------------------------------------------------------------------
    def _generate_event_signature(self, timestamp, codigo, tipo_evento):
        """Firma HMAC-SHA256 de un evento de asistencia."""
        payload = f"{timestamp}|{codigo}|{tipo_evento}"
        return hmac.new(self.sm.key, payload.encode(), hashlib.sha256).hexdigest()

    def _empty_events_frame(self):
        return pd.DataFrame(columns=EMPLOYEE_LOG_COLUMNS + ["integrity_ok"])

    def _read_employee_events(self):
        """Lee el CSV de eventos y verifica la firma HMAC de cada fila."""
        if not os.path.exists(self.employee_log_path) or os.path.getsize(self.employee_log_path) == 0:
            return self._empty_events_frame()

        try:
            df = pd.read_csv(self.employee_log_path, dtype={'codigo_empleado': str})
            if df.empty:
                return self._empty_events_frame()

            if 'signature' not in df.columns:
                df['integrity_ok'] = True
                return df

            def verify(row):
                try:
                    if pd.isna(row['signature']):
                        return False
                    expected = self._generate_event_signature(
                        row['timestamp'], row['codigo_empleado'], row['tipo_evento']
                    )
                    return hmac.compare_digest(str(row['signature']), expected)
                except Exception:
                    return False

            df['integrity_ok'] = df.apply(verify, axis=1)
            return df
        except Exception as e:
            print(f"[ERROR PERSISTENCE] No se pudo leer el historial: {e}")
            return self._empty_events_frame()

    def log_attendance_event(self, employee_data, tipo_evento):
        """
        Registra una marcación (ENTRADA o SALIDA) en modo append-only.

        employee_data debe incluir: codigo, nombre, cargo y matching_level.
        Retorna True si el evento se guardó.
        """
        tipo_evento = str(tipo_evento).upper()
        if tipo_evento not in ("ENTRADA", "SALIDA"):
            return False

        codigo = str(employee_data['codigo'])
        now = datetime.now()
        fecha = now.strftime("%Y-%m-%d")

        # Evita duplicar el mismo tipo de evento en el mismo día.
        existing = self._read_employee_events()
        if not existing.empty:
            same = existing[
                (existing['codigo_empleado'].astype(str) == codigo) &
                (existing['fecha'] == fecha) &
                (existing['tipo_evento'] == tipo_evento)
            ]
            if not same.empty:
                return False

        timestamp = now.isoformat()
        row = {
            'timestamp': timestamp,
            'fecha': fecha,
            'dia': DIAS_MAP[now.weekday()],
            'hora': now.strftime("%H:%M:%S"),
            'codigo_empleado': codigo,
            'nombre': employee_data.get('nombre', ''),
            'cargo': employee_data.get('cargo', 'Sin cargo') or 'Sin cargo',
            'tipo_evento': tipo_evento,
            'matching_level': float(employee_data.get('matching_level', 0)),
        }
        row['signature'] = self._generate_event_signature(timestamp, codigo, tipo_evento)

        file_has_data = os.path.exists(self.employee_log_path) and os.path.getsize(self.employee_log_path) > 0
        pd.DataFrame([row]).to_csv(
            self.employee_log_path,
            mode='a',
            index=False,
            header=not file_has_data
        )
        return True

    def get_today_status_map(self):
        """
        Retorna un mapa {codigo: {"entrada": hora|None, "salida": hora|None}}
        con las marcaciones del día actual.
        """
        df = self._read_employee_events()
        if df.empty:
            return {}

        today = datetime.now().strftime("%Y-%m-%d")
        today_df = df[df['fecha'] == today]
        result = {}
        for code, group in today_df.groupby('codigo_empleado'):
            entradas = group[group['tipo_evento'] == 'ENTRADA']
            salidas = group[group['tipo_evento'] == 'SALIDA']
            result[str(code)] = {
                "entrada": entradas.iloc[0]['hora'] if not entradas.empty else None,
                "salida": salidas.iloc[-1]['hora'] if not salidas.empty else None,
            }
        return result

    def get_daily_history(self, date_query="", code_query="", cargo_query="Todos"):
        """
        Construye el historial diario agregado por empleado:
        fecha, día, nombre, cargo, hora de entrada, hora de salida y matching level.
        """
        df = self._read_employee_events()
        if df.empty:
            return pd.DataFrame(columns=[
                "fecha", "dia", "codigo_empleado", "nombre", "cargo",
                "hora_entrada", "hora_salida", "matching_level",
                "matching_entrada", "matching_salida", "horas_trabajadas",
                "integrity_ok"
            ])

        if date_query:
            df = df[df['fecha'].astype(str).str.contains(str(date_query))]
        if code_query:
            df = df[df['codigo_empleado'].astype(str).str.contains(str(code_query))]
        if cargo_query and cargo_query != "Todos":
            df = df[df['cargo'] == cargo_query]

        if df.empty:
            return pd.DataFrame(columns=[
                "fecha", "dia", "codigo_empleado", "nombre", "cargo",
                "hora_entrada", "hora_salida", "matching_level",
                "matching_entrada", "matching_salida", "horas_trabajadas",
                "integrity_ok"
            ])

        rows = []
        for (fecha, code), group in df.groupby(['fecha', 'codigo_empleado']):
            group = group.sort_values('timestamp')
            entradas = group[group['tipo_evento'] == 'ENTRADA']
            salidas = group[group['tipo_evento'] == 'SALIDA']

            hora_entrada = entradas.iloc[0]['hora'] if not entradas.empty else ""
            hora_salida = salidas.iloc[-1]['hora'] if not salidas.empty else ""
            ml_entrada = float(entradas.iloc[0]['matching_level']) if not entradas.empty else None
            ml_salida = float(salidas.iloc[-1]['matching_level']) if not salidas.empty else None

            ml_values = [v for v in (ml_entrada, ml_salida) if v is not None]
            matching_level = max(ml_values) if ml_values else 0.0

            horas_trabajadas = ""
            if hora_entrada and hora_salida:
                try:
                    t_in = datetime.strptime(hora_entrada, "%H:%M:%S")
                    t_out = datetime.strptime(hora_salida, "%H:%M:%S")
                    delta = (t_out - t_in).total_seconds() / 3600
                    if delta >= 0:
                        horas_trabajadas = f"{delta:.2f} h"
                except Exception:
                    pass

            last = group.iloc[-1]
            rows.append({
                "fecha": fecha,
                "dia": last['dia'],
                "codigo_empleado": code,
                "nombre": last['nombre'],
                "cargo": last['cargo'],
                "hora_entrada": hora_entrada,
                "hora_salida": hora_salida,
                "matching_level": matching_level,
                "matching_entrada": ml_entrada,
                "matching_salida": ml_salida,
                "horas_trabajadas": horas_trabajadas,
                "integrity_ok": bool(group['integrity_ok'].all()),
            })

        history = pd.DataFrame(rows)
        if not history.empty:
            history = history.sort_values(
                by=['fecha', 'hora_entrada'], ascending=[False, False]
            )
        return history

    def get_people_inside(self):
        """
        Devuelve las personas que están actualmente dentro de las instalaciones:
        aquellas cuya última marcación de hoy fue una ENTRADA (entraron y aún no han salido).
        """
        df = self._read_employee_events()
        if df.empty:
            return []

        today = datetime.now().strftime("%Y-%m-%d")
        today_df = df[df['fecha'] == today]
        if today_df.empty:
            return []

        inside = []
        for code, group in today_df.groupby('codigo_empleado'):
            group = group.sort_values('timestamp')
            last = group.iloc[-1]
            if last['tipo_evento'] != 'ENTRADA':
                continue

            entrada_row = group[group['tipo_evento'] == 'ENTRADA'].iloc[0]
            inside.append({
                "codigo": str(code),
                "nombre": last['nombre'],
                "cargo": last['cargo'],
                "hora_entrada": entrada_row['hora'],
            })
        return inside

    def get_dashboard_stats(self):
        """Estadísticas rápidas para el dashboard de DELISABORES."""
        profiles = self.load_profiles()
        today = datetime.now().strftime("%Y-%m-%d")
        df = self._read_employee_events()

        if df.empty:
            return {
                "empleados": len(profiles),
                "entradas": 0,
                "salidas": 0,
                "en_instalaciones": 0,
                "dentro": [],
                "ultimo_evento": "Sin registros",
            }

        today_df = df[df['fecha'] == today]
        entradas = set(today_df[today_df['tipo_evento'] == 'ENTRADA']['codigo_empleado'].astype(str))
        salidas = set(today_df[today_df['tipo_evento'] == 'SALIDA']['codigo_empleado'].astype(str))
        dentro = self.get_people_inside()

        ultimo_evento = "Sin registros"
        if not today_df.empty:
            last = today_df.sort_values('timestamp').iloc[-1]
            ultimo_evento = f"{last['nombre']} · {last['tipo_evento']} · {last['hora']}"

        return {
            "empleados": len(profiles),
            "entradas": len(entradas),
            "salidas": len(salidas),
            "en_instalaciones": len(dentro),
            "dentro": dentro,
            "ultimo_evento": ultimo_evento,
        }

    # ------------------------------------------------------------------
    # COMPATIBILIDAD CON EL PROTOTIPO ANTERIOR
    # ------------------------------------------------------------------
    def _generate_signature(self, row_dict):
        """Firma del log legado de asistencia académica."""
        payload = f"{row_dict['timestamp']}|{row_dict['codigo_estudiante']}|{row_dict['clase_id']}"
        return hmac.new(self.sm.key, payload.encode(), hashlib.sha256).hexdigest()

    def get_attendance_data(self):
        """Carga y verifica el log legado (master_log.csv)."""
        if not os.path.exists(self.log_path) or os.path.getsize(self.log_path) == 0:
            return pd.DataFrame()
        try:
            df = pd.read_csv(self.log_path, dtype={'codigo_estudiante': str, 'clase_id': str})
            if 'signature' not in df.columns:
                df['integrity_ok'] = True
                return df

            def verify(row):
                try:
                    if pd.isna(row['signature']):
                        return False
                    expected = self._generate_signature(row)
                    return hmac.compare_digest(str(row['signature']), expected)
                except Exception:
                    return False

            df['integrity_ok'] = df.apply(verify, axis=1)
            return df
        except Exception as e:
            print(f"[ERROR PERSISTENCE] Error en reporte legado: {e}")
            return pd.DataFrame()

    def log_attendance(self, student_data):
        """Registro legado (se conserva para no romper scripts anteriores)."""
        if os.path.exists(self.log_path) and os.path.getsize(self.log_path) > 0:
            try:
                df = pd.read_csv(self.log_path, usecols=['codigo_estudiante', 'clase_id', 'timestamp'])
                current_date = datetime.now().strftime('%Y-%m-%d')
                mask = (df['codigo_estudiante'] == str(student_data['codigo'])) & \
                       (df['clase_id'] == str(student_data['clase_id'])) & \
                       (df['timestamp'].str.contains(current_date))
                if mask.any():
                    return False
            except Exception:
                pass

        row = {
            'timestamp': datetime.now().isoformat(),
            'codigo_estudiante': str(student_data['codigo']),
            'nombre': student_data['nombre'],
            'confianza_score': student_data['confianza'],
            'clase_id': str(student_data['clase_id']),
            'clase_nombre': student_data.get('clase_nombre', 'N/A'),
            'sesion_id': student_data.get('session_id', datetime.now().strftime('%Y-%m-%d'))
        }
        row['signature'] = self._generate_signature(row)
        pd.DataFrame([row]).to_csv(
            self.log_path, mode='a', index=False,
            header=not os.path.exists(self.log_path)
        )
        return True

    def get_already_marked_today(self, active_class_id):
        """Compatibilidad: códigos ya marcados hoy en una clase del log legado."""
        df = self.get_attendance_data()
        if df.empty:
            return set()
        current_date = datetime.now().strftime('%Y-%m-%d')
        try:
            mask = (df['clase_id'] == str(active_class_id)) & (df['timestamp'].str.contains(current_date))
            return set(df.loc[mask, 'codigo_estudiante'].astype(str).unique())
        except Exception:
            return set()

    # ------------------------------------------------------------------
    # AUDITORÍA (CONFIDENCIALIDAD)
    # ------------------------------------------------------------------
    def log_admin_action(self, event_type, target_id, description):
        """Añade una acción administrativa al log cifrado."""
        audit_data = self.get_admin_audit_logs()
        new_entry = {
            'timestamp': datetime.now().isoformat(),
            'admin_user': 'Admin_Local',
            'event_type': str(event_type),
            'target_id': str(target_id),
            'description': str(description)
        }
        audit_data.append(new_entry)
        try:
            packed = msgpack.packb(audit_data, use_bin_type=True)
            encrypted = self.sm.encrypt_data(packed)
            with open(self.audit_path, 'wb') as f:
                f.write(encrypted)
        except Exception as e:
            print(f"[ERROR PERSISTENCE] Fallo en log administrativo: {e}")

    def get_admin_audit_logs(self):
        """Lee y descifra el contenedor binario de auditoría."""
        if not os.path.exists(self.audit_path):
            return []
        try:
            with open(self.audit_path, 'rb') as f:
                enc = f.read()
            dec = self.sm.decrypt_data(enc)
            return msgpack.unpackb(dec, raw=False)
        except Exception:
            return []

    # ------------------------------------------------------------------
    # TELEMETRÍA
    # ------------------------------------------------------------------
    def get_system_telemetry(self):
        """Calcula pesos de archivos y verifica la existencia de estructuras críticas."""
        def get_size(path):
            return f"{os.path.getsize(path)/1024:.1f} KB" if os.path.exists(path) else "0 B"

        profiles = self.load_profiles()
        return {
            "biometria": {
                "rostros_registrados": len(profiles),
                "peso_base_datos": get_size(self.profiles_path)
            },
            "logs": {
                "asistencia": get_size(self.employee_log_path),
                "auditoria": get_size(self.audit_path)
            },
            "integridad": {
                "registry_ok": os.path.exists(self.profiles_path),
                "classes_ok": True,
                "logs_ok": os.path.exists(self.employee_log_path)
            }
        }
