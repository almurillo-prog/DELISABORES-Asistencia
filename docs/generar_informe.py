# -*- coding: utf-8 -*-
"""
Generador del Informe Técnico de DELISABORES en formato Word (.docx).

Uso:
    python docs/generar_informe.py

Salida:
    docs/Informe Técnico - DELISABORES.docx
"""

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(BASE_DIR, "docs", "Informe Técnico - DELISABORES.docx")

GOLD = RGBColor(0xC9, 0xA2, 0x27)
DARK = RGBColor(0x24, 0x18, 0x2E)
GRAY = RGBColor(0x55, 0x55, 0x55)


# ---------------------------------------------------------------- utilidades
def add_toc(doc):
    """Agrega un índice de contenidos actualizable con F9 en Word."""
    p = doc.add_paragraph()
    run = p.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "Índice de contenidos (selecciona y presiona F9 para actualizar en Word)"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (begin, instr, sep, txt, end):
        run._r.append(el)


def add_page_number(section):
    """Número de pie de página."""
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (begin, instr, end):
        run._r.append(el)
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY


def h1(doc, text):
    return doc.add_heading(text, level=1)


def h2(doc, text):
    return doc.add_heading(text, level=2)


def h3(doc, text):
    return doc.add_heading(text, level=3)


def para(doc, text, bold=False, italic=False, size=None, align=None, color=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    if align:
        p.alignment = align
    return p


def bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Bullet")
        p.paragraph_format.space_after = Pt(2)


def numbers(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Number")
        p.paragraph_format.space_after = Pt(2)


def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(10)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "EFEFEF")
        hdr[i]._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = t.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(text))
            run.font.size = Pt(9.5)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def code(doc, text):
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        run = p.add_run(line if line else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(8.5)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Cm(0.5)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "F5F5F5")
        p._p.get_or_add_pPr().append(shd)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def caption(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)


