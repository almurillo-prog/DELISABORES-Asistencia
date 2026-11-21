# 06 · Guía de usuario

Manual paso a paso de **DELISABORES — Sistema de Control de Asistencia**.

## 1. Abrir la aplicación

Doble clic en **`iniciar_delisabores.bat`**. Espera el mensaje
*"Cargando modelo de reconocimiento facial"* la primera vez (puede tardar unos
segundos). La ventana principal muestra el **Dashboard**.

## 2. Navegación

Menú lateral izquierdo:

| Botón | Para qué sirve |
|-------|----------------|
| **Dashboard** | Resumen del día: registrados, entradas, salidas, personas dentro y último evento. |
| **Registrar Trabajador** | Dar de alta un rostro nuevo (3 capturas). |
| **Control de Asistencia** | Tomar ENTRADA/SALIDA con la cámara en vivo. |
| **Historial y Registros** | Consultar y exportar los registros (fecha, cargo, código). |
| **Lista Mensual** | Reporte por mes con horas trabajadas y exportación. |
| **Perfiles Biométricos** | Ver, editar (cargo/días) o eliminar trabajadores. |
| **Chatbot de Ayuda** | DeliBot: resuelve dudas escribiendo preguntas. |
| **Tema y Colores** | Cambiar paleta y color de las letras. |
| **Salir** | Cierra la aplicación (confirma antes). |

## 3. Registrar un trabajador

1. **Registrar Trabajador** → escribe *Nombre completo*, *Código/documento* y *Cargo*
   (elige de la lista o escribe uno nuevo).
2. Marca los **días laborables** (lunes a sábado).
3. Marca el **consentimiento informado** (obligatorio).
4. Pulsa **ABRIR CÁMARA DE REGISTRO**.
5. En la ventana de la cámara, **haz clic sobre ella** y presiona **ESPACIO**
   tres veces, siguiendo la guía:
   - `ETAPA 1/3 · Mire al frente`
   - `ETAPA 2/3 · Giro leve a la izquierda`
   - `ETAPA 3/3 · Giro leve a la derecha`
6. Si el rostro **ya estaba registrado**, el sistema lo rechaza
   (*"Este rostro ya está registrado"*).
7. Al terminar verás la confirmación y el perfil aparece en **Perfiles Biométricos**.

> 💡 Consejos: buena luz frontal, sin contraluz, sin gafas de sol, el rostro
> dentro de la elipse guía.

## 4. Tomar asistencia (entrada y salida)

1. **Control de Asistencia**.
2. Ajusta el **Matching Level mínimo** con el deslizante (recomendado **75 %**;
   baja a 65–70 % si la luz es mala).
3. Pulsa **INICIAR CÁMARA** y espera a que cargue el modelo.
4. El trabajador se pone **de frente**, mirando a la cámara:
   - **1ª marcación del día → ENTRADA** (se muestra en verde con el % de coincidencia).
   - La persona **sigue adentro**: el sistema muestra *"Retírese y vuelva para la SALIDA."*
     y la línea inferior indica quién está dentro.
5. El trabajador **se retira del encuadre más de 10 segundos** y **vuelve**:
   - **2ª marcación → SALIDA** (celeste).
6. Con ambos eventos: **"JORNADA COMPLETADA"**.
7. Presiona **ESC** o cierra la ventana de la cámara para terminar.

> Los eventos aparecen al instante en la consola, el Dashboard, **Historial y
> Registros** y **Lista Mensual**.

## 5. Historial y Registros

- **Fecha** (AAAA-MM-DD): trae por defecto *hoy*; bórralo para ver todo.
- **Cargo** y **Código**: filtros combinables; **Limpiar filtros** los reinicia.
- Tabla: fecha, día, código, nombre, cargo, hora de entrada, hora de salida,
  Matching Level, horas trabajadas e integridad (`integrity_ok`).
- **Exportar** guarda un Excel (`.xlsx`).

## 6. Lista Mensual

1. Elige el **mes** (últimos 24 meses) → **Ver mes**.
2. Verás cada registro con fecha, día, código, nombre, cargo, entrada, salida,
   Matching Level y **horas trabajadas**, más:
   - **Resumen:** registros, trabajadores, entradas y salidas del mes.
   - **Personas dentro de instalaciones** (conteo de hoy).
3. **Exportar mes** → Excel.
4. **Bloque de seguridad** (parte inferior):
   - **Exportar respaldo de llave** → pide contraseña y crea un archivo `.vault`.
   - **Restaurar respaldo** → pide contraseña y repone `secret.key`.
   - **Exportar auditoría** → Excel con las acciones administrativas.

## 7. Perfiles Biométricos

- Tabla con código, nombre, cargo, días y fecha de registro.
- **Editar**: cambia cargo y/o días **sin volver a capturar el rostro**.
- **Elimina** con confirmación; la acción queda en la **auditoría** cifrada.

## 8. Tema y Colores

1. **Tema y Colores**.
2. Elige una paleta: **Oscuro · Claro/Blanco · Cálido · Frío** → **Aplicar**.
3. Elige el **color de las letras**: automático, Blanco, Negro, Azul, Verde,
   Dorado, Rojo o Gris → **Aplicar color de letra**.
4. La preferencia se guarda y **se mantiene en las próximas sesiones**
   (`data/meta/preferences.json`).

## 9. Chatbot DeliBot

Escribe preguntas en lenguaje natural, por ejemplo:

- *¿Cómo registro un trabajador?*
- *¿Qué es Matching Level?*
- *¿Cómo tomo la entrada y salida?*
- *¿Cuántas personas están dentro?*
- *¿Dónde se guardan los datos?*
- *¿Cómo cambio los colores?*

Si no entiende, lista los temas disponibles.

## 10. Exportaciones a Excel

| Vista | Botón | Contenido |
|-------|-------|-----------|
| Historial y Registros | Exportar | Registros filtrados. |
| Lista Mensual | Exportar mes | Registros del mes elegido. |
| Lista Mensual (seguridad) | Exportar auditoría | Acciones administrativas. |

## 11. Cerrar la aplicación

Botón **Salir** (o cerrar la ventana) → confirma. La cámara se detiene y los
datos quedan guardados. **No desconectes la cámara a la fuerza** mientras hay
una sesión activa.

Continuar → [07 · Datos y archivos](07-datos.md)
