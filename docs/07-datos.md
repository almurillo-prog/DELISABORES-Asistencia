# 07 · Datos y archivos

Todo el estado del sistema vive en la carpeta `data/`, que está **ignorada por Git**
(`.gitignore`) salvo los archivos de ejemplo de `data/meta/`.

## 1. Estructura

```text
data/
├── attendance/
│   ├── employee_log.csv      # ⭐ Log de asistencia (append-only, firmado con HMAC)
│   ├── master_log.csv        # Log del prototipo académico (legado)
│   └── active_session.json   # Sesión del prototipo académico (legado)
├── meta/
│   ├── admin_audit.bin       # Auditoría administrativa cifrada (msgpack + Fernet)
│   ├── classes.json          # "Materias" del prototipo académico (legado)
│   └── preferences.json      # Preferencias de tema {"palette", "text_color"}
├── profiles/
│   └── encrypted_registry.bin  # ⭐ Perfiles biométricos cifrados (msgpack + Fernet)
└── security/
    └── secret.key            # ⭐ Llave maestra (32 bytes, la genera Fernet)
```

## 2. `employee_log.csv` — Log de asistencia

**Append-only** (solo se agregan filas) y **firmado**: cada fila lleva un HMAC-SHA256
que permite detectar ediciones manuales (columna `integrity_ok` en la interfaz).

### Columnas (10, en este orden)

| # | Columna | Ejemplo | Descripción |
|---|---------|---------|-------------|
| 1 | `timestamp` | `2026-11-20T21:38:44.107341` | Marca ISO 8601 completa. |
| 2 | `fecha` | `2026-11-20` | Fecha de la marcación. |
| 3 | `dia` | `viernes` | Día de la semana. |
| 4 | `hora` | `21:38:44` | Hora local. |
| 5 | `codigo_empleado` | `1024469411` | Código/documento del trabajador. |
| 6 | `nombre` | `angie murillo` | Nombre registrado. |
| 7 | `cargo` | `Gerente General` | Cargo al momento de marcar. |
| 8 | `tipo_evento` | `ENTRADA` / `SALIDA` | Tipo de evento. |
| 9 | `matching_level` | `77.4` | Similitud obtenida (0–100). |
| 10 | `signature` | `98f58d51…` | HMAC-SHA256 de `timestamp\|codigo\|tipo`. |

### Ejemplo real

```csv
timestamp,fecha,dia,hora,codigo_empleado,nombre,cargo,tipo_evento,matching_level,signature
2026-11-20T21:38:44.107341,2026-11-20,viernes,21:38:44,1024469411,angie murillo,Gerente General,ENTRADA,77.4,98f58d51...
2026-11-20T21:39:04.567188,2026-11-20,viernes,21:39:04,1024469411,angie murillo,Gerente General,SALIDA,81.1,2c0053b4...
```

### Restricciones de escritura

- `log_attendance_event` valida `tipo_evento ∈ {ENTRADA, SALIDA}`.
- **Rechaza duplicados**: mismo `codigo_empleado` + `fecha` + `tipo_evento` → `False`.
- No existe función de borrado ni de edición: la única forma de alterarlo es a mano
  (y eso deja `integrity_ok = False`).

## 3. `encrypted_registry.bin` — Perfiles biométricos

Formato: **Fernet(msgpack(bytes))**. Descifrado, el contenido es un dict:

```python
{
  "1024469411": {
      "nombre": "angie murillo",
      "cargo": "Gerente General",
      "dias": ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado"],
      "fecha_registro": "2026-11-20T21:38:08",
      "vector": [0.0123, -0.0456, ...]   # 512 floats (ArcFace), media de 3 tomas
  }
}
```

- **Clave del dict:** código del trabajador (string).
- **No contiene imágenes**: solo el vector numérico normalizado.
- API: `load_profiles()`, `save_profiles()`, `update_profile_metadata()`,
  `delete_profile()` en `src/persistence.py`.

## 4. `admin_audit.bin` — Auditoría

Formato: **Fernet(msgpack(lista))**:

```python
[
  {"timestamp": "2026-11-20T22:10:05", "admin_user": "Admin_Local",
   "event_type": "DELETE_PROFILE", "target_id": "085450992023",
   "description": "Perfil eliminado desde la interfaz"},
  ...
]
```

API: `log_admin_action()`, `get_admin_audit_logs()`.

## 5. `preferences.json` — Temas

```json
{
    "palette": "claro",
    "text_color": "Negro"
}
```

- `palette`: `oscuro` | `claro` | `calido` | `frio` (por defecto `oscuro`).
- `text_color`: `auto` | `Blanco` | `Negro` | `Azul` | `Verde` | `Dorado` | `Rojo` | `Gris`.
- Valores inválidos se fuerzan a los por defecto al cargar (`theme.load_prefs`).

## 6. `secret.key` — Llave maestra

- Binario generado por `Fernet.generate_key()` (32 bytes).
- Se usa para: cifrar perfiles, cifrar auditoría y firmar eventos HMAC.
- **Si se pierde:** no se pueden leer los `.bin`; existe el respaldo `.vault`
  (ver [04 · Seguridad](04-seguridad.md)).

## 7. Vista agregada de reportes (`get_daily_history`)

Une los eventos por `(fecha, codigo_empleado)` y devuelve un DataFrame con **12 columnas**:

| Columna | Origen |
|---------|--------|
| `fecha`, `dia` | del evento. |
| `codigo_empleado`, `nombre`, `cargo` | del evento. |
| `hora_entrada` | hora de la primera ENTRADA del día. |
| `hora_salida` | hora de la última SALIDA del día. |
| `matching_level` | **máximo** de los ML de entrada y salida. |
| `matching_entrada` / `matching_salida` | ML de cada evento por separado. |
| `horas_trabajadas` | `"HH.MM h"` (solo si existen ambas horas y la diferencia ≥ 0). |
| `integrity_ok` | `True` solo si **todas** las filas del grupo tienen firma válida. |

Orden: `fecha` y `hora_entrada` descendentes. Sin datos → DataFrame vacío con las
mismas 12 columnas.

## 8. Archivos legados (prototipo académico)

| Archivo | Uso actual |
|---------|------------|
| `master_log.csv` | Log de asistencia del prototipo anterior; funciones de compatibilidad (`log_attendance`, `get_attendance_data`, …) siguen existiendo en `persistence.py`. |
| `active_session.json` | Estado de sesión del prototipo anterior. |
| `classes.json` | Lista de "materias" con estados `active`/`hidden`; la usa `recover_class.py`. |

No interfieren con el flujo de DELISABORES.

Continuar → [08 · Pruebas y verificación](08-pruebas.md)