# ---------------------------------------------------------------- documento
def build():
    doc = Document()

    # Estilo base
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    for lvl, color in ((1, DARK), (2, DARK), (3, DARK)):
        st = doc.styles[f"Heading {lvl}"]
        st.font.name = "Calibri"
        st.font.color.rgb = color
        st.font.size = Pt(16 if lvl == 1 else 13 if lvl == 2 else 11.5)

    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    add_page_number(section)

    # ------------------------------------------------------------ portada
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("INFORME TÉCNICO")
    r.bold = True
    r.font.size = Pt(34)
    r.font.color.rgb = DARK

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Sistema de Control de Asistencia del Personal")
    r.bold = True
    r.font.size = Pt(18)
    r.font.color.rgb = GOLD

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Reconocimiento Facial Biométrico con Matching Level")
    r.font.size = Pt(14)
    r.font.color.rgb = GRAY

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("DELISABORES · Perfumería")
    r.bold = True
    r.font.size = Pt(16)

    for _ in range(4):
        doc.add_paragraph()

    for line in (
        "Empresa: DELISABORES (Perfumería)",
        "Versión del sistema: 2.0 — Noviembre 2026",
        "Fecha: 21 de noviembre de 2026",
        "Responsable técnico: _________________________",
        "Repositorio: github.com/almurillo-prog/DELISABORES-Asistencia",
    ):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(line)
        r.font.size = Pt(11.5)
        r.font.color.rgb = GRAY

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ------------------------------------------------------------ índice
    h1(doc, "Índice")
    add_toc(doc)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ------------------------------------------------------------ 1. Resumen
    h1(doc, "1. Resumen")
    para(doc,
         "DELISABORES es un sistema local de control de entrada y salida del personal "
         "basado en reconocimiento facial biométrico. La aplicación registra el rostro de "
         "cada trabajador una sola vez (tres capturas con distintas orientaciones) y lo "
         "identifica automáticamente frente a la cámara en tiempo real, marcando la "
         "ENTRADA en la primera aparición del día y la SALIDA cuando la persona se retira "
         "del encuadre y vuelve a aparecer. El sistema calcula un Matching Level "
         "(porcentaje de similitud coseno) con el modelo ArcFace sobre detección MediaPipe, "
         "permite ajustar el umbral de coincidencia entre 50 % y 99 % y almacena todo de "
         "forma local y cifrada: los vectores faciales se cifran con Fernet y cada evento "
         "de asistencia se firma con HMAC-SHA256 para detectar alteraciones. La interfaz "
         "CustomTkinter ofrece Dashboard, registro de trabajadores, control de asistencia "
         "en vivo, historial con filtros, lista mensual con horas trabajadas, gestión de "
         "perfiles, chatbot de ayuda y sistema de temas de color, con exportación a Excel "
         "en los reportes. Se documentan la arquitectura, los módulos, la lógica de "
         "asistencia, la seguridad y las pruebas de verificación realizadas.")
    para(doc, "Palabras clave: reconocimiento facial, ArcFace, MediaPipe, asistencia, "
              "Matching Level, AES/Fernet, HMAC-SHA256, CustomTkinter.", italic=True)

    # ------------------------------------------------------------ 2. Introducción
    h1(doc, "2. Introducción")
    h2(doc, "2.1 Contexto")
    para(doc,
         "DELISABORES es una empresa de perfumería que requiere controlar de forma "
         "confiable la entrada y salida de su personal. Los métodos manuales (listas en "
         "papel, tarjetas de reloj) son lentos, propensos a errores y no permiten obtener "
         "reportes oportunos; además, el registro manual no evita el fraude de asistencia.")
    h2(doc, "2.2 Problema")
    para(doc, "Se necesita un sistema que:")
    bullets(doc, [
        "Identifique a cada trabajador de forma única y automática, sin tarjetas ni contraseñas.",
        "Registre la hora exacta de entrada y salida de cada jornada.",
        "Distinga quién sigue dentro de las instalaciones y quién ya salió.",
        "Genere historiales y listas mensuales con fecha, cargo, horas y nivel de coincidencia.",
        "Proteja los datos biométricos con criptografía y sin depender de internet.",
    ])
    h2(doc, "2.3 Solución propuesta")
    para(doc,
         "Un sistema de escritorio en Python que combina visión artificial (MediaPipe + "
         "ArcFace), una interfaz gráfica moderna (CustomTkinter) y una capa de "
         "persistencia cifrada (Fernet + HMAC-SHA256), funcionando íntegramente en la "
         "máquina local de la empresa.")

    # ------------------------------------------------------------ 3. Objetivos
    h1(doc, "3. Objetivos")
    h2(doc, "3.1 Objetivo general")
    para(doc,
         "Diseñar e implementar un sistema de control de asistencia por reconocimiento "
         "facial biométrico que registre automáticamente las entradas y salidas del "
         "personal de DELISABORES, con reportes históricos y protección criptográfica de "
         "los datos.")
    h2(doc, "3.2 Objetivos específicos")
    numbers(doc, [
        "Registrar cada trabajador una sola vez mediante tres capturas del rostro.",
        "Identificar en tiempo real al personal frente a la cámara con un nivel de "
        "coincidencia configurable (Matching Level).",
        "Automatizar la marcación: primera aparición del día = ENTRADA; retirada y "
        "regreso = SALIDA.",
        "Contar y mostrar las personas que permanecen dentro de las instalaciones.",
        "Construir un historial y una lista mensual con fecha, día, código, nombre, "
        "cargo, horas y Matching Level.",
        "Cifrar los vectores faciales y firmar cada evento para garantizar integridad.",
        "Ofrecer una interfaz intuitiva con temas de color, chatbot de ayuda y "
        "exportación a Excel.",
    ])

    # ------------------------------------------------------------ 4. Stack
    h1(doc, "4. Stack tecnológico")
    table(doc, ["Capa", "Tecnologías", "Función"], [
        ["Lenguaje", "Python 3.10+", "Lenguaje principal del sistema."],
        ["Visión artificial", "DeepFace (ArcFace), MediaPipe, OpenCV", "Detección y extracción de embeddings faciales."],
        ["Deep learning", "TensorFlow 2.15 / Keras", "Runtime del modelo ArcFace."],
        ["Interfaz gráfica", "CustomTkinter", "Ventanas, tablas, sliders y temas."],
        ["Datos", "Pandas, Msgpack, CSV append-only", "Reportes y almacenamiento estructurado."],
        ["Seguridad", "Fernet (cryptography), HMAC-SHA256, PBKDF2", "Cifrado, firmas y respaldos."],
        ["Reportes", "OpenPyXL", "Exportación a Excel (.xlsx)."],
        ["Utilidades", "NumPy, SciPy, psutil", "Álgebra de vectores y telemetría."],
    ], widths=[3.2, 6.0, 6.5])
    caption(doc, "Tabla 1. Componentes del stack tecnológico.")

    # ------------------------------------------------------------ 5. Arquitectura
    h1(doc, "5. Arquitectura del sistema")
    h2(doc, "5.1 Visión general")
    para(doc,
         "La aplicación es un monolito local: una interfaz orquesta el motor de "
         "reconocimiento (que corre en un proceso separado para no bloquear la UI) y la "
         "capa de persistencia cifrada. No hay servidores ni conexiones externas en "
         "tiempo de ejecución.")
    code(doc, """
+----------------------------------------------------------------------+
|                     gui_app.py  (ReconApp)                          |
|   Interfaz CustomTkinter - Temas - Chatbot - Exportacion Excel      |
|        proceso: enroll / asistencia  -->  multiprocessing.Queue     |
+---------------------+------------------------+----------------------+
                      |                        |
                      v                        v
+----------------------------+   +-----------------------------------+
|     src/ai_engine.py       |   |       src/persistence.py          |
| Camara 640x480 - MediaPipe |-->| Perfiles msgpack - CSV HMAC       |
| ArcFace - ENTRADA/SALIDA   |   | Historial - Dashboard - Auditoria |
+----------------------------+   +-----------------+-----------------+
                                                 |
                                                 v
                                  +-----------------------------------+
                                  |    src/security_manager.py        |
                                  | Fernet - PBKDF2 - secret.key      |
                                  +-----------------------------------+
""")
    caption(doc, "Figura 1. Diagrama de componentes del sistema.")

    h2(doc, "5.2 Modelo de concurrencia")
    bullets(doc, [
        "La interfaz corre en el hilo principal de Tkinter y nunca se bloquea.",
        "ai_camera_worker() se ejecuta en un multiprocessing.Process: TensorFlow puede "
        "tardar ~40 s en cargar sin congelar la ventana.",
        "Los resultados viajan por una multiprocessing.Queue y se consumen con "
        "_handle_worker_result(), con guarda para ignorar widgets ya destruidos.",
        "La tecla ESC o el cierre de la ventana terminan el proceso limpiamente "
        "(status = cancelled).",
    ])

    h2(doc, "5.3 Flujo de datos de una marcación")
    numbers(doc, [
        "Cámara a 30 FPS (640×480); el reconocimiento se ejecuta cada 5º cuadro.",
        "Validación de calidad: brillo, nitidez y tamaño de la cara.",
        "Clasificador Haar confirma que hay rostro (previa de bajo costo).",
        "_represent_faces() ejecuta MediaPipe + ArcFace con align=False y valida el "
        "resultado (descarta el cuadro completo y detecciones con confianza 0).",
        "Similitud coseno contra todos los perfiles: Matching Level (≥ 75 % por defecto) "
        "para marcar; ≥ 50 % para considerar presencia.",
        "Lógica ENTRADA/SALIDA con estado del día, presencia y enfriamiento de 15 s.",
        "log_attendance_event() escribe la fila firmada en employee_log.csv.",
        "La cola entrega el evento a la GUI, que actualiza Dashboard, consola y "
        "personas dentro.",
    ])

    # ------------------------------------------------------------ 6. Módulos
    h1(doc, "6. Descripción técnica de los módulos")
    h2(doc, "6.1 gui_app.py — Interfaz y orquestador (~1 740 líneas)")
    para(doc, "Clase ReconApp(ctk.CTk) con 8 vistas principales:")
    table(doc, ["Vista", "Método", "Contenido"], [
        ["Dashboard", "show_dashboard", "Tarjetas de registrados, entradas, salidas, en instalaciones y último evento."],
        ["Registrar Trabajador", "show_enrollment", "Formulario, consentimiento y cámara de registro (3 etapas)."],
        ["Control de Asistencia", "show_live_attendance", "Slider de Matching Level, INICIAR CÁMARA, personas dentro y consola."],
        ["Historial y Registros", "show_history", "Filtros fecha/cargo/código, tabla de 12 columnas y exportación."],
        ["Lista Mensual", "show_monthly_list", "Reporte por mes, resumen, horas trabajadas y bloque de seguridad."],
        ["Perfiles Biométricos", "show_profiles", "Consulta, edición de cargo/días y eliminación."],
        ["Chatbot DeliBot", "show_chatbot", "Ayuda por palabras clave (~17 reglas)."],
        ["Tema y Colores", "show_theme_settings", "4 paletas y 8 colores de letra persistentes."],
    ], widths=[3.8, 4.2, 7.7])
    caption(doc, "Tabla 2. Vistas de la interfaz principal.")

    h2(doc, "6.2 src/ai_engine.py — Motor de reconocimiento")
    table(doc, ["Parámetro", "Valor", "Descripción"], [
        ["brightness_min / max", "45 / 235", "Rango de brillo aceptable."],
        ["sharpness_min", "20", "Nitidez mínima (varianza del Laplaciano)."],
        ["face_size_ratio", "0.11", "Tamaño mínimo de la cara (fracción del cuadro)."],
        ["skip_frames", "5", "Reconocimiento cada 5 cuadros."],
        ["enroll_dup_threshold", "0.78", "Similitud para detectar rostro duplicado."],
        ["matching_level_threshold", "0.75", "Matching Level por defecto (75 %)."],
        ["presence_sim", "0.50", "Similitud para considerar presencia."],
        ["absence_reset_sec", "10", "Segundos de ausencia para re-armar la SALIDA."],
        ["min_seconds_between_events", "15", "Segundos mínimos entre marcaciones."],
    ], widths=[5.0, 3.0, 7.7])
    caption(doc, "Tabla 3. Configuración centralizada (CONFIG) de ai_engine.py.")

    h2(doc, "6.3 src/persistence.py — Capa de datos")
    bullets(doc, [
        "load_profiles() / save_profiles(): perfiles en msgpack cifrado con Fernet "
        "(clave = código del trabajador).",
        "log_attendance_event(): append-only, valida tipo de evento y rechaza duplicados "
        "(código + fecha + tipo).",
        "_read_employee_events(): recalcula el HMAC de cada fila → columna integrity_ok.",
        "get_daily_history(): agrega ENTRADA + SALIDA por (fecha, código) en 12 columnas.",
        "get_people_inside(): trabajadores cuya última marcación de hoy es ENTRADA.",
        "get_dashboard_stats(): métricas del día para el Dashboard.",
        "log_admin_action() / get_admin_audit_logs(): auditoría cifrada.",
    ])
    h2(doc, "6.4 src/security_manager.py — Núcleo criptográfico")
    bullets(doc, [
        "Llave maestra de 32 bytes en data/security/secret.key (generada con Fernet).",
        "encrypt_data() / decrypt_data(): cifrado simétrico autenticado.",
        "PBKDF2-HMAC-SHA256 con 100 000 iteraciones para el respaldo de la llave.",
        "export_key_backup() / import_key_backup(): archivo .vault con salt de 16 bytes.",
    ])
    h2(doc, "6.5 src/theme.py — Temas y colores")
    para(doc,
         "Cuatro paletas (Oscuro, Claro/Blanco, Cálido, Frío) con 22 claves de color cada "
         "una y ocho opciones de color de letra. Las preferencias se guardan en "
         "data/meta/preferences.json y persisten entre sesiones.")

    # ------------------------------------------------------------ 7. Reconocimiento facial
    h1(doc, "7. Reconocimiento facial")
    h2(doc, "7.1 Pipeline")
    para(doc,
         "Detección con MediaPipe Face Detection y extracción de características con "
         "ArcFace (DeepFace), produciendo un vector de 512 dimensiones normalizado. La "
         "similitud entre rostros se calcula con similitud coseno.")
    h2(doc, "7.2 Hallazgo técnico: align=False")
    para(doc,
         "Durante las pruebas se encontró que el sistema no reconocía a los trabajadores. "
         "La causa raíz se aisló comparando pipelines sobre el mismo cuadro:")
    table(doc, ["Prueba", "Resultado"], [
        ["MediaPipe directo (BGR, sin borde)", "1 cara, confianza 0.89"],
        ["MediaPipe directo (RGB, sin borde)", "1 cara, confianza 0.93"],
        ["DeepFace extract_faces con align=True (default)", "0 caras reales → devuelve la imagen completa (conf. 0.0)"],
        ["DeepFace extract_faces con align=False", "1 cara, caja 192×192, conf. 0.89"],
        ["Haar (control)", "1 cara"],
    ], widths=[9.5, 6.2])
    caption(doc, "Tabla 4. Diagnóstico del detectador (mismo cuadro de prueba).")
    para(doc,
         "Con align=True, DeepFace amplía la imagen con un borde negro y la entrega a "
         "MediaPipe en BGR; en ese formato MediaPipe no detecta el rostro y DeepFace, en "
         "modo tolerante, devuelve la imagen completa como si fuera la cara. El sistema "
         "comparaba entonces el fondo contra los perfiles: nunca coincidía. La solución "
         "fue la función _represent_faces() con align=False y validación del resultado "
         "(confianza > 0 y caja distinta al cuadro), usada por registro, asistencia y "
         "detección de duplicados para garantizar vectores compatibles.")
    h2(doc, "7.3 Registro único con tres tomas")
    numbers(doc, [
        "Etapa 1/3: mire al frente (aquí se verifica que el rostro no esté ya registrado, "
        "umbral 0.78).",
        "Etapa 2/3: giro leve a la izquierda.",
        "Etapa 3/3: giro leve a la derecha.",
        "Vector final = media de los tres embeddings, normalizada con L2.",
    ])
    h2(doc, "7.4 Matching Level")
    bullets(doc, [
        "Porcentaje de similitud (coseno × 100) entre el rostro visto y el vector registrado.",
        "Umbral ajustable 50 %–99 % desde Control de Asistencia (por defecto 75 %).",
        "Se guarda en cada evento y se muestra en Historial y Lista Mensual.",
    ])

    # ------------------------------------------------------------ 8. Asistencia
    h1(doc, "8. Lógica de control de asistencia")
    h2(doc, "8.1 Reglas de negocio")
    table(doc, ["Situación", "Resultado"], [
        ["Primera marcación del día", "ENTRADA (hora, fecha, cargo y Matching Level)."],
        ["Persona sigue frente a la cámara", "Sin eventos nuevos; se cuenta como DENTRO."],
        ["Se retira > 10 s y vuelve a aparecer", "SALIDA."],
        ["Ya tiene entrada y salida", "«JORNADA COMPLETADA»."],
        ["Dos eventos en menos de 15 s", "«Espere Ns para otra marcación»."],
        ["Mismo código + fecha + tipo", "Rechazado (sin duplicados)."],
        ["Día no configurado en el perfil", "Aviso «DIA NO ASIGNADO» (no bloquea)."],
    ], widths=[7.5, 8.2])
    caption(doc, "Tabla 5. Reglas del control de asistencia.")
    h2(doc, "8.2 Presencia y re-armado de la SALIDA")
    para(doc,
         "Cada trabajador tiene un estado {armed, last_seen, last_event}. Al marcar, "
         "armed pasa a False y el sistema pide retirarse. last_seen se actualiza cuando "
         "la similitud supera presence_sim (0.50), incluso por debajo del Matching Level, "
         "lo que permite saber que la persona sigue en el encuadre. La re-armación solo "
         "ocurre cuando vuelve a haber coincidencia y han pasado más de 10 segundos desde "
         "el último avistamiento real. Detalle crítico: last_seen se actualiza DESPUÉS de "
         "evaluar la marcación; si se hiciera antes, la diferencia con el cuadro anterior "
         "sería siempre cero y la SALIDA nunca se re-armaría (bug corregido y probado).")
    h2(doc, "8.3 Calidad de imagen")
    table(doc, ["Validación", "Umbral", "Aviso"], [
        ["Brillo", "45 < media < 235", "ADVERTENCIA: POCA LUZ"],
        ["Nitidez", "varianza Laplaciano > 20", "ADVERTENCIA: ENFOQUE POBRE"],
        ["Tamaño de cara", "> 11 % del ancho", "ACERQUESE O MEJORE LUZ"],
        ["Detección válida", "confianza > 0 y caja ≠ cuadro", "ROSTRO NO DETECTADO"],
    ], widths=[4.5, 5.5, 5.7])
    caption(doc, "Tabla 6. Validaciones de calidad del cuadro.")
    h2(doc, "8.4 Personas dentro de instalaciones")
    para(doc,
         "get_people_inside() devuelve quienes hoy cuya última marcación es ENTRADA. El "
         "conteo se muestra en el Dashboard, en Control de Asistencia (en vivo) y en la "
         "Lista Mensual, y se reinicia cada día.")

    # ------------------------------------------------------------ 9. Seguridad
    h1(doc, "9. Seguridad y privacidad")
    table(doc, ["Dato", "Protección", "Archivo"], [
        ["Vectores faciales y perfiles", "Cifrado Fernet (AES autenticado + HMAC)", "data/profiles/encrypted_registry.bin"],
        ["Llave maestra", "Archivo binario de 32 bytes", "data/security/secret.key"],
        ["Eventos de asistencia", "HMAC-SHA256 por fila", "data/attendance/employee_log.csv"],
        ["Auditoría administrativa", "Msgpack cifrado", "data/meta/admin_audit.bin"],
        ["Respaldo de la llave", "PBKDF2-HMAC-SHA256 (100 000 iter.) + Fernet", "Archivo .vault"],
    ], widths=[4.8, 6.2, 4.7])
    caption(doc, "Tabla 7. Esquema de protección de datos.")
    h2(doc, "9.1 Integridad del historial (HMAC-SHA256)")
    code(doc, """
payload   = "{timestamp}|{codigo_empleado}|{tipo_evento}"
signature = HMAC-SHA256(llave_maestra, payload)   -> 64 hex
""")
    para(doc,
         "Al leer el CSV se recalcula la firma de cada fila con comparación a tiempo "
         "constante (compare_digest) y se expone la columna integrity_ok: cualquier "
         "edición manual del archivo se detecta. El log es append-only y no existe "
         "función de borrado.")
    h2(doc, "9.2 Respaldo de la llave maestra")
    numbers(doc, [
        "Exportar: salt aleatorio de 16 bytes + clave derivada con PBKDF2 (100 000 "
        "iteraciones) + llave cifrada con Fernet → archivo .vault.",
        "Restaurar: se extrae el salt, se deriva la clave con la contraseña y se "
        "sobrescribe secret.key; contraseña incorrecta → False.",
        "Sin llave ni respaldo, los perfiles no se pueden descifrar: hay que volver a "
        "registrar a los trabajadores.",
    ])
    h2(doc, "9.3 Privacidad")
    bullets(doc, [
        "No se almacenan fotografías: solo el vector numérico de 512 dimensiones.",
        "Consentimiento informado obligatorio antes de abrir la cámara.",
        "Procesamiento 100 % local: sin internet, sin servidores, sin nube.",
        "La eliminación de un perfil borra el vector cifrado y queda en auditoría.",
    ])

    # ------------------------------------------------------------ 10. Interfaz
    h1(doc, "10. Interfaz de usuario")
    h2(doc, "10.1 Navegación")
    para(doc,
         "Sidebar con Dashboard, Registrar Trabajador, Control de Asistencia, Historial y "
         "Registros, Lista Mensual, Perfiles Biométricos, Chatbot de Ayuda, Tema y "
         "Colores y Salir. El decorador _track_view conserva la vista activa para "
         "repintar al cambiar de tema sin perder filtros.")
    h2(doc, "10.2 Temas y colores")
    table(doc, ["Paleta", "Modo", "Sidebar", "Principal"], [
        ["Oscuro", "dark", "#24182E", "#5B2C6F (violeta)"],
        ["Claro / Blanco", "light", "#FFFFFF", "#2C74B3 (azul)"],
        ["Cálido", "dark", "#3E2723", "#E67E22 (naranja)"],
        ["Frío", "dark", "#1A2634", "#2980B9 (azul frío)"],
    ], widths=[4.0, 2.5, 4.0, 5.2])
    caption(doc, "Tabla 8. Paletas de color disponibles (más 8 colores de letra).")
    h2(doc, "10.3 Chatbot DeliBot")
    para(doc,
         "Asistente con ~17 reglas por palabras clave (registro, Matching Level, "
         "entrada/salida, historial, lista mensual, perfiles, personas dentro, seguridad, "
         "temas, exportación y solución de problemas) y respuesta por defecto que lista "
         "los temas disponibles.")
    h2(doc, "10.4 Exportaciones")
    bullets(doc, [
        "Historial y Registros → Excel con los filtros aplicados.",
        "Lista Mensual → Excel del mes seleccionado.",
        "Auditoría → Excel de las acciones administrativas.",
    ])

    # ------------------------------------------------------------ 11. Datos
    h1(doc, "11. Datos y persistencia")
    h2(doc, "11.1 Estructura de la carpeta data/")
    code(doc, """
data/
├── attendance/employee_log.csv       # Log de asistencia (HMAC por fila)
├── attendance/master_log.csv         # Legado del prototipo academico
├── attendance/active_session.json    # Legado
├── meta/admin_audit.bin              # Auditoria cifrada
├── meta/classes.json                 # Legado
├── meta/preferences.json             # Tema y color de letra
├── profiles/encrypted_registry.bin   # Perfiles biometricos cifrados
└── security/secret.key               # Llave maestra
""")
    h2(doc, "11.2 Columnas del log de asistencia")
    table(doc, ["#", "Columna", "Ejemplo"], [
        ["1", "timestamp", "2026-11-20T21:38:44.107341"],
        ["2", "fecha", "2026-11-20"],
        ["3", "dia", "viernes"],
        ["4", "hora", "21:38:44"],
        ["5", "codigo_empleado", "1024469411"],
        ["6", "nombre", "angie murillo"],
        ["7", "cargo", "Gerente General"],
        ["8", "tipo_evento", "ENTRADA / SALIDA"],
        ["9", "matching_level", "77.4"],
        ["10", "signature", "98f58d51… (HMAC-SHA256)"],
    ], widths=[1.2, 5.0, 9.5])
    caption(doc, "Tabla 9. Columnas de data/attendance/employee_log.csv.")
    h2(doc, "11.3 Vista agregada de reportes")
    para(doc,
         "get_daily_history() une los eventos por (fecha, código) y devuelve 12 columnas: "
         "fecha, día, código, nombre, cargo, hora_entrada, hora_salida, matching_level "
         "(máximo), matching_entrada, matching_salida, horas_trabajadas e integrity_ok.")

    # ------------------------------------------------------------ 12. Pruebas
    h1(doc, "12. Pruebas y resultados")
    table(doc, ["Prueba", "Resultado"], [
        ["Sintaxis (py_compile de los 4 módulos)", "OK"],
        ["Instanciación de las 8 vistas de la interfaz", "OK (VISTAS OK)"],
        ["Detección con el método corregido", "1 rostro, confianza 0.89"],
        ["Registro → asistencia → historial → lista mensual (datos de prueba)", "OK, datos restaurados al final"],
        ["Flujo completo ENTRADA + SALIDA con cámara falsa", "OK (ML 100 %)"],
        ["Prueba por fases de presencia (ver detalle abajo)", "OK (1 ENTRADA y 1 SALIDA)"],
        ["Aplicación de las 4 paletas y 8 colores de letra", "OK, persiste entre sesiones"],
        ["Integridad HMAC de las filas del historial", "OK (integrity_ok = True)"],
    ], widths=[11.0, 4.7])
    caption(doc, "Tabla 10. Resumen de pruebas de verificación.")
    h2(doc, "12.1 Prueba por fases de la lógica ENTRADA/SALIDA")
    table(doc, ["Fase", "Tiempo", "Escenario", "Esperado / Obtenido"], [
        ["A", "0–8 s", "Persona presente", "ENTRADA ✓"],
        ["B", "8–22 s", "Sigue presente sin retirarse", "Ningún evento ✓"],
        ["B2", "22–30 s", "Parpadeos < 10 s", "Ningún evento ✓"],
        ["C", "30–42 s", "Ausencia continua > 10 s", "Ningún evento ✓"],
        ["D", "42–58 s", "Regresa a aparecer", "SALIDA ✓"],
    ], widths=[1.5, 2.5, 6.0, 5.7])
    caption(doc, "Tabla 11. Secuencia de la prueba con cámara falsa (FakeCap).")
    para(doc,
         "Resultado: exactamente un evento ENTRADA y un evento SALIDA, con fila en "
         "Historial y Registros y en Lista Mensual, y personas dentro = [] tras la salida. "
         "La primera versión de esta prueba falló porque last_seen se actualizaba antes de "
         "comprobar la ausencia (diferencia siempre 0); el defecto se corrigió moviendo la "
         "actualización de presencia después de evaluar la marcación.")

    # ------------------------------------------------------------ 13. Conclusiones
    h1(doc, "13. Conclusiones")
    numbers(doc, [
        "El sistema cumple el objetivo de controlar entradas y salidas sin tarjetas ni "
        "credenciales, usando únicamente el rostro del trabajador.",
        "El alineamiento correcto del pipeline de detección (align=False) fue determinante: "
        "un detalle por defecto de DeepFace provocaba que el fondo se tratara como rostro y "
        "el reconocimiento fallara.",
        "La lógica de presencia permite distinguir «sigue dentro» de «se retiró», evitando "
        "salidas falsas y permitiendo el conteo de personas en instalaciones.",
        "La protección criptográfica (Fernet + HMAC-SHA256 + PBKDF2) garantiza "
        "confidencialidad e integridad de los datos biométricos y de asistencia, con "
        "tratamiento 100 % local.",
        "La arquitectura en módulos (interfaz, motor de IA, persistencia, seguridad, temas) "
        "facilita el mantenimiento y las pruebas.",
        "Los reportes (historial, lista mensual, exportación Excel) responden a las "
        "necesidades de gestión de DELISABORES.",
    ])
    h2(doc, "13.1 Trabajo futuro")
    bullets(doc, [
        "Reconocimiento con mascarilla o gafas mediante modelos adicionales.",
        "Reportes automáticos por correo y alertas de jornada incompleta.",
        "Múltiples cámaras y modo pass-through para terminal de recepción.",
        "Copias de respaldo automáticas cifradas del log de asistencia.",
    ])

    # ------------------------------------------------------------ 14. Referencias
    h1(doc, "14. Referencias")
    refs = [
        "Deng, J., Guo, J., Xue, N., Zafeiriou, S. (2019). ArcFace: Additive Angular "
        "Margin Loss for Deep Face Recognition. CVPR.",
        "Lugaresi, C. et al. (2019). MediaPipe: A Framework for Building Perception "
        "Pipelines. arXiv:1906.08172.",
        "Serengil, S., Ozpinar, A. (2020). DeepFace: Facial Attribute Analysis Using "
        "Convolutional Neural Networks. SSRN.",
        "RFC 2104 — HMAC: Keyed-Hashing for Message Authentication. IETF.",
        "RFC 8018 — PKCS #5: Password-Based Cryptography Specification (PBKDF2). IETF.",
        "Fernet — especificación de tokens simétricos (cryptography.io).",
        "Python Software Foundation — Documentación de Python 3.10.",
        "OpenCV — Open Source Computer Vision Library.",
        "Google — TensorFlow 2.15 / Keras.",
        "CustomTkinter — Documentación de la biblioteca de interfaz.",
    ]
    for i, r in enumerate(refs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.add_run(f"[{i}] ").bold = True
        p.add_run(r)

    doc.save(OUT_PATH)
    print(f"Informe generado: {OUT_PATH}")


if __name__ == "__main__":
    build()
