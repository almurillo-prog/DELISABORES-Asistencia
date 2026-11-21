# 02 · Arquitectura general

## 1. Visión general

DELISABORES es una aplicación **monolítica local** en Python: una interfaz gráfica
(CustomTkinter) orquesta un motor de visión artificial (OpenCV + DeepFace/MediaPipe)
y una capa de persistencia cifrada. No hay servidor, ni base de datos externa, ni
conexión a internet en tiempo de ejecución.

```text
┌──────────────────────────────────────────────────────────────────────┐
│                        gui_app.py (ReconApp)                        │
│  Interfaz CustomTkinter · Temas · Chatbot · Exportación Excel       │
│  Hilos/Procesos: enrole y asistencia corren FUERA del hilo de UI    │
└───────────────┬──────────────────────────────┬───────────────────────┘
                │ multiprocessing.Queue        │ llamadas directas
                ▼                              ▼
┌───────────────────────────┐    ┌─────────────────────────────────────┐
│      src/ai_engine.py     │    │        src/persistence.py           │
│  Cámara (OpenCV 640×480)  │───▶│  Perfiles msgpack + CSV append-only │
│  Detección MediaPipe      │    │  Historial, dashboard, auditoría    │
│  Embeddings ArcFace       │    │  Firmas HMAC-SHA256                 │
│  Lógica ENTRADA/SALIDA    │    └──────────────┬──────────────────────┘
└───────────────────────────┘                   │
                                                ▼
                                 ┌─────────────────────────────────────┐
                                 │     src/security_manager.py         │
                                 │  Fernet (AES) · PBKDF2 · respaldo   │
                                 │  Llave: data/security/secret.key    │
                                 └─────────────────────────────────────┘
```

## 2. Componentes

| Componente | Archivo | Responsabilidad |
|------------|---------|-----------------|
| **Interfaz / orquestador** | `gui_app.py` (~1 740 líneas) | Ventanas, navegación, temas, chatbot, exportación, lanzamiento de trabajadores. |
| **Motor de IA** | `src/ai_engine.py` | Captura de cámara, detección de rostros, extracción de vectores, matching y lógica de marcación. |
| **Persistencia** | `src/persistence.py` | Registro biométrico cifrado, log de asistencia, estadísticas, auditoría e integridad. |
| **Seguridad** | `src/security_manager.py` | Generación/carga de la llave maestra, cifrado Fernet, respaldo/importación con contraseña. |
| **Temas** | `src/theme.py` | 4 paletas de color, 8 colores de letra y preferencias persistentes. |

## 3. Flujo de datos

### 3.1 Registro de un trabajador (`enroll`)

```text
Formulario (nombre, código, cargo, días, consentimiento)
        │
        ▼
ai_camera_worker("enroll")  ── 3 capturas con ESPACIO (frente, izquierda, derecha)
        │      · Etapa 1: detección de duplicado (similitud > 78 % → se rechaza)
        │      · Valida brillo, nitidez y tamaño de la cara
        ▼
Vector final = media(L2-normalizada) de los 3 embeddings ArcFace
        ▼
persistence.save_profiles()  →  msgpack  →  cifrado Fernet
        ▼
data/profiles/encrypted_registry.bin
```

### 3.2 Control de asistencia (`attendance`)

```text
Cámara (30 FPS, 640×480)
        │  cada 5º cuadro (skip_frames = 5)
        ▼
_validar calidad (brillo 45–235 · nitidez > 20 · cara ≥ 11 % del ancho)
        │
        ▼
Haar (previa) ──► _represent_faces() con align=False ──► embeddings válidos
        │
        ▼
Comparación coseno contra todos los perfiles
        │   · similitud ≥ Matching Level (75 % por defecto) → match
        │   · similitud ≥ 50 % → la persona sigue "presente"
        ▼
Lógica ENTRADA/SALIDA (estado del día + presencia + cooldown)
        │
        ▼
persistence.log_attendance_event()  →  fila firmada (HMAC) en employee_log.csv
        │
        ▼
{"status": "success", tipo, codigo, nombre, cargo, matching_level, hora}
        │  (multiprocessing.Queue)
        ▼
gui_app._handle_worker_result()  →  actualiza vista, Dashboard y "personas dentro"
```

### 3.3 Consulta de reportes

```text
employee_log.csv (append-only, firmado)
        │  _read_employee_events() recalcula HMAC por fila → columna integrity_ok
        ▼
get_daily_history(fecha, código, cargo)
        │  agrega ENTRADA + SALIDA por (fecha, código)
        ▼
DataFrame (12 columnas) ──▶ tabla de la GUI ──▶ exportación Excel (openpyxl)
```

## 4. Modelo de concurrencia

- La interfaz corre en el **hilo principal** de Tkinter y jamás bloquea la cámara.
- `ai_camera_worker` corre en un **proceso separado** (`multiprocessing.Process`)
  para que la carga de TensorFlow y la inferencia no congeleen la UI.
- Los resultados viajan por una **`multiprocessing.Queue`**; la GUI los consume con
  `_listen_for_result` → `_handle_worker_result` (con guarda `_widget(name)` para
  ignorar resultados de widgets ya destruidos).
- `stop_event` y la tecla **ESC** / cierre de ventana terminan el proceso limpiamente
  (`{"status": "cancelled"}`).

## 5. Diseño de la interfaz

- **Sidebar** con 8 vistas + botón Salir:

  1. Dashboard
  2. Registrar Trabajador
  3. Control de Asistencia
  4. Historial y Registros
  5. Lista Mensual
  6. Perfiles Biométricos
  7. Chatbot de Ayuda (DeliBot)
  8. Tema y Colores

- El decorador `@_track_view` registra la vista activa para que `apply_theme()`
  y `_refresh_view()` repinten al cambiar de tema sin perder filtros.
- Colores centralizados en `self.T` (diccionario del tema activo) con helpers
  `_label()`, `_button()` y `_map_color()`; la interfaz nunca usa colores fijos.

## 6. Decisiones de diseño relevantes

| Decisión | Motivo |
|----------|--------|
| `align=False` en `DeepFace.represent` | Con `align=True` DeepFace amplía la imagen con borde negro y la entrega en BGR; MediaPipe no detecta nada y DeepFace devuelve **la imagen completa como rostro** → vectores basura (verificado empíricamente). |
| Detección previa con **Haar** por cuadro y MediaPipe solo cada 5 cuadros | Haar es muy barato y filtra cuadros vacíos; MediaPipe/ArcFace solo se ejecuta cuando hay cara. |
| Registro de **3 tomas** con media normalizada | Reduce la varianza por iluminación/ángulo y mejora la robustez del vector único. |
| CSV **append-only firmado con HMAC** | Cualquier edición manual del archivo se detecta (`integrity_ok = False`) sin necesidad de una base de datos con permisos. |
| Proceso separado para la cámara | TensorFlow puede tardar ~40 s en cargar sin congelar la interfaz. |
| Presencia con umbral propio (50 %) | Permite distinguir "sigue en la cámara" de "se retiró" aunque el Matching Level (75 %) no se cumpla en cada cuadro. |

Continuar → [03 · Referencia de módulos](03-modulos.md)
