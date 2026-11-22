# 📚 Documentación · DELISABORES — Sistema de Control de Asistencia

Documentación completa del sistema de control de entrada y salida del personal de
**DELISABORES (Perfumería)** mediante reconocimiento facial biométrico.

## Índice de documentos

| # | Documento | Contenido |
|---|-----------|-----------|
| 01 | [Instalación y ejecución](01-instalacion.md) | Requisitos, entorno virtual, dependencias, arranque y solución de errores de instalación. |
| 02 | [Arquitectura general](02-arquitectura.md) | Diagrama de componentes, flujo de datos, hilos/procesos y diseño de la interfaz. |
| 03 | [Referencia de módulos](03-modulos.md) | Descripción técnica de cada archivo: `gui_app.py`, `ai_engine.py`, `persistence.py`, `security_manager.py`, `theme.py` y utilidades. |
| 04 | [Seguridad y cifrado](04-seguridad.md) | AES/Fernet, HMAC-SHA256, PBKDF2, respaldo de la llave maestra, auditoría y privacidad. |
| 05 | [Flujo de asistencia](05-asistencia.md) | Lógica de ENTRADA/SALIDA, presencia, Matching Level, calidad de imagen y reglas de negocio. |
| 06 | [Guía de usuario](06-guia-usuario.md) | Uso paso a paso de cada vista de la interfaz (registro, asistencia, historial, temas, chatbot…). |
| 07 | [Datos y archivos](07-datos.md) | Estructura de la carpeta `data/`, formatos de cada archivo y columnas del CSV. |
| 08 | [Pruebas y verificación](08-pruebas.md) | Pruebas realizadas: reconocimiento, flujo ENTRADA/SALIDA por fases, vistas e integridad. |
| 09 | [Solución de problemas](09-problemas.md) | Preguntas frecuentes y errores comunes con sus causas y soluciones. |

## Lectura rápida

- **Si vas a instalar el sistema:** empieza por [01-instalacion.md](01-instalacion.md).
- **Si vas a usar la aplicación:** ve directo a [06-guia-usuario.md](06-guia-usuario.md).
- **Si vas a mantener o modificar el código:** lee [02-arquitectura.md](02-arquitectura.md)
  y [03-modulos.md](03-modulos.md).
- **Si te interesa la parte académica/criptográfica:** [04-seguridad.md](04-seguridad.md).

## Documentos complementarios

- `README.md` (raíz del proyecto): resumen general, stack tecnológico y flujo de uso.
- **`Documentación Técnica - DELISABORES.docx`**: documento técnico completo (análisis,
  arquitectura, módulos, modelo de datos, seguridad, pruebas y anexos).
- **`Manual de Usuario - DELISABORES.docx`**: guía paso a paso para el usuario final.
- `Informe Técnico - DELISABORES.docx`: informe ejecutivo/técnico resumido.
- `Informe Técnico.pdf` y `Manual de Usuario.pdf`: versiones PDF anteriores.
- `Documentación tcnica/`: documentación HTML generada con Sphinx (referencia de API).

Los documentos Word se regeneran con `python docs/generar_docs_word.py`
(manual y documentación técnica) y `python docs/generar_informe.py` (informe).
