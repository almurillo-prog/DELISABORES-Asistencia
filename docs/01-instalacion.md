# 01 · Instalación y ejecución

Guía para instalar y arrancar **DELISABORES — Sistema de Control de Asistencia** en Windows.

## 1. Requisitos

| Requisito | Detalle |
|-----------|---------|
| Sistema operativo | Windows 10/11 (probado). También funciona en Linux/macOS con los comandos equivalentes. |
| Python | **3.10 o superior** (el entorno del proyecto está creado con Python 3.10). |
| Cámara | Webcam USB o integrada, resolución mínima 640×480. |
| Disco | ~2 GB libres (TensorFlow + MediaPipe + modelos de DeepFace). |
| RAM | 4 GB mínimo (8 GB recomendados). |
| Internet | Solo necesario para la instalación inicial; el sistema funciona **100 % en local**. |

## 2. Crear el entorno virtual

```powershell
# Desde la raíz del proyecto
py -3.10 -m venv venv

# Activarlo (PowerShell)
.\venv\Scripts\Activate.ps1

# Activar (CMD)
venv\Scripts\activate.bat
```

## 3. Instalar dependencias

```powershell
pip install -r requirements.txt
```

Paquetes principales que se instalan:

- **IA / visión:** `deepface`, `tensorflow` 2.15, `mediapipe`, `opencv-python`, `retina-face`, `mtcnn`
- **Interfaz:** `customtkinter`
- **Datos:** `pandas`, `msgpack`, `msgpack-numpy`, `openpyxl`
- **Seguridad:** `cryptography`
- **Utilidades:** `psutil`, `numpy`, `scipy`
- **Documentación (opcional):** `sphinx`, `sphinx_rtd_theme`

> **Nota:** TensorFlow es el paquete más pesado; la instalación puede tardar varios minutos.

## 4. Ejecutar la aplicación

### Opción A — Doble clic (recomendada)

Ejecuta **`iniciar_delisabores.bat`**. El script:

1. Se sitúa en la carpeta del proyecto (`cd /d "%~dp0"`).
2. Si existe `venv\Scripts\python.exe`, usa el Python del entorno virtual.
3. Si no, intenta con el `python` del sistema.
4. Si la aplicación termina con error, muestra el mensaje y espera (`pause`).

### Opción B — Línea de comandos

```powershell
python gui_app.py
```

### Primera ejecución

- El **modelo de reconocimiento se carga con un aviso visible**
  (`Cargando modelo de reconocimiento facial...`) en el hilo de cámara; la primera
  vez tarda más porque TensorFlow carga los pesos de ArcFace.
- Se crean automáticamente las carpetas `data/attendance`, `data/meta`,
  `data/profiles` y `data/security`.
- Si no existe `data/security/secret.key`, se **genera una llave maestra nueva**
  (ver [04-seguridad.md](04-seguridad.md)).

## 5. Estructura resultante

```text
ReconocimientoFacial/
├── gui_app.py                  # Punto de entrada de la interfaz
├── iniciar_delisabores.bat     # Lanzador para Windows
├── recover_class.py            # Utilidad CLI heredada del prototipo académico
├── requirements.txt
├── venv/                       # Entorno virtual (no versionado)
├── src/
│   ├── ai_engine.py            # Cámara + reconocimiento + marcaciones
│   ├── persistence.py          # Perfiles, historial, auditoría
│   ├── security_manager.py     # Cifrado y respaldos
│   └── theme.py                # Paletas y preferencias de color
├── data/                       # Datos locales (cifrados)
└── docs/                       # Esta documentación
```

## 6. Errores comunes de instalación

| Error | Causa | Solución |
|-------|-------|----------|
| `python no se reconoce` | Python no está en el PATH | Reinstalar marcando *"Add to PATH"* o usar `py -3.10` |
| `Activate.ps1 no se habilita` | PowerShell restringe scripts | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `No module named 'mediapipe'` | Falta un paquete opcional | `pip install mediapipe` |
| `DLL load failed` al importar TensorFlow | Versión de Python distinta a 3.10 | Recrear el venv con `py -3.10` |
| `pip install` muy lento | Red lenta | Usar `pip install -r requirements.txt -i https://pypi.org/simple` |

## 7. Actualizar el sistema

```powershell
git pull delisabores main     # o git pull origin main
pip install -r requirements.txt
```

> Después de actualizar, **reinicia la aplicación** para que cargue el código nuevo.

Continuar → [02 · Arquitectura general](02-arquitectura.md)
