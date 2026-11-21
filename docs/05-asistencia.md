# 05 · Flujo de asistencia

Este documento describe la **lógica de negocio** completa del control de entrada y
salida: cómo decide el sistema si una marcación es ENTRADA o SALIDA, cuándo acepta
una nueva marcación y cómo cuenta a las personas dentro de las instalaciones.

## 1. Reglas generales

| # | Regla |
|---|-------|
| 1 | La **primera marcación** del día de un trabajador → **ENTRADA**. |
| 2 | La **segunda marcación** del día → **SALIDA**. |
| 3 | Si solo hay ENTRADA, la persona **sigue dentro** de las instalaciones. |
| 4 | Para marcar una segunda vez, el trabajador debe **retirarse de la cámara** y volver a aparecer. |
| 5 | No se pueden duplicar eventos (mismo código + fecha + tipo) ni marcar dos veces en menos de **15 segundos**. |
| 6 | Con ENTRADA y SALIDA completas el sistema muestra **"JORNADA COMPLETADA"** y no marca más. |

## 2. Estado del día

Al iniciar la cámara, el sistema precarga `get_today_status_map()`:

```python
today_status = {
    "1024469411": {"entrada": "21:38:44", "salida": None},   # solo entró
    "1024469412": {"entrada": "08:05:10", "salida": "17:30:02"},  # jornada completa
}
```

Con ese estado se decide el tipo de evento:

```text
¿tiene entrada?
   NO ──► ENTRADA
   SÍ ──► ¿tiene salida?
             NO ──► SALIDA
             SÍ ──► (sin evento) "JORNADA COMPLETADA"
```

## 3. Detección y matching (por cuadro)

1. La cámara captura a **30 FPS (640×480)**; el reconocimiento corre solo cada
   **5º cuadro** (`skip_frames = 5`).
2. Se valida la calidad del cuadro (ver §5).
3. **Haar** detecta si hay cara en el cuadro (previa barata). Si no hay cara →
   mensaje `CAMARA VACIA` / `ROSTRO NO DETECTADO`.
4. `_represent_faces()` ejecuta **MediaPipe + ArcFace con `align=False`** y
   descarta resultados inválidos (confianza 0 o caja igual al cuadro).
5. Para cada embedding se calcula la **similitud coseno** contra todos los perfiles:
   - `best_dist` / `match_id`: la mayor similitud **≥ Matching Level** (75 % por
     defecto, ajustable 50–99 % desde la interfaz) → candidato a marcar.
   - `best_any` / `any_id`: la mayor similitud **sin exigir el umbral** → sirve
     para saber si esa persona sigue frente a la cámara.

## 4. Presencia y re-armado de la SALIDA

Este es el mecanismo que evita que el sistema marque la salida "por error" mientras
la persona sigue adentro:

```text
presence_state[codigo] = {"armed": bool, "last_seen": timestamp, "last_event": timestamp}
```

- **Presencia:** si `best_any ≥ 0.50` (`presence_sim`), se actualiza `last_seen`.
  Con esto basta una similitud moderada para entender que la persona sigue ahí,
  aunque en ese cuadro no alcance el Matching Level mínimo.
- **Desarme:** al marcar un evento se pone `armed = False`; mientras esté en ese
  estado, el sistema muestra *"ENTRADA registrada. Retírese y vuelva para la SALIDA."*
- **Re-armado:** solo ocurre cuando **vuelve a haber match** y ha pasado más de
  `absence_reset_sec = 10` segundos desde el **último avistamiento real**:

```python
if not armed and (now - last_seen) > 10:   # la persona se retiró de verdad
    armed = True                            # → ya puede marcar SALIDA
```

> ⚠️ **Detalle crítico:** `last_seen` se actualiza **después** de evaluar la
> marcación, nunca antes. Si se actualizara antes, la diferencia con el cuadro
> anterior sería siempre 0 y la SALIDA **nunca** se re-armaría (bug corregido,
> ver [08 · Pruebas](08-pruebas.md)).

### Escenario completo

