# 08 · Pruebas y verificación

Resumen de las pruebas realizadas sobre el sistema, con los resultados obtenidos.
Todas las pruebas de datos se ejecutaron con **respaldo y restauración** de
`encrypted_registry.bin` y `employee_log.csv` para no alterar la información real.

## 1. Pruebas de sintaxis

```powershell
python -m py_compile gui_app.py src\ai_engine.py src\persistence.py src\theme.py
```

Resultado: **OK** en todas las ejecuciones tras cada cambio.

## 2. Prueba de instanciación de vistas

Script que crea `ReconApp()` y recorre las 8 vistas (`show_dashboard`,
`show_enrollment`, `show_live_attendance`, `show_history`, `show_monthly_list`,
`show_profiles`, `show_chatbot`, `show_theme_settings`) con `update()`.

Resultado: **`VISTAS OK`** — ningún error al construir ni al repintar.

## 3. Diagnóstico del reconocimiento (causa raíz corregida)

Se compararon pipelines de detección sobre el mismo cuadro:

| Prueba | Resultado |
|--------|-----------|
| MediaPipe directo (BGR, sin borde) | 1 cara, confianza 0.89 |
| MediaPipe directo (RGB, sin borde) | 1 cara, confianza 0.93 |
| DeepFace `extract_faces` con `align=True` | **0 caras reales → devuelve la imagen completa (conf. 0)** |
| DeepFace `extract_faces` con `align=False` | 1 cara, caja 192×192, conf. 0.89 |
| Haar (control) | 1 cara |

**Conclusión:** con `align=True` DeepFace amplía la imagen con borde negro y la
entrega en BGR → MediaPipe no detecta → DeepFace devuelve el fondo como "cara".
Corregido con `align=False` + validación en `_represent_faces()`.

## 4. Prueba de robustez del embedding

Sobre un cuadro base se generaron variantes (brillo ±35, desenfoque, desplazamiento,
recorte/reescalado, ruido gaussiano) y se midió la similitud coseno contra el
vector base con el método corregido. Objetivo: verificar que la detección sigue
produciendo vectores válidos en condiciones reales de cámara.

## 5. Prueba del flujo completo (registro → asistencia → reportes)

Con datos de prueba (luego restaurados):

| Paso | Resultado |
|------|-----------|
| `_represent_faces` sobre cuadro real | 1 rostro, confianza 0.89 |
| Perfil guardado con el método corregido | ✅ |
| `ai_camera_worker("attendance")` con cámara falsa | ✅ ENTRADA + SALIDA (ML 100 %) |
| `get_daily_history("")` | ✅ 1 fila: fecha, día, código, nombre, cargo, entrada, salida, ML |
| Lista mensual (`2026-11`) | ✅ 1 fila con los mismos datos |
| `get_people_inside()` | ✅ `[]` tras la SALIDA |

## 6. Prueba por fases de ENTRADA/SALIDA (la más importante)

**Objetivo:** validar que la segunda marcación **solo** ocurre cuando la persona
se retira realmente de la cámara.

Se implementó una cámara falsa (`FakeCap`) que reproduce 5 fases con el mismo
rostro registrado:

| Fase | Tiempo | Escenario | Resultado esperado |
|------|--------|-----------|--------------------|
| A | 0–8 s | Persona presente | ENTRADA (1ª marcación) |
| B | 8–22 s | Sigue presente sin retirarse | **Ningún evento** (no SALIDA) |
| B2 | 22–30 s | Parpadeos: 3 s cara / 2 s sin cara | **Ningún evento** (< 10 s no re-arma) |
| C | 30–42 s | Ausencia continua > 10 s | **Ningún evento** (se retira) |
| D | 42–58 s | Regresa a aparecer | **SALIDA** (2ª marcación) |

### Resultado

```text
--- EVENTOS REGISTRADOS ---
   ENTRADA - prueba delisabores - ML 100.0 - 22:44:19
   SALIDA  - prueba delisabores - ML 100.0 - 22:45:02

VALIDACION: OK - 1 ENTRADA y luego 1 SALIDA

--- HISTORIAL Y REGISTROS ---
2026-11-20 viernes 99999999999 prueba delisabores Perfumista 22:44:21 22:45:02 100.0

--- LISTA MENSUAL 2026-11 --- filas: 1
personas dentro: []
```

### Hallazgo corregido durante la prueba

La primera versión de esta prueba **falló** (`['ENTRADA']` sin SALIDA): el bloque
de presencia actualizaba `last_seen` **antes** de comprobar la ausencia, por lo que
la diferencia de tiempo con el cuadro anterior era siempre `0` y el estado `armed`
nunca se re-armaba. Corregido moviendo la actualización de presencia **después**
de evaluar la marcación (ver [05 · Flujo de asistencia](05-asistencia.md) §4).

## 7. Verificación de integridad de datos

Tras cada prueba:

- perfiles y log **restaurados** desde respaldo (`registry_bak.bin`, `log_bak.csv`);
- perfiles reales verificados: `1024469411 angie murillo` (registrado 2026-11-20);
- eventos del log con firmas válidas (`integrity_ok = True`).

## 8. Pruebas de interfaz

| Tema | Verificación |
|------|--------------|
| Paletas | Aplicar Oscuro/Claro/Cálido/Frío repinta sidebar, tarjetas, tablas y botones sin reiniciar. |
| Color de letra | Las 8 opciones cambian el texto sin romper contraste en las 4 paletas. |
| Persistencia de tema | `preferences.json` conserva la última elección entre sesiones. |
| Chatbot | Reglas de registro, asistencia, matching, temas, personas dentro, seguridad, etc. |
| Widgets destruidos | `_widget(name)` evita el error `TclError` al llegar resultados de una vista ya cerrada. |

## 9. Cómo reproducir las pruebas

```powershell
# 1. Sintaxis
python -m py_compile gui_app.py src\ai_engine.py src\persistence.py src\theme.py

# 2. Vistas (no necesita cámara)
python -c "import gui_app; a=gui_app.ReconApp(); [f() for f in (a.show_dashboard, a.show_history, a.show_monthly_list)]; a.destroy(); print('OK')"

# 3. Flujo completo (usa la cámara real)
#    → Registrar Trabajador → Control de Asistencia → Historial / Lista Mensual
```

> Las pruebas con cámara falsa usan `multiprocessing` y TensorFlow; requieren
> ~40 s de carga del modelo.

Continuar → [09 · Solución de problemas](09-problemas.md)
