# 03 · Referencia de módulos

Descripción técnica de cada archivo del proyecto, con sus funciones, constantes y valores reales.

## 1. `gui_app.py` — Interfaz y orquestador (~1 740 líneas)

Punto de entrada del sistema. Define la clase **`ReconApp(ctk.CTk)`**.

### 1.1 Infraestructura de la UI

| Método | Función |
|--------|---------|
| `__init__` / `_setup_ui` | Inicializa `SecurityManager`, `PersistenceManager`, tema activo (`self.T`), cola de resultados y sidebar. |
| `_create_sidebar` | Menú lateral: Dashboard, Registrar Trabajador, Control de Asistencia, Historial y Registros, Lista Mensual, Perfiles Biométricos, Chatbot de Ayuda, Tema y Colores, Salir. |
| `_clear_view` | Limpia la vista actual antes de mostrar otra. |
| `_label` / `_button` | Helpers que aplican automáticamente los colores del tema activo (`self.T`). |
| `_map_color` / `_text_override` | Mapean nombres de color (`success`, `danger`…) a la paleta; aplican el color de letra elegido. |
| `apply_theme(palette, text_color)` | Cambia la paleta en vivo, guarda la preferencia y repinta. |
| `_refresh_view` | Vuelve a dibujar la vista activa tras cambiar de tema. |
| `@_track_view` | Decorador que registra qué vista está abierta (y sus filtros) para refrescos correctos. |
| `_on_closing` | Cierra procesos de cámara y confirma la salida. |

### 1.2 Vistas (`show_*`)

| Método | Vista | Contenido principal |
|--------|-------|---------------------|
| `show_dashboard` | Dashboard | Tarjetas: trabajadores registrados, entradas, salidas, **en instalaciones**, último evento; línea **PERSONAS DENTRO**; accesos rápidos. |
| `show_enrollment` | Registrar Trabajador | Formulario (nombre, código, cargo, días, consentimiento) + `ABRIR CÁMARA DE REGISTRO`. |
| `show_live_attendance` | Control de Asistencia | Slider **Matching Level** (50–99 %, `lbl_ml`), botón INICIAR CÁMARA, `lbl_inside` con las personas dentro, consola de eventos. |
| `show_history` | Historial y Registros | Filtros fecha/cargo/código, tabla con 12 columnas, resumen y **Exportar a Excel**. |
| `show_monthly_list` | Lista Mensual | Selector de mes (últimos 24), tabla, resumen, personas dentro, exportación y bloque de seguridad (respaldo de llave + auditoría). |
| `show_profiles` | Perfiles Biométricos | Lista de registrados; **Editar** (cargo/días) y **Eliminar** con confirmación. |
| `show_chatbot` | DeliBot | Chat con respuestas por palabras clave. |
| `show_theme_settings` | Tema y Colores | 4 paletas + 8 colores de letra; se guardan en `data/meta/preferences.json`. |
| `show_admin_audit` | Auditoría | Tabla de acciones administrativas cifradas + exportación Excel. *(Definida, sin botón en el sidebar.)* |

### 1.3 Trabajadores de cámara

- `_launch_enroll_worker`, `_start_attendance_worker`, `_start_camera_worker(mode, data, threshold)`
  lanzan `multiprocessing.Process(target=ai_camera_worker, …)` con `result_queue` y `stop_event`.
- `_listen_for_result(proc)` / `_finalize_worker(proc)` consumen la cola y limpian al terminar.
- `_handle_worker_result(res)` procesa los estados: `success` (ENTRADA/SALIDA),
  `enrolled`, `duplicate`, `error`, `cancelled`, `info` — refrescando Dashboard,
  "personas dentro" y la consola.

### 1.4 Chatbot DeliBot

- `_normalize_question` pasa a minúsculas y quita tildes.
- `_get_bot_reply` aplica ~17 reglas por palabras clave (saludo, registro, matching,
  entrada/salida, historial, mensual, perfiles, dashboard, significado de columnas,
  cargo, días, cámara, exportar, seguridad, tema, personas dentro, gracias, ayuda)
  y responde con un mensaje por defecto que lista los temas disponibles.

### 1.5 Exportación y seguridad en la GUI

- `_export_history_to_excel`, `_export_monthly_to_excel`, `_export_audit_to_excel`
  usan `pandas.to_excel(engine="openpyxl")`.
- `_handle_key_backup` / `_handle_key_restore` exportan/restauran la llave maestra
  con contraseña (`.vault`, PBKDF2).

---

## 2. `src/ai_engine.py` — Motor de reconocimiento

### 2.1 Configuración (`CONFIG`)

