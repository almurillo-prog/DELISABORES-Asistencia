# 04 · Seguridad y cifrado

DELISABORES protege los datos biométricos y de asistencia con criptografía
estándar, todo **en local** y sin enviar nada a la nube.

## 1. Visión general

| Dato | Protección | Archivo |
|------|-----------|---------|
| Vectores faciales y datos de perfiles | Cifrado simétrico **Fernet** (AES + HMAC interno) | `data/profiles/encrypted_registry.bin` |
| Llave de cifrado | Archivo binario de 32 bytes | `data/security/secret.key` |
| Eventos de entrada/salida | **HMAC-SHA256** por fila (integridad) | `data/attendance/employee_log.csv` |
| Acciones administrativas | Cifrado Fernet + msgpack | `data/meta/admin_audit.bin` |
| Respaldo de la llave | **PBKDF2-HMAC-SHA256** (100 000 iteraciones) + Fernet | Archivo `.vault` |
| Preferencias de tema | JSON plano (sin datos sensibles) | `data/meta/preferences.json` |

## 2. Cifrado de los perfiles biométricos (Fernet)

`SecurityManager` genera —si no existe— una **llave maestra** con
`Fernet.generate_key()` y la guarda en `data/security/secret.key`.

- `encrypt_data(data)` / `decrypt_data(data)` usan **Fernet** de la biblioteca
  `cryptography`: formato autenticado con **token HMAC** incluido (cualquier
  manipulación del ciphertext hace fallar el descifrado).
- Los perfiles se serializan con **msgpack** (incluyendo los vectores NumPy vía
  `msgpack-numpy`) y luego se cifran completos.

> **Nota técnica:** Fernet está especificado sobre **AES-CBC en modo encriptación
> con HMAC-SHA256** para autenticación; en la documentación del proyecto se
> describe como "AES-256 (Fernet)" siguiendo la convención común de la biblioteca.
> El token resultante es **tamaño fijo del formato Fernet** (IV + ciphertext + HMAC).

## 3. Integridad del historial (HMAC-SHA256)

Cada fila que entra a `employee_log.csv` se **firma** con:

```text
payload  = "{timestamp}|{codigo_empleado}|{tipo_evento}"
signature = HMAC-SHA256(llave_maestra, payload)   → 64 caracteres hexadecimales
```

Al leer (`_read_employee_events`):

1. se recalcula la firma de cada fila con la llave actual;
2. se compara con `hmac.compare_digest` (comparación a tiempo constante);
3. se agrega la columna **`integrity_ok`** (`True`/`False`).

Si alguien edita el CSV a mano (cambia hora, nombre o tipo de evento), la firma
deja de coincidir y la fila aparece marcada como **alterada** en Historial y
Registros. El log es **append-only**: no existe ninguna función que borre o
modifique eventos.

## 4. Respaldo y restauración de la llave maestra

Disponible en **Lista Mensual → bloque de seguridad**:

### Exportar respaldo (`export_key_backup`)

1. Se genera un `salt` aleatorio de 16 bytes (`os.urandom`).
2. La contraseña del usuario se deriva con **PBKDF2-HMAC-SHA256**
   (32 bytes, **100 000 iteraciones**, salt).
3. La llave maestra se cifra con Fernet usando esa clave derivada.
4. Se escribe `[SALT (16 B) + CIPHERTEXT]` en el archivo `.vault`.

### Restaurar (`import_key_backup`)

1. Se lee el archivo: `salt = data[:16]`, `encrypted = data[16:]`.
2. Se deriva la clave con la contraseña (y el mismo salt).
3. Se descifra la llave maestra; si la contraseña es incorrecta → `False`.
4. Se **sobrescribe `secret.key`** en disco y se actualiza el cifrador en memoria.

> ⚠️ **Importante:** respaldar también la contraseña. Sin ella, el `.vault` es
> inútil; y si se pierde `secret.key` sin respaldo, **los perfiles biométricos
> no se pueden descifrar**.

## 5. Auditoría administrativa

`log_admin_action(event_type, target_id, description)` guarda, cifradas en
`data/meta/admin_audit.bin` (msgpack + Fernet), entradas con:

```json
{"timestamp": "...", "admin_user": "Admin_Local",
 "event_type": "DELETE_PROFILE | EDIT_PROFILE | RECOVER_CLASS | ...",
 "target_id": "...", "description": "..."}
```

Se lee con `get_admin_audit_logs()` y se exporta a Excel desde la interfaz.

## 6. Privacidad y cumplimiento

- **No se almacenan fotografías**: la imagen se convierte en un vector numérico
  de 512 dimensiones (ArcFace) y el cuadro se descarta.
- El consentimiento informado es **obligatorio** en el registro (casilla que el
  usuario debe aceptar antes de abrir la cámara).
- Todo el procesamiento es **local**: sin internet, sin servidores, sin bases de
  datos externas.
- La eliminación de un perfil (**Perfiles Biométricos → Eliminar**) borra el
  vector cifrado de forma permanente y queda registrada en auditoría.

## 7. Buenas prácticas recomendadas

1. Cambiar `secret.key` de lugar implica **cambiar también los respaldos `.vault`**.
2. Guardar el respaldo de la llave en un medio distinto al equipo de la cámara.
3. Revisar periódicamente la columna `integrity_ok` del historial.
4. No versionar `data/` en Git (ya está en `.gitignore`) salvo los archivos
   meta de ejemplo.
5. Restaurar la llave **antes** de abrir la aplicación si se reemplazó el equipo.

Continuar → [05 · Flujo de asistencia](05-asistencia.md)
