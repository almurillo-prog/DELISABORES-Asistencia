DELISABORES · Sistema de Control de Asistencia del Personal
===========================================================

**Empresa:** DELISABORES (Perfumería)  
**Sistema:** Control de entradas y salidas mediante reconocimiento facial biométrico

Descripción General
-------------------
Aplicación local que registra de forma única el rostro de cada trabajador y
automatiza el control de entrada y salida del personal. Utiliza ArcFace
(DeepFace) para la extracción de embeddings faciales y un umbral configurable
de **Matching Level** para aceptar o rechazar una coincidencia.

Características Principales
---------------------------
* **Registro único de trabajadores:** nombre, código, cargo y días laborables (lunes a sábado).
* **Reconocimiento Facial en Tiempo Real:** ArcFace y MediaPipe para detección y extracción de embeddings.
* **Entrada y salida automática:** primera marcación del día = ENTRADA; segunda = SALIDA.
* **Historial completo:** fecha, día, nombre, cargo, hora de entrada, hora de salida y Matching Level.
* **Persistencia Local Segura:** AES-256 (Fernet) y firmas HMAC-SHA256 para integridad.
* **Interfaz Gráfica Intuitiva:** CustomTkinter, con filtros y exportación a Excel.
* **Auditoría Completa:** registro inmutable de las acciones administrativas.

Documentación Técnica
---------------------

.. toctree::
   :maxdepth: 2
   :caption: Secciones:

   modules