| Clave | Valor | Significado |
|-------|-------|-------------|
| `brightness_min` / `brightness_max` | 45 / 235 | Rango de brillo aceptable (media de grises). |
| `sharpness_min` | 20 | Varianza mínima del Laplaciano (nitidez). |
| `face_size_ratio` | 0.11 | Tamaño mínimo de la cara (fracción del ancho del cuadro). |
| `skip_frames` | 5 | Reconocimiento cada 5 cuadros. |
| `enroll_dup_threshold` | 0.78 | Similitud mínima para considerar que un rostro ya existe. |
| `matching_level_threshold` | 0.75 | Matching Level por defecto (75 %). |
| `presence_sim` | 0.50 | Similitud para considerar que la persona sigue presente. |
| `cooldown_sec` | 8 | Enfriamiento general. |
| `absence_reset_sec` | 10 | Segundos de ausencia para re-armar la SALIDA. |
| `min_seconds_between_events` | 15 | Segundos mínimos entre dos marcaciones. |
| `debug_mode` | `False` | Telemetría CPU/RAM/FPS cada 10 cuadros. |

### 2.2 Funciones

| Función | Descripción |
|---------|-------------|
| `_get_deepface()` | Import perezoso de DeepFace (la UI y la cámara abren rápido; el modelo pesado se carga después). |
| `_clean_text(text)` | Quita tildes/ñes para comparaciones y textos en pantalla. |
| `_cosine_similarity(a, b)` | Similitud coseno entre dos vectores (0–1). |
| `_get_face_cascade()` / `_detect_faces(gray)` | Carga única del clasificador Haar para la previa rápida. |
| `_represent_faces(frame)` | **Núcleo del reconocimiento**: `DeepFace.represent(ArcFace, mediapipe, align=False, enforce_detection=False)` y validación del resultado. Devuelve `[]` si no hay rostro válido. |
| `ai_camera_worker(mode, name, code, cargo, dias, result_queue, stop_event, matching_threshold)` | Proceso de cámara con dos modos: `enroll` y `attendance`. |
| `_warm_model` (hilo interno) | Precarga ArcFace mientras se muestra el spinner de carga. |

### 2.3 `_represent_faces` — por qué `align=False`

Con `align=True` (valor por defecto de DeepFace):

1. la imagen se amplía con un **borde negro** y llega a MediaPipe en **BGR**;
2. en ese formato MediaPipe **no detecta el rostro** (verificado: 0 caras);
3. DeepFace en modo tolerante devuelve **la imagen completa con confianza 0**;
4. el sistema calculaba un vector del **fondo** → nunca coincidía con los perfiles.

Con `align=False` la detección funciona (1 cara, confianza ≈ 0.89) y `_represent_faces`
**además valida** que la caja no sea el cuadro completo y que la confianza sea > 0,
descartando cualquier vector basura. Registro, asistencia y duplicados usan la misma
función para garantizar vectores compatibles.

### 2.4 Modo `enroll` (registro)

- Requiere consentimiento y 3 etapas: `Mire al frente` → `Giro leve a la izquierda`
  → `Giro leve a la derecha` (captura con **ESPACIO** solo si `face_ready`).
- **Etapa 1**: compara contra todos los perfiles; si `sim > 0.78` → `{"status": "duplicate"}`.
- Vector final = **media de los 3 embeddings, normalizada (L2)**.
- Guarda `{nombre, vector, cargo, dias, fecha_registro}` con clave = código.

### 2.5 Modo `attendance` (asistencia)

Ver [05 · Flujo de asistencia](05-asistencia.md) para la lógica completa.

- Precarga `today_status` (`get_today_status_map`) y `already_marked`.
- Calidad de imagen: brillo, nitidez, tamaño de cara (elipse guía roja/verde).
- Mensajes de estado: `ESPERANDO ROSTRO…`, `CAMARA VACIA`, `ROSTRO NO REGISTRADO`,
  `ROSTRO NO DETECTADO · ACERQUESE O MEJORE LUZ`, `JORNADA COMPLETADA`,
  `DIA NO ASIGNADO`, `Espere Ns para otra marcación`.

---

## 3. `src/persistence.py` — Capa de datos (~537 líneas)

### 3.1 Rutas

| Atributo | Archivo |
|----------|---------|
| `profiles_path` | `data/profiles/encrypted_registry.bin` |
| `employee_log_path` | `data/attendance/employee_log.csv` |
| `log_path` | `data/attendance/master_log.csv` *(legado)* |
| `audit_path` | `data/meta/admin_audit.bin` |

### 3.2 Perfiles biométricos

