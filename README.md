# DELISABORES · Sistema de Control de Asistencia del Personal

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-orange.svg)
![DeepFace](https://img.shields.io/badge/IA-DeepFace_ArcFace-green.svg)
![Security](https://img.shields.io/badge/Datos-AES--256_+_HMAC-purple.svg)

Sistema local de control de **entrada y salida del personal** para la empresa de perfumes **DELISABORES**, basado en reconocimiento facial biométrico con **ArcFace (DeepFace)** y **Matching Level** configurable.

## 📖 Descripción

La aplicación registra el rostro de cada trabajador una sola vez y lo identifica automáticamente frente a la cámara. En cada marcación el sistema decide si corresponde a **ENTRADA** o **SALIDA**:

* Primera marcación del día → **ENTRADA**
* Segunda marcación del día → **SALIDA**

Toda la información se guarda localmente, cifrada y firmada criptográficamente, sin depender de internet ni de bases de datos externas.

## ✨ Funcionalidades

* **Registro único de trabajadores** con nombre, código, cargo y días laborables (lunes a sábado).
* **Reconocimiento facial con Matching Level**: umbral de coincidencia ajustable desde la interfaz (50 % – 99 %, por defecto 75 %).
* **Prevención de duplicados**: si un rostro ya existe, el registro se rechaza automáticamente.
* **Entrada y salida automática** con hora exacta y fecha. Después de la entrada, la persona debe retirarse de la cámara; al volver se registra la salida.
* **Historial y registros** con fecha, día de la semana, código, nombre, cargo, hora de entrada, hora de salida y Matching Level.
* **Lista mensual** con todos los registros del mes, resumen de entradas/salidas y exportación a Excel.
* **Personas dentro de instalaciones**: cuenta y muestra los nombres de quien marcó ENTRADA y aún no ha marcado SALIDA (Dashboard, Control de Asistencia y Lista Mensual).
* **Temas y colores**: botón "Tema y Colores" con paletas Oscuro, Claro/Blanco, Cálido y Frío, más el color de las letras; la preferencia se guarda entre sesiones.
* **Chatbot DeliBot** integrado que explica para qué sirve cada botón, cada función y cada dato de la interfaz.
* **Filtros** por fecha, cargo y código, con exportación a Excel.
* **Perfiles biométricos**: consulta, edición de cargo/días y eliminación segura.
* **Dashboard** con trabajadores registrados, entradas, salidas y personas en instalaciones.
* **Auditoría administrativa** cifrada y respaldo/restauración de la llave maestra.
* **Seguridad**: vectores faciales cifrados con AES-256 (Fernet) y registros firmados con HMAC-SHA256.

## 🛠️ Stack Tecnológico

| Capa | Tecnologías |
| :--- | :--- |
| **Lenguaje** | Python 3.10+ |
| **Visión Artificial** | DeepFace (ArcFace), MediaPipe, OpenCV |
| **Interfaz Gráfica** | CustomTkinter |
| **Datos** | Pandas, CSV append-only, Msgpack |
| **Seguridad** | Fernet (AES-256), HMAC-SHA256, PBKDF2 |
| **Reportes** | OpenPyXL (Excel) |

## 📂 Estructura del Proyecto

```text
ReconocimientoFacial/
│
├── gui_app.py                  # Interfaz gráfica y orquestación
├── src/
│   ├── __init__.py
│   ├── ai_engine.py            # Cámara, reconocimiento y marcaciones
│   ├── persistence.py          # Perfiles, historial y auditoría
│   └── security_manager.py     # Cifrado y respaldo de llaves
│
├── data/
│   ├── attendance/
│   │   ├── employee_log.csv    # Historial de entradas y salidas
│   │   ├── master_log.csv      # Log del prototipo anterior (legado)
│   │   └── active_session.json # Estado del prototipo anterior (legado)
│   ├── meta/
│   │   ├── admin_audit.bin     # Auditoría cifrada
│   │   └── classes.json        # Datos del prototipo anterior (legado)
│   ├── profiles/
│   │   └── encrypted_registry.bin
│   └── security/
│       └── secret.key
│
├── docs/
├── requirements.txt
└── README.md
```

## 🚀 Instalación y Ejecución

1. **Crear y activar el entorno virtual:**
   ```bash
   py -3.10 -m venv venv
   .\venv\Scripts\activate        # Windows
   source venv/bin/activate       # Linux/macOS
   ```

2. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Ejecutar la aplicación:**
   ```bash
   python gui_app.py
   ```

## 🧭 Flujo de Uso

1. **Registrar Trabajador**
   * Ingrese nombre completo, código/documento y cargo.
   * Marque los días laborables (lunes a sábado).
   * Acepte el consentimiento y capture 3 tomas del rostro.
2. **Control de Asistencia**
   * Ajuste el **Matching Level mínimo** si es necesario.
   * Pulse **INICIAR CÁMARA**.
   * El trabajador se acerca a la cámara: la primera marcación del día registra la **ENTRADA** y la segunda la **SALIDA**.
3. **Historial y Registros**
   * Consulte por fecha, cargo o código.
   * Exporte el historial a Excel.

## 🧠 Matching Level

El **Matching Level** es el porcentaje de similitud entre el rostro detectado y los vectores biométricos registrados.

* Umbral por defecto: **75 %**.
* Valores más altos = mayor seguridad (menos falsos positivos).
* Valores más bajos = mayor tolerancia (recomendado solo con buena iluminación).

El nivel obtenido se guarda en el historial y se muestra en pantalla al momento de la marcación.

## 🔒 Privacidad y Seguridad

* La fotografía original **no se almacena**: se convierte en un vector numérico cifrado.
* Los perfiles biométricos se guardan cifrados con AES-256.
* Cada evento de entrada/salida se firma con HMAC-SHA256; si el CSV se modifica manualmente, el historial marca el registro como alterado.
* El sistema funciona 100 % en local.

## 📄 Licencia

Uso interno de DELISABORES. Los datos biométricos se procesan localmente bajo políticas de tratamiento de datos y consentimiento informado.

## 📚 Documentación completa

La documentación detallada está en la carpeta [`docs/`](docs/README.md):

| Documento | Contenido |
|-----------|-----------|
| [Instalación y ejecución](docs/01-instalacion.md) | Requisitos, entorno virtual, arranque y errores comunes. |
| [Arquitectura general](docs/02-arquitectura.md) | Componentes, flujo de datos, concurrencia y decisiones de diseño. |
| [Referencia de módulos](docs/03-modulos.md) | Funciones y constantes de cada archivo del proyecto. |
| [Seguridad y cifrado](docs/04-seguridad.md) | Fernet, HMAC-SHA256, PBKDF2, respaldo de llave y auditoría. |
| [Flujo de asistencia](docs/05-asistencia.md) | Lógica de ENTRADA/SALIDA, presencia, Matching Level y calidad de imagen. |
| [Guía de usuario](docs/06-guia-usuario.md) | Uso paso a paso de cada vista de la interfaz. |
| [Datos y archivos](docs/07-datos.md) | Estructura de `data/`, formatos y columnas del CSV. |
| [Pruebas y verificación](docs/08-pruebas.md) | Pruebas realizadas y resultados. |
| [Solución de problemas](docs/09-problemas.md) | Preguntas frecuentes y errores comunes. |

También están disponibles `docs/Manual de Usuario.pdf`, `docs/Informe Técnico.pdf`
y la referencia de API generada con Sphinx en `docs/Documentación tcnica/`.