```text
0 s    Llega y se queda frente a la cámara   → ENTRADA (1ª marcación)
       Sigue presente (aunque parpadee la
       detección): last_seen se renueva      → sin eventos
       Sale de la cámara 10+ segundos        → sin caras: nada se renueva
       Vuelve a aparecer y hay match         → re-armado → SALIDA (2ª marcación)
       Vuelve a aparecer de nuevo            → "JORNADA COMPLETADA"
```

## 5. Calidad de imagen (todas las vistas de cámara)

| Validación | Umbral | Comportamiento |
|------------|--------|----------------|
| **Brillo** | 45 < media de grises < 235 | Si falla: `ADVERTENCIA: POCA LUZ` (naranja) y la elipse guía queda roja. |
| **Nitidez** | varianza del Laplaciano > 20 | Si falla: `ADVERTENCIA: ENFOQUE POBRE`. |
| **Tamaño de cara** | ancho de la cara > 11 % del cuadro | Si falla: `ACERQUESE O MEJORE LUZ` / `ESTABILICE LA CAMARA`. |
| **Detección válida** | confianza > 0 y caja ≠ cuadro completo | Si falla: `ROSTRO NO DETECTADO · ACERQUESE O MEJORE LUZ`. |

> Nota: las advertencias informan al usuario, pero la detección sigue siendo el
> arbitro final (`_represent_faces` decide si hay rostro real).

## 6. Matching Level

- **Qué es:** porcentaje de similitud (coseno × 100) entre el rostro visto y el
  vector registrado.
- **Umbral por defecto:** 75 %; ajustable con el deslizador de *Control de
  Asistencia* (50 %–99 %) antes de iniciar la cámara.
- **Efecto:** más alto → más seguro (menos falsos positivos); más bajo → más
  tolerante (requiere buena iluminación).
- **Registro:** cada evento guarda el `matching_level` obtenido; en el historial
  agregado se muestra el **máximo** de entrada/salida, más `matching_entrada` y
  `matching_salida` por separado.

## 7. Personas dentro de instalaciones

`get_people_inside()` recorre los eventos de **hoy** y devuelve quienes su **última**
marcación es ENTRADA:

```text
ENTRADA 08:05 ──► dentro      │  ENTRADA 08:05 + SALIDA 17:30 ──► fuera
SALIDA  17:30 ──► fuera       │  (el conteo se reinicia cada día)
```

Aparece en:

- **Dashboard** → tarjeta *EN INSTALACIONES* + línea *PERSONAS DENTRO*;
- **Control de Asistencia** → línea inferior con nombres (se actualiza en vivo);
- **Lista Mensual** → línea *Personas dentro de instalaciones*.

## 8. Día no asignado

Si el trabajador tiene días laborables configurados y marca un día distinto
(p. ej. domingo), el sistema avisa `DIA NO ASIGNADO` en la barra de estado.
**No bloquea** la marcación: queda registrada para que el administrador decida.

## 9. Mensajes de estado (barra inferior de la cámara)

| Mensaje | Color | Significado |
|---------|-------|-------------|
| `ESPERANDO ROSTRO…` | — | Sin caras válidas aún. |
| `ROSTRO NO DETECTADO · ACERQUESE O MEJORE LUZ` | naranja | Haar ve algo pero MediaPipe no extrae rostro válido. |
| `CAMARA VACIA` | — | Ninguna cara en el cuadro. |
| `ROSTRO NO REGISTRADO` | rojo | Cara real, pero similitud < Matching Level. |
| `NOMBRE (87.3%)` | verde | Coincidencia aceptada. |
| `ENTRADA: … · ML 96.4%` | verde | Evento guardado. |
| `SALIDA: … · ML 94.1%` | celeste | Evento guardado. |
| `… · ENTRADA hh:mm:ss registrada. Retírese y vuelva para la SALIDA.` | amarillo | Persona aún dentro. |
| `… · Espere Ns para otra marcación` | amarillo | Cooldown de 15 s. |
| `… · JORNADA COMPLETADA` | amarillo | Ya tiene entrada y salida. |
| `… · DIA NO ASIGNADO` | naranja | Marcó un día no configurado. |

Continuar → [06 · Guía de usuario](06-guia-usuario.md)