| Función | Descripción |
|---------|-------------|
| `load_profiles()` | Descifra + `msgpack.unpackb` → `{codigo: {nombre, vector, cargo, dias, fecha_registro}}` (o `{}`). |
| `save_profiles(dict)` | Normaliza (vector a lista, `dias` a lista, cargo por defecto *"Sin cargo"*), empaqueta y cifra. |
| `update_profile_metadata(code, cargo, dias)` | Edita cargo/días **sin tocar el vector**. |
| `delete_profile(code)` | Elimina el perfil y reescribe el archivo cifrado. |
| `get_cargos()` | Unión ordenada de cargos de perfiles y del log. |

### 3.3 Eventos de asistencia

| Función | Descripción |
|---------|-------------|
| `log_attendance_event(employee_data, tipo_evento)` | Append-only a `employee_log.csv`; valida `tipo ∈ {ENTRADA, SALIDA}`, **rechaza duplicados** (mismo código + fecha + tipo) y firma cada fila con HMAC. Retorna `True/False`. |
| `_read_employee_events()` | Lee el CSV y **recalcula la firma por fila** → columna `integrity_ok`. |
| `get_today_status_map()` | `{codigo: {"entrada": hora, "salida": hora}}` del día. |
| `get_daily_history(fecha, código, cargo)` | DataFrame **agregado por (fecha, código)** con 12 columnas (ver [07 · Datos](07-datos.md)). |
| `get_people_inside()` | Lista `{codigo, nombre, cargo, hora_entrada}` de quienes hoy cuya última marcación es ENTRADA. |
| `get_dashboard_stats()` | `{empleados, entradas, salidas, en_instalaciones, dentro, ultimo_evento}`. |

### 3.4 Auditoría y telemetría

| Función | Descripción |
|---------|-------------|
| `log_admin_action(event_type, target_id, description)` | Añade una entrada cifrada a `admin_audit.bin` (usuario `Admin_Local`). |
| `get_admin_audit_logs()` | Devuelve la lista descifrada de acciones. |
| `get_system_telemetry()` | `{biometria, logs, integridad}` con tamaños en KB. |

---

## 4. `src/security_manager.py` — Núcleo criptográfico (~114 líneas)

Clase **`SecurityManager(key_path=None)`**; la llave por defecto vive en
`data/security/secret.key`.

| Método | Descripción |
|--------|-------------|
| `_initialize_key()` | Lee `secret.key` si existe; si no, la genera con `Fernet.generate_key()` y la escribe. |
| `encrypt_data(bytes)` / `decrypt_data(bytes)` | Cifrado simétrico **Fernet** (autenticado). |
| `_derive_key_from_password(password, salt)` | **PBKDF2-HMAC-SHA256**, 32 bytes, **100 000 iteraciones**. |
| `export_key_backup(password, path)` | `salt(16) + Fernet(llave)` → archivo `.vault`. |
| `import_key_backup(password, path)` | Verifica contraseña, **sobrescribe `secret.key`** y actualiza el cifrador en memoria. |

Las firmas **HMAC-SHA256** de los eventos las genera `PersistenceManager`
(usa la misma llave maestra) — ver [04 · Seguridad](04-seguridad.md).

---

## 5. `src/theme.py` — Temas y colores (~181 líneas)

- **`THEMES`**: 4 paletas — `oscuro`, `claro` (blanco), `calido`, `frio` — con 22
  claves de color cada una (`sidebar`, `primary`, `gold`, `text`, `card`, `success`,
  `danger`, `warning`, `info`, `neutral`, `button_text`, …).
- **`TEXT_COLORS`**: 8 opciones de letra — auto, Blanco, Negro, Azul, Verde,
  Dorado, Rojo, Gris.
- `load_prefs()` / `save_prefs()`: preferencias en `data/meta/preferences.json`
  (`{"palette": ..., "text_color": ...}`), con validación y valores por defecto.
- `build_theme(palette, text_color)`: devuelve el diccionario del tema activo;
  si el color de letra no es `auto`, sobrescribe `theme["text"]`.

---

## 6. Archivos complementarios

| Archivo | Descripción |
|---------|-------------|
| `recover_class.py` | CLI heredada del prototipo académico: lista y restaura "materias" ocultas de `data/meta/classes.json` y registra la acción en auditoría. No forma parte del flujo de DELISABORES. |
| `iniciar_delisabores.bat` | Lanzador de Windows: usa `venv\Scripts\python.exe` si existe; si no, `python` del sistema; pausa si hay error. |
| `src/__init__.py` | Marcador de paquete. |

Continuar → [04 · Seguridad y cifrado](04-seguridad.md)
