# 09 · Solución de problemas

Preguntas frecuentes y errores comunes, con su causa y solución.

## Instalación y arranque

### `python` o `py` no se reconoce
Python no está en el PATH. Reinstala marcando *"Add Python to PATH"* o usa el
completo: `C:\Python310\python.exe gui_app.py`.

### `ActivateScripts` / execution policy denegada (PowerShell)
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
O ejecuta el lanzador **`iniciar_delisabores.bat`** (no necesita políticas).

### `No module named 'tensorflow'` / `DLL load failed`
El entorno virtual no coincide con Python 3.10. Recréalo:
```powershell
Remove-Item -Recurse venv
py -3.10 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### La app abre pero la cámara no aparece (ventana negra)
- Cierra Zoom/Teams/otras apps que usen la webcam.
- Verifica la cámara en `设置` → *Cámaras de Windows*.
- Reinicia el equipo si el driver quedó bloqueado.

## Reconocimiento facial

### Dice "ROSTRO NO REGISTRADO" con un perfil creado
1. **Perfiles Biométricos** → Eliminar el perfil.
2. **Registrar Trabajador** → capturar de nuevo con buena luz.
   *Motivo:* los perfiles creados antes de la corrección del pipeline de
   reconocimiento (`align=False`) tienen vectores no compatibles.
3. Reinicia la aplicación para que cargue el código actual.

### Dice "ROSTRO NO DETECTADO" aunque hay alguien
- **Luz insuficiente** (brillo < 45): enciende luz frontal, evita contraluz.
- **Desenfocado** (nitidez < 20): limpiar lente, estabilizar la cámara.
- **Muy lejos**: la cara debe superar el 11 % del ancho del cuadro (elipse guía).
- Gafas de sol, mascarilla o perfil muy lateral dificultan la detección.

### No marca la SALIDA (o la marca estando dentro)
- La SALIDA requiere que la persona **se retire del encuadre más de 10 segundos**
  y luego vuelva a aparecer (ver [05 · Flujo de asistencia](05-asistencia.md)).
- Si la persona nunca sale del encuadre, permanece en *"Retírese y vuelva para
  la SALIDA"* — es el comportamiento esperado.
- Entre dos marcaciones debe pasar **15 segundos** (mensaje `Espere Ns…`).

### El Matching Level da valores bajos (60–70 %)
- Luz pareja y frontal, sin contraluz.
- Baja el umbral del deslizante a 65–70 % para esa sesión.
- Si la apariencia cambió mucho (barbo nueva, anteojos nuevos), **re-registra**.

### Va lento
- La primera ejecución tarda porque TensorFlow carga el modelo (mensaje de aviso).
- Cierra otros programas pesados; el reconocimiento corre cada 5 cuadros por diseño.
- CPU con menos de 4 núcleos puede ser lento con MediaPipe + ArcFace.

## Datos e integridad

### El historial muestra registros "alterados" (`integrity_ok = False`)
Alguien editó `employee_log.csv` a mano: el HMAC de la fila ya no coincide.
- Restaura el archivo desde una copia válida o elimina la fila alterada.
- **No edites el CSV manualmente**; usa la interfaz.

### Apareció una fila que no debería (marcación fantasma)
Los eventos se guardan al instante. Si un perfil de prueba quedó en el registro:
1. **Perfiles Biométricos** → Eliminar ese perfil.
2. Elimina la fila desde un editor de CSV **solo si estás en desarrollo** y
   verifica después que todas las firmas sigan siendo válidas.

### Se perdieron los perfiles / "no se puede descifrar"
- Falta `data/security/secret.key`: restaúralo con **Lista Mensual → Restaurar
  respaldo** (archivo `.vault` + contraseña).
- Sin llave ni respaldo, los vectores **no se recuperan**: hay que volver a
  registrar a los trabajadores.

### ¿Dónde están los datos?
Ver [07 · Datos y archivos](07-datos.md). Todo es local, en la carpeta `data/`.

## Interfaz

### El tema no cambia / colores raros
- **Tema y Colores** → Aplicar de nuevo; si persiste, borra
  `data/meta/preferences.json` (se regenera con valores por defecto).
- Si una vista quedó con colores viejos, cambia de vista y vuelve
  (`_refresh_view` repinta con el tema activo).

### Error `TclError: invalid command name` en la consola
Resultados de la cámara llegando a una vista ya cerrada. Está **controlado**
(`_widget(name)` los ignora); no afecta el funcionamiento.

### El chatbot no responde lo que espero
DeliBot usa palabras clave en español sin tildes. Prueba con frases simples:
*"cómo registro un trabajador"*, *"qué es matching level"*, *"personas dentro"*.

### La aplicación no cierra
Cierra primero la ventana de la cámara (ESC) y luego la app. Si quedó un proceso
`python.exe` huérfano, termínalo desde el Administrador de tareas.

## Errores en consola (referencia)

| Mensaje | Significado |
|---------|-------------|
| `[ERROR REPRESENT] …` | DeepFace falló al procesar el cuadro (se reintenta en el siguiente). |
| `[ERROR ATTENDANCE] …` | Excepción en el bucle de asistencia (se muestra `ERROR DE RECONOCIMIENTO`). |
| `[ERROR THEME] No se pudieron guardar las preferencias` | Carpeta `data/meta` no escribible (permisos). |
| `[ASISTENCIA] ENTRADA/SALIDA …` | Evento guardado correctamente (informativo). |

## Soporte técnico

1. Revisa esta guía y [08 · Pruebas](08-pruebas.md).
2. Pregunta a **DeliBot** dentro de la aplicación.
3. Revisa `README.md` y la documentación Sphinx en `docs/Documentación tcnica/`.
4. Registra el incidente con: mensaje de error, paso exacto y hora del problema.

← Volver al [índice de documentación](README.md)
