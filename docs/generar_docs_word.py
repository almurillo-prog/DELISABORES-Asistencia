# -*- coding: utf-8 -*-
"""
Generador de la Documentación Técnica y el Manual de Usuario de DELISABORES.

Uso:
    python docs/generar_docs_word.py

Salidas:
    docs/Documentación Técnica - DELISABORES.docx
    docs/Manual de Usuario - DELISABORES.docx
"""

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(BASE_DIR, "docs")

GOLD = RGBColor(0xC9, 0xA2, 0x27)
DARK = RGBColor(0x24, 0x18, 0x2E)
BLUE = RGBColor(0x2C, 0x74, 0xB3)
GRAY = RGBColor(0x55, 0x55, 0x55)

AUTOR = "Angie Murillo"
CORREO = "almurillo@ut.edu.co"
FECHA = "21 de noviembre de 2026"
REPO = "github.com/almurillo-prog/DELISABORES-Asistencia"


# ---------------------------------------------------------------- helpers
def add_field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t"); txt.text = placeholder
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    for el in (begin, it, sep, txt, end):
        run._r.append(el)
    return run


def add_toc(doc):
    p = doc.add_paragraph()
    add_field(p, 'TOC \\o "1-3" \\h \\z \\u',
              "Índice de contenidos (clic aquí y presiona F9 para actualizar en Word)")


def add_footer(section, label):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"DELISABORES · {label} · Página ")
    r.font.size = Pt(8.5); r.font.color.rgb = GRAY
    run = add_field(p, "PAGE", "1")
    run.font.size = Pt(8.5); run.font.color.rgb = GRAY


def new_doc(footer_label):
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    for lvl, size in ((1, 16), (2, 13), (3, 11.5)):
        st = doc.styles[f"Heading {lvl}"]
        st.font.name = "Calibri"
        st.font.color.rgb = DARK
        st.font.size = Pt(size)
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    add_footer(section, footer_label)
    return doc


def cover(doc, doc_type, subtitle):
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(doc_type); r.bold = True; r.font.size = Pt(30); r.font.color.rgb = DARK

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Sistema de Control de Asistencia del Personal")
    r.bold = True; r.font.size = Pt(17); r.font.color.rgb = GOLD

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(subtitle); r.font.size = Pt(13); r.font.color.rgb = GRAY

    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("DELISABORES · Perfumería"); r.bold = True; r.font.size = Pt(15)

    for _ in range(3):
        doc.add_paragraph()
    for line in (
        f"Autor(a): {AUTOR} — {CORREO}",
        "Versión del sistema: 2.0",
        f"Fecha: {FECHA}",
        f"Repositorio: {REPO}",
        "Documento de uso interno",
    ):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(line); r.font.size = Pt(11); r.font.color.rgb = GRAY

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def control_tabla(doc, descripcion):
    h1(doc, "Control del documento")
    table(doc, ["Versión", "Fecha", "Autor(a)", "Descripción"], [
        ["1.0", "21/11/2026", AUTOR,
         descripcion],
    ], widths=[2.0, 2.6, 4.4, 6.7])
    para(doc, "Este documento se mantiene sincronizado con el repositorio del sistema. "
              "Para regenerarlo tras cambios en el proyecto, ejecute "
              "python docs/generar_docs_word.py.", italic=True, size=9, color=GRAY)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def indice(doc):
    h1(doc, "Índice")
    add_toc(doc)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def h1(doc, text):
    return doc.add_heading(text, level=1)


def h2(doc, text):
    return doc.add_heading(text, level=2)


def h3(doc, text):
    return doc.add_heading(text, level=3)


def para(doc, text, bold=False, italic=False, size=None, color=None,
         align=None, space_after=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold; run.italic = italic
    if size: run.font.size = Pt(size)
    if color: run.font.color.rgb = color
    if align: p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def note(doc, text, label="Nota"):
    p = doc.add_paragraph()
    r1 = p.add_run(f"{label}: ")
    r1.bold = True; r1.font.color.rgb = BLUE; r1.font.size = Pt(10)
    r2 = p.add_run(text); r2.font.size = Pt(10)
    p.paragraph_format.left_indent = Cm(0.4)
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "EAF2FB"); pPr.append(shd)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)


def bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Bullet")
        p.paragraph_format.space_after = Pt(2)


def numbers(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Number")
        p.paragraph_format.space_after = Pt(2)


def table(doc, headers, rows, widths=None, font_size=9.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        run = p.add_run(text)
        run.bold = True; run.font.size = Pt(font_size)
        shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "EFEFEF")
        hdr[i]._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = t.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(text))
            run.font.size = Pt(font_size - 0.5)
            cells[i].paragraphs[0].paragraph_format.space_after = Pt(1)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code(doc, text, size=8.5):
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        run = p.add_run(line if line else " ")
        run.font.name = "Consolas"; run.font.size = Pt(size)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Cm(0.4)
        p.paragraph_format.line_spacing = 1.0
        shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "F5F5F5")
        p._p.get_or_add_pPr().append(shd)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def caption(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.italic = True; run.font.size = Pt(8.5); run.font.color.rgb = GRAY
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)


# ======================================================================
#  DOCUMENTO 1 · DOCUMENTACIÓN TÉCNICA
# ======================================================================
def build_tecnica():
    doc = new_doc("Documentación Técnica")
    cover(doc, "DOCUMENTACIÓN TÉCNICA",
          "Reconocimiento Facial Biométrico con Matching Level")
    control_tabla(doc, "Emisión inicial de la documentación técnica del sistema.")
    indice(doc)

    # ---------------------------------------------------------- 1
    h1(doc, "1. Introducción")
    h2(doc, "1.1 Propósito")
    para(doc,
         "Este documento describe de forma integral el sistema DELISABORES de control de "
         "asistencia del personal: su análisis de requisitos, arquitectura, diseño "
         "detallado de módulos, modelo de datos, mecanismos de seguridad, interfaz, "
         "procedimientos de instalación y operación, y las pruebas de verificación "
         "realizadas. Está dirigido a desarrolladores, administradores del sistema y "
         "evaluadores técnicos que necesiten comprender, mantener o auditar la solución.")
    h2(doc, "1.2 Alcance")
    para(doc,
         "La documentación cubre la totalidad del repositorio "
         f"({REPO}): los módulos de interfaz, motor de reconocimiento, persistencia, "
         "seguridad y temas, además de las utilidades y los archivos de datos. No cubre "
         "la infraestructura de red de la empresa ni políticas organizacionales externas.")
    h2(doc, "1.3 Público objetivo")
    bullets(doc, [
        "Desarrolladores que mantendrán o extenderán el sistema.",
        "Administradores que instalarán y operarán la aplicación.",
        "Evaluadores académicos o técnicos que auditarán el diseño y la seguridad.",
    ])
    h2(doc, "1.4 Definiciones y acrónimos")
    table(doc, ["Término", "Definición"], [
        ["Embedding", "Vector numérico que representa un rostro (512 dimensiones con ArcFace)."],
        ["Matching Level", "Porcentaje de similitud coseno entre el rostro detectado y un perfil registrado."],
        ["ENTRADA / SALIDA", "Primera y segunda marcación del día de un trabajador."],
        ["Presencia", "Condición de que un trabajador continúa frente a la cámara (similitud ≥ 50 %)."],
        ["Re-armado", "Habilitación de una nueva marcación tras detectar la retirada real de la persona."],
        ["HMAC", "Código de autenticación de mensajes basado en hash (aquí SHA-256)."],
        ["Fernet", "Formato de cifrado simétrico autenticado de la biblioteca cryptography."],
        ["PBKDF2", "Función de derivación de claves a partir de contraseña (RFC 8018)."],
        ["Append-only", "Archivo al que solo se agregan registros; no se modifican ni eliminan."],
        ["Mensaje (msgpack)", "Formato binario compacto de serialización de datos."],
    ], widths=[4.0, 11.7])
    caption(doc, "Tabla 1. Glosario de términos técnicos.")

    # ---------------------------------------------------------- 2
    h1(doc, "2. Análisis del sistema")
    h2(doc, "2.1 Descripción general")
    para(doc,
         "DELISABORES es una aplicación de escritorio monolítica y local que automatiza el "
         "control de entrada y salida del personal mediante reconocimiento facial. El "
         "trabajador se registra una sola vez (tres capturas) y, en adelante, la cámara lo "
         "identifica y registra la ENTRADA en su primera aparición del día y la SALIDA "
         "cuando se retira del encuadre y regresa. Toda la información se almacena en la "
         "máquina local, cifrada y firmada, y se presenta en reportes diarios y mensuales "
         "exportables a Excel.")
    h2(doc, "2.2 Requisitos funcionales")
    table(doc, ["ID", "Requisito", "Criterio de aceptación"], [
        ["RF-01", "Registrar trabajador con nombre, código, cargo y días laborables.",
         "El perfil queda cifrado y visible en Perfiles Biométricos."],
        ["RF-02", "Capturar tres tomas del rostro (frente, izquierda, derecha).",
         "El vector final es la media L2-normalizada de las tres tomas."],
        ["RF-03", "Impedir el registro duplicado de un rostro.",
         "Similitud > 0.78 con un perfil existente rechaza el registro."],
        ["RF-04", "Reconocer al trabajador en tiempo real con Matching Level configurable.",
         "Umbral ajustable 50–99 %; por defecto 75 %."],
        ["RF-05", "Marcar ENTRADA en la primera aparición del día.",
         "Se escribe una fila ENTRADA con fecha y hora."],
        ["RF-06", "Marcar SALIDA solo cuando la persona se retira y regresa.",
         "Requiere > 10 s de ausencia real antes de habilitar la salida."],
        ["RF-07", "Mostrar cuántas personas siguen dentro de instalaciones.",
         "Dashboard, Control de Asistencia y Lista Mensual muestran el conteo y nombres."],
        ["RF-08", "Consultar historial con filtros por fecha, cargo y código.",
         "Tabla con 12 columnas y exportación a Excel."],
        ["RF-09", "Generar lista mensual con horas trabajadas.",
         "Agrupación por mes con resumen de entradas y salidas."],
        ["RF-10", "Editar cargo/días y eliminar perfiles.",
         "Los cambios no alteran el vector biométrico."],
        ["RF-11", "Ofrecer temas de color y color de letra persistentes.",
         "Cuatro paletas y ocho colores guardados en preferences.json."],
        ["RF-12", "Asistente de ayuda integrado (DeliBot).",
         "Responde por palabras clave sobre todas las funciones."],
    ], widths=[1.6, 7.6, 6.5])
    caption(doc, "Tabla 2. Requisitos funcionales.")

    h2(doc, "2.3 Requisitos no funcionales")
    table(doc, ["ID", "Categoría", "Requisito"], [
        ["RNF-01", "Rendimiento", "Reconocimiento cada 5º cuadro; la interfaz nunca se bloquea."],
        ["RNF-02", "Rendimiento", "El modelo se carga con aviso visible; primera carga tolerada (~40 s)."],
        ["RNF-03", "Seguridad", "Vectores faciales cifrados en reposo; eventos firmados con HMAC-SHA256."],
        ["RNF-04", "Seguridad", "Respaldo de llave protegido con PBKDF2 (100 000 iteraciones)."],
        ["RNF-05", "Privacidad", "Sin imágenes almacenadas; consentimiento obligatorio; operación local."],
        ["RNF-06", "Usabilidad", "Interfaz en español, tema claro/oscuro, mensajes de estado claros."],
        ["RNF-07", "Portabilidad", "Windows 10/11; Python 3.10+; sin dependencias de red en ejecución."],
        ["RNF-08", "Mantenibilidad", "Arquitectura modular; configuración centralizada en CONFIG."],
    ], widths=[1.6, 2.8, 11.3])
    caption(doc, "Tabla 3. Requisitos no funcionales.")

    h2(doc, "2.4 Actores del sistema")
    table(doc, ["Actor", "Descripción", "Interacción"], [
        ["Administrador", "Personal autorizado que registra trabajadores, ajusta el Matching Level y gestiona perfiles.", "Todas las vistas; respaldo de llave."],
        ["Trabajador", "Persona registrada que marca su entrada y salida frente a la cámara.", "Se ubica frente a la cámara; no opera la interfaz."],
        ["Sistema", "Motor de reconocimiento y lógica de negocio.", "Detecta, compara, decide y persiste."],
    ], widths=[3.2, 8.0, 4.5])
    caption(doc, "Tabla 4. Actores del sistema.")

    h2(doc, "2.5 Casos de uso principales")
    table(doc, ["CU", "Caso de uso", "Actor", "Resumen"], [
        ["CU-01", "Registrar trabajador", "Administrador", "Formulario + tres capturas; detecta duplicados."],
        ["CU-02", "Marcar entrada", "Trabajador", "Primera coincidencia del día escribe ENTRADA."],
        ["CU-03", "Marcar salida", "Trabajador", "Retirada > 10 s y regreso escribe SALIDA."],
        ["CU-04", "Consultar historial", "Administrador", "Filtros por fecha/cargo/código y exportación."],
        ["CU-05", "Consultar lista mensual", "Administrador", "Agrupación mensual, horas y exportación."],
        ["CU-06", "Gestionar perfiles", "Administrador", "Editar cargo/días o eliminar perfil."],
        ["CU-07", "Cambiar tema", "Administrador", "Paleta y color de letra persistentes."],
        ["CU-08", "Respaldar llave", "Administrador", "Exportar/restaurar .vault con contraseña."],
        ["CU-09", "Consultar ayuda", "Administrador", "DeliBot responde por palabras clave."],
    ], widths=[1.5, 4.0, 3.2, 7.0])
    caption(doc, "Tabla 5. Casos de uso principales.")

    h2(doc, "2.6 Restricciones y supuestos")
    bullets(doc, [
        "Una sola cámara por instalación (índice 0), resolución 640×480.",
        "Un trabajador tiene como máximo una ENTRADA y una SALIDA por día.",
        "La cámara debe estar en un punto de luz estable y sin contraluz fuerte.",
        "El equipo debe disponer de Python 3.10 y ~2 GB libres para dependencias.",
        "El sistema no sincroniza datos entre equipos; es local por diseño.",
    ])

    # ---------------------------------------------------------- 3
    h1(doc, "3. Arquitectura del sistema")
    h2(doc, "3.1 Vista de componentes")
    para(doc,
         "La aplicación se organiza en cinco componentes con responsabilidades separadas. "
         "La interfaz orquesta; el motor de IA corre en un proceso independiente; la "
         "persistencia encapsula el acceso a datos; la seguridad provee cifrado y firmas; "
         "y los temas centralizan la apariencia.")
    code(doc, """
+----------------------------------------------------------------------+
|                     gui_app.py  (ReconApp)                          |
|   Interfaz CustomTkinter · Sidebar · Temas · Chatbot · Excel        |
|   Proceso hijo: enroll / asistencia  -->  multiprocessing.Queue     |
+---------------------+------------------------+----------------------+
                      |                        |
                      v                        v
+----------------------------+   +-----------------------------------+
|     src/ai_engine.py       |   |       src/persistence.py          |
| Cámara 640x480 · MediaPipe |-->| Perfiles msgpack · CSV HMAC      |
| ArcFace · ENTRADA/SALIDA   |   | Historial · Dashboard · Auditoría |
+----------------------------+   +-----------------+-----------------+
                                                 |
                                                 v
                                  +-----------------------------------+
                                  |    src/security_manager.py        |
                                  | Fernet · PBKDF2 · secret.key      |
                                  +-----------------------------------+
                                  +-----------------------------------+
                                  |       src/theme.py                |
                                  | Paletas · Preferencias JSON       |
                                  +-----------------------------------+
""")
    caption(doc, "Figura 1. Diagrama de componentes.")

    h2(doc, "3.2 Vista de despliegue")
    para(doc,
         "Despliegue monolítico en un único equipo Windows con webcam. No existen "
         "servidores, servicios en la nube ni bases de datos externas. El estado completo "
         "reside en la carpeta data/ junto al ejecutable Python y su entorno virtual.")
    table(doc, ["Elemento", "Descripción"], [
        ["Equipo", "PC con Windows 10/11, Python 3.10, webcam USB/integrada."],
        ["Proceso principal", "gui_app.py (interfaz Tkinter)."],
        ["Proceso hijo", "ai_camera_worker (se lanza bajo demanda y termina al cerrar la cámara)."],
        ["Almacenamiento", "data/profiles (cifrado), data/attendance (CSV), data/meta, data/security."],
        ["Dependencias", "TensorFlow, DeepFace, MediaPipe, OpenCV, CustomTkinter, pandas, cryptography."],
    ], widths=[4.0, 11.7])
    caption(doc, "Tabla 6. Elementos de despliegue.")

    h2(doc, "3.3 Modelo de concurrencia")
    table(doc, ["Elemento", "Tipo", "Función"], [
        ["ReconApp", "Hilo principal", "Bucle de eventos Tkinter; nunca ejecuta inferencia."],
        ["ai_camera_worker", "Proceso (multiprocessing.Process)", "Captura, detección, matching y marcación."],
        ["result_queue", "multiprocessing.Queue", "Transporta resultados e información de estado."],
        ["stop_event", "multiprocessing.Event", "Solicita la terminación ordenada del proceso."],
        ["_load_model", "Hilo interno del proceso", "Precarga ArcFace mostrando un spinner."],
    ], widths=[4.0, 5.2, 6.5])
    caption(doc, "Tabla 7. Elementos de concurrencia.")
    para(doc,
         "La separación en proceso evita que la carga de TensorFlow (~40 s la primera vez) "
         "congele la interfaz. Los resultados se consumen con _handle_worker_result(), "
         "protegido por _widget(name) para ignorar mensajes de vistas ya destruidas.")

    h2(doc, "3.4 Flujos principales")
    h3(doc, "3.4.1 Registro de un trabajador")
    code(doc, """
Formulario (nombre, código, cargo, días, consentimiento)
    -> ai_camera_worker("enroll")
        -> 3 capturas con ESPACIO (frente, izquierda, derecha)
        -> Etapa 1: detección de duplicado (similitud > 0.78 -> rechazo)
        -> Vector = media L2-normalizada de los 3 embeddings
    -> persistence.save_profiles()  [msgpack + Fernet]
    -> data/profiles/encrypted_registry.bin
""")
    h3(doc, "3.4.2 Marcación de asistencia")
    code(doc, """
Cámara 30 FPS (640x480)
    -> cada 5º cuadro: validación de calidad (brillo, nitidez, tamaño)
    -> Haar (previa) -> _represent_faces() [MediaPipe + ArcFace, align=False]
    -> similitud coseno contra todos los perfiles
        >= Matching Level (75 %)  -> candidato a marcar
        >= 50 %                   -> presencia (sigue frente a la cámara)
    -> lógica ENTRADA/SALIDA (estado del día + presence_state + cooldown 15 s)
    -> persistence.log_attendance_event()  [fila firmada HMAC]
    -> result_queue -> GUI (Dashboard, consola, personas dentro)
""")
    h3(doc, "3.4.3 Reportes")
    code(doc, """
employee_log.csv (append-only, firmado)
    -> _read_employee_events(): recalcula HMAC por fila -> integrity_ok
    -> get_daily_history(fecha, código, cargo)
        -> agrupa ENTRADA + SALIDA por (fecha, código) -> DataFrame 12 columnas
    -> tabla GUI -> exportación Excel (openpyxl)
""")

    h2(doc, "3.5 Decisiones de arquitectura")
    table(doc, ["Decisión", "Alternativas", "Justificación"], [
        ["align=False en DeepFace.represent", "align=True (por defecto)", "Con align=True MediaPipe no detecta sobre el borde negro en BGR y DeepFace devuelve el fondo como rostro."],
        ["Detección Haar + MediaPipe cada 5 cuadros", "MediaPipe en cada cuadro", "Haar es barato y filtra cuadros vacíos; reduce carga de CPU."],
        ["Tres tomas promediadas", "Una sola captura", "Reduce varianza por luz/ángulo y mejora la robustez del vector."],
        ["CSV append-only firmado", "Base de datos con permisos", "Integridad verificable sin infraestructura adicional."],
        ["Proceso separado para la cámara", "Hilo dentro de la GUI", "TensorFlow bloquea; el proceso aísla la carga y permite terminación limpia."],
        ["Umbral de presencia independiente (50 %)", "Usar solo el Matching Level", "Distingue «sigue dentro» de «se retiró» aunque un cuadro no alcance el umbral."],
        ["Preferencias en JSON", "Base de datos", "Suficiente para dos valores y editable manualmente."],
    ], widths=[5.0, 4.3, 6.4])
    caption(doc, "Tabla 8. Decisiones de arquitectura y su justificación.")

    # ---------------------------------------------------------- 4
    h1(doc, "4. Diseño detallado de los módulos")
    h2(doc, "4.1 Estadísticas del código")
    table(doc, ["Archivo", "Líneas", "Funciones", "Clases", "Responsabilidad"], [
        ["gui_app.py", "1 743", "55", "1", "Interfaz y orquestación"],
        ["src/ai_engine.py", "592", "8", "0", "Cámara y reconocimiento"],
        ["src/persistence.py", "538", "24", "1", "Persistencia e integridad"],
        ["src/security_manager.py", "114", "7", "1", "Cifrado y respaldos"],
        ["src/theme.py", "182", "3", "0", "Temas y preferencias"],
        ["recover_class.py", "88", "1", "0", "Utilidad heredada (CLI)"],
        ["src/__init__.py", "1", "0", "0", "Marcador de paquete"],
        ["Total", "3 258", "98", "3", ""],
    ], widths=[4.3, 2.1, 2.3, 1.8, 5.2])
    caption(doc, "Tabla 9. Estadísticas del código fuente (análisis con AST).")

    h2(doc, "4.2 gui_app.py — Interfaz y orquestador")
    para(doc,
         "Define la clase ReconApp(ctk.CTk), construye el sidebar, aplica el tema activo "
         "(self.T), administra la cola de resultados del proceso de cámara y expone una "
         "vista por funcionalidad. El decorador @_track_view registra la vista actual para "
         "que apply_theme() y _refresh_view() la repinten sin perder filtros.")
    table(doc, ["Vista", "Método", "Contenido"], [
        ["Dashboard", "show_dashboard", "Tarjetas de registrados, entradas, salidas, en instalaciones, último evento."],
        ["Registrar Trabajador", "show_enrollment", "Formulario, consentimiento y cámara de registro."],
        ["Control de Asistencia", "show_live_attendance", "Slider de Matching Level, INICIAR CÁMARA, personas dentro, consola."],
        ["Historial y Registros", "show_history", "Filtros fecha/cargo/código, tabla de 12 columnas, exportación."],
        ["Lista Mensual", "show_monthly_list", "Selector de mes, resumen, horas, seguridad y exportación."],
        ["Perfiles Biométricos", "show_profiles", "Consulta, edición de cargo/días y eliminación."],
        ["Chatbot DeliBot", "show_chatbot", "Ayuda por palabras clave (~17 reglas)."],
        ["Tema y Colores", "show_theme_settings", "Cuatro paletas y ocho colores de letra."],
        ["Auditoría (interna)", "show_admin_audit", "Tabla de acciones administrativas y exportación."],
    ], widths=[4.2, 4.6, 6.9])
    caption(doc, "Tabla 10. Vistas de la interfaz.")
    para(doc, "Orquestación de la cámara:")
    bullets(doc, [
        "_start_camera_worker(mode, data, threshold) lanza un multiprocessing.Process con ai_camera_worker.",
        "_listen_for_result(proc) consume la cola y despacha a _handle_worker_result(res).",
        "_handle_worker_result procesa success, enrolled, duplicate, error, cancelled e info.",
        "_finalize_worker(proc) limpia el proceso y restaura el estado de la vista.",
    ])

    h2(doc, "4.3 src/ai_engine.py — Motor de reconocimiento")
    para(doc, "Configuración centralizada (CONFIG):")
    table(doc, ["Parámetro", "Valor", "Descripción"], [
        ["brightness_min / brightness_max", "45 / 235", "Rango de brillo aceptable."],
        ["sharpness_min", "20", "Nitidez mínima (varianza del Laplaciano)."],
        ["face_size_ratio", "0.11", "Tamaño mínimo de la cara (fracción del ancho)."],
        ["skip_frames", "5", "Reconocimiento cada 5 cuadros."],
        ["enroll_dup_threshold", "0.78", "Similitud para rechazar un rostro duplicado."],
        ["matching_level_threshold", "0.75", "Matching Level por defecto."],
        ["presence_sim", "0.50", "Similitud para considerar presencia."],
        ["cooldown_sec", "8", "Enfriamiento general."],
        ["absence_reset_sec", "10", "Ausencia necesaria para re-armar la SALIDA."],
        ["min_seconds_between_events", "15", "Tiempo mínimo entre marcaciones."],
        ["debug_mode", "False", "Telemetría CPU/RAM/FPS cada 10 cuadros."],
    ], widths=[6.0, 2.5, 7.2])
    caption(doc, "Tabla 11. Configuración centralizada de ai_engine.py.")

    para(doc, "Funciones principales:")
    table(doc, ["Función", "Descripción"], [
        ["_get_deepface()", "Importación perezosa de DeepFace (arranque rápido de la UI)."],
        ["_clean_text(text)", "Quita tildes y eñes para comparaciones y textos en pantalla."],
        ["_cosine_similarity(a, b)", "Similitud coseno entre dos vectores."],
        ["_get_face_cascade() / _detect_faces(gray)", "Detector Haar reutilizable para la previa."],
        ["_represent_faces(frame)", "Núcleo: MediaPipe + ArcFace con align=False y validación del resultado."],
        ["ai_camera_worker(...)", "Proceso principal en modos enroll y attendance."],
    ], widths=[6.5, 9.2])
    caption(doc, "Tabla 12. Funciones de ai_engine.py.")

    h3(doc, "4.3.1 Validación de la detección")
    para(doc,
         "_represent_faces() descarta cualquier resultado cuya confianza sea 0, cuya caja "
         "tenga ancho o alto nulo, o cuya caja cubra prácticamente todo el cuadro (lo que "
         "DeepFace devuelve cuando no encuentra rostro en modo tolerante). Así se evita "
         "calcular vectores basura con el fondo de la imagen.")
    h3(doc, "4.3.2 Máquina de estados de la marcación")
    code(doc, """
Por cuadro con rostro válido:
    best_any/any_id    = mejor similitud sin umbral
    best_dist/match_id = mejor similitud >= Matching Level

    if match_id:
        pstate = presence_state[match_id]        # {armed, last_seen, last_event}
        if not pstate.armed and (now - pstate.last_seen) > 10:
            pstate.armed = True                  # la persona se retiró de verdad
        if tipo is None:      -> "JORNADA COMPLETADA"
        elif not armed:       -> "Retírese y vuelva para la SALIDA"
        elif cooldown 15 s:   -> "Espere Ns..."
        else:
            log_attendance_event(...)            # ENTRADA o SALIDA
            pstate.armed = False; pstate.last_event = now

    # DESPUÉS de evaluar la marcación:
    if any_id and best_any >= 0.50:
        presence_state[any_id].last_seen = now   # sigue presente
""")
    para(doc,
         "El orden es intencional: last_seen debe actualizarse al final. Si se actualizara "
         "antes, la diferencia con el cuadro anterior sería siempre 0 y el re-armado de la "
         "SALIDA nunca ocurriría (defecto detectado y corregido durante las pruebas).")

    h2(doc, "4.4 src/persistence.py — Capa de datos")
    table(doc, ["Función", "Descripción"], [
        ["load_profiles() / save_profiles()", "Perfiles en msgpack cifrado; clave = código del trabajador."],
        ["update_profile_metadata(code, cargo, dias)", "Edita cargo/días sin tocar el vector."],
        ["delete_profile(code)", "Elimina el perfil y reescribe el archivo cifrado."],
        ["get_cargos()", "Cargos únicos ordenados (perfiles + log)."],
        ["log_attendance_event(data, tipo)", "Append-only, valida tipo, rechaza duplicados y firma HMAC."],
        ["_read_employee_events()", "Lee el CSV y recalcula la firma de cada fila."],
        ["get_today_status_map()", "Mapa {código: {entrada, salida}} del día."],
        ["get_daily_history(fecha, código, cargo)", "DataFrame agregado de 12 columnas."],
        ["get_people_inside()", "Trabajadores cuya última marcación de hoy es ENTRADA."],
        ["get_dashboard_stats()", "Métricas del día para el Dashboard."],
        ["log_admin_action(...) / get_admin_audit_logs()", "Auditoría cifrada de acciones administrativas."],
        ["get_system_telemetry()", "Tamaños de archivos y estado de integridad."],
    ], widths=[6.8, 8.9])
    caption(doc, "Tabla 13. Funciones de persistence.py.")

    h2(doc, "4.5 src/security_manager.py — Núcleo criptográfico")
    table(doc, ["Método", "Descripción"], [
        ["_initialize_key()", "Lee o genera la llave maestra en data/security/secret.key."],
        ["encrypt_data() / decrypt_data()", "Cifrado simétrico autenticado (Fernet)."],
        ["_derive_key_from_password(password, salt)", "PBKDF2-HMAC-SHA256, 32 bytes, 100 000 iteraciones."],
        ["export_key_backup(password, path)", "salt(16) + llave cifrada → archivo .vault."],
        ["import_key_backup(password, path)", "Verifica la contraseña, restaura secret.key y actualiza el cifrador."],
    ], widths=[7.2, 8.5])
    caption(doc, "Tabla 14. Métodos de SecurityManager.")

    h2(doc, "4.6 src/theme.py — Temas y preferencias")
    para(doc,
         "Cuatro paletas con 22 claves de color y ocho opciones de letra. Las preferencias "
         "se guardan en data/meta/preferences.json y se validan al cargar: una paleta o un "
         "color desconocido se sustituye por los valores por defecto.")
    table(doc, ["Paleta", "Modo", "Sidebar", "Color principal"], [
        ["Oscuro", "dark", "#24182E", "#5B2C6F"],
        ["Claro / Blanco", "light", "#FFFFFF", "#2C74B3"],
        ["Cálido", "dark", "#3E2723", "#E67E22"],
        ["Frío", "dark", "#1A2634", "#2980B9"],
    ], widths=[4.0, 2.5, 3.5, 4.5])
    caption(doc, "Tabla 15. Paletas disponibles.")

    h2(doc, "4.7 Otros archivos")
    bullets(doc, [
        "recover_class.py: utilidad CLI heredada del prototipo académico; restaura "
        "«materias» ocultas de data/meta/classes.json y registra la acción en auditoría.",
        "iniciar_delisabores.bat: lanzador de Windows; usa el venv si existe y pausa si hay error.",
    ])

    # ---------------------------------------------------------- 5
    h1(doc, "5. Modelo de datos")
    h2(doc, "5.1 Entidades")
    table(doc, ["Entidad", "Identificador", "Atributos principales"], [
        ["Perfil biométrico", "codigo_empleado", "nombre, vector, cargo, días, fecha_registro"],
        ["Evento de asistencia", "timestamp + código", "fecha, día, hora, tipo, matching_level, firma"],
        ["Preferencias", "único", "palette, text_color"],
        ["Acción de auditoría", "timestamp", "admin_user, event_type, target_id, description"],
    ], widths=[4.2, 3.8, 7.7])
    caption(doc, "Tabla 16. Entidades del modelo de datos.")

    h2(doc, "5.2 Estructura física de archivos")
    table(doc, ["Archivo", "Formato", "Contenido"], [
        ["data/profiles/encrypted_registry.bin", "Fernet(msgpack)", "Perfiles y vectores faciales."],
        ["data/attendance/employee_log.csv", "CSV append-only", "Eventos ENTRADA/SALIDA firmados."],
        ["data/meta/admin_audit.bin", "Fernet(msgpack)", "Auditoría administrativa."],
        ["data/meta/preferences.json", "JSON", "Paleta y color de letra."],
        ["data/security/secret.key", "Binario (32 B)", "Llave maestra."],
        ["data/attendance/master_log.csv", "CSV", "Legado del prototipo académico."],
        ["data/meta/classes.json", "JSON", "Legado del prototipo académico."],
    ], widths=[6.2, 3.5, 6.0])
    caption(doc, "Tabla 17. Archivos de datos del sistema.")

    h2(doc, "5.3 Esquema del log de asistencia")
    table(doc, ["Columna", "Tipo", "Descripción"], [
        ["timestamp", "ISO 8601", "Marca temporal completa."],
        ["fecha", "AAAA-MM-DD", "Fecha de la marcación."],
        ["dia", "texto", "Día de la semana."],
        ["hora", "HH:MM:SS", "Hora local."],
        ["codigo_empleado", "texto", "Código/documento."],
        ["nombre", "texto", "Nombre registrado."],
        ["cargo", "texto", "Cargo al marcar."],
        ["tipo_evento", "ENTRADA | SALIDA", "Tipo de marcación."],
        ["matching_level", "decimal", "Similitud 0–100."],
        ["signature", "hex (64)", "HMAC-SHA256 de timestamp|código|tipo."],
    ], widths=[4.2, 3.8, 7.7])
    caption(doc, "Tabla 18. Columnas de employee_log.csv.")

    h2(doc, "5.4 Vista agregada de reportes")
    para(doc,
         "get_daily_history() devuelve 12 columnas: fecha, día, código, nombre, cargo, "
         "hora_entrada, hora_salida, matching_level (máximo), matching_entrada, "
         "matching_salida, horas_trabajadas e integrity_ok. La integridad del grupo es "
         "verdadera solo si todas las filas tienen firma válida.")
    h2(doc, "5.5 Ciclo de vida del dato")
    numbers(doc, [
        "Registro: se captura el rostro, se calcula el vector medio y se cifra el perfil.",
        "Marcación: se reconoce el rostro, se valida la regla de negocio y se firma el evento.",
        "Reporte: se leen los eventos, se verifica la firma y se agregan por día/mes.",
        "Respaldo: la llave maestra se exporta cifrada con contraseña (.vault).",
        "Eliminación: el perfil se borra del registro cifrado y la acción queda auditada.",
    ])

    # ---------------------------------------------------------- 6
    h1(doc, "6. Seguridad")
    h2(doc, "6.1 Modelo de amenazas y mitigaciones")
    table(doc, ["Amenaza", "Riesgo", "Mitigación"], [
        ["Robo del archivo de perfiles", "Exposición de datos biométricos", "Cifrado Fernet; requiere secret.key."],
        ["Edición manual del CSV", "Fraude de asistencia", "HMAC-SHA256 por fila y columna integrity_ok."],
        ["Pérdida de la llave", "Pérdida de acceso a perfiles", "Respaldo .vault con PBKDF2."],
        ["Suplantación facial", "Marcación por otra persona", "Matching Level configurable y registro único."],
        ["Manipulación del registro", "Alta de perfiles no autorizados", "Auditoría cifrada de acciones."],
        ["Acceso físico al equipo", "Uso no autorizado", "Recomendación de bloqueo de sesión y respaldos externos."],
    ], widths=[4.6, 5.0, 6.1])
    caption(doc, "Tabla 19. Amenazas y mitigaciones.")

    h2(doc, "6.2 Cifrado y gestión de claves")
    bullets(doc, [
        "Llave maestra de 32 bytes generada con Fernet.generate_key() en secret.key.",
        "Perfiles y auditoría se serializan con msgpack y se cifran completos con Fernet.",
        "El respaldo de la llave usa PBKDF2-HMAC-SHA256 (100 000 iteraciones) con salt "
        "aleatorio de 16 bytes y se escribe como [SALT + CIPHERTEXT].",
        "La restauración sobrescribe secret.key y actualiza el cifrador en memoria.",
    ])
    h2(doc, "6.3 Integridad del historial")
    code(doc, """
payload   = "{timestamp}|{codigo_empleado}|{tipo_evento}"
signature = HMAC-SHA256(llave_maestra, payload)  ->  64 hex
verificación: hmac.compare_digest(firma_calculada, firma_guardada)
""")
    para(doc,
         "El log es append-only: no existe función de borrado ni edición. Cualquier cambio "
         "manual rompe la firma y se refleja como integrity_ok = False en la interfaz.")
    h2(doc, "6.4 Privacidad y consentimiento")
    bullets(doc, [
        "No se almacenan fotografías: únicamente el vector numérico de 512 dimensiones.",
        "El registro exige aceptar el consentimiento informado.",
        "Procesamiento 100 % local; sin transmisión de datos a terceros.",
        "Eliminación permanente del perfil bajo solicitud, con registro en auditoría.",
        "Recomendación: aplicar políticas de tratamiento de datos personales vigentes en "
        "la jurisdicción de la empresa (consentimiento, finalidad y seguridad).",
    ])

    # ---------------------------------------------------------- 7
    h1(doc, "7. Interfaz de usuario (diseño técnico)")
    h2(doc, "7.1 Patrón de navegación")
    para(doc,
         "Sidebar fijo con ocho vistas y botón Salir; el área principal se reconstruye en "
         "cada navegación (_clear_view) y se repinta con el tema activo. Los helpers "
         "_label() y _button() aplican colores del tema, y _map_color() traduce nombres "
         "simbólicos (success, danger, warning, info) a la paleta vigente.")
    h2(doc, "7.2 Sistema de temas")
    bullets(doc, [
        "Cuatro paletas: Oscuro, Claro/Blanco, Cálido y Frío.",
        "Ocho colores de letra: auto, Blanco, Negro, Azul, Verde, Dorado, Rojo y Gris.",
        "Persistencia en data/meta/preferences.json; se aplica al instante y se conserva.",
        "apply_theme() actualiza self.T, el sidebar, los botones y la vista activa.",
    ])
    h2(doc, "7.3 Chatbot DeliBot")
    para(doc,
         "Motor de reglas por palabras clave (normaliza minúsculas y quita tildes). "
         "Cubre: saludo, registro, Matching Level, entrada/salida, historial, lista "
         "mensual, perfiles, dashboard, significado de columnas, cargos, días, cámara, "
         "exportación, seguridad, temas, personas dentro y agradecimientos; si no "
         "reconoce la pregunta, ofrece la lista de temas.")
    h2(doc, "7.4 Componentes reutilizables")
    table(doc, ["Helper", "Función"], [
        ["_label(parent, ...)", "Crea etiquetas con el color de texto del tema."],
        ["_button(parent, ...)", "Crea botones con colores y hover del tema."],
        ["_map_color(name)", "Traduce colores simbólicos a la paleta activa."],
        ["_create_stat_card(...)", "Tarjeta de indicador del Dashboard."],
        ["_track_view", "Decorador que registra la vista activa para refrescos."],
        ["_widget(name)", "Devuelve un widget solo si sigue existiendo (evita TclError)."],
    ], widths=[5.5, 10.2])
    caption(doc, "Tabla 20. Helpers de la interfaz.")

    # ---------------------------------------------------------- 8
    h1(doc, "8. Instalación y operación")
    h2(doc, "8.1 Requisitos")
    table(doc, ["Categoría", "Requisito"], [
        ["Sistema operativo", "Windows 10/11 (probado); Linux/macOS con comandos equivalentes."],
        ["Python", "3.10 o superior."],
        ["Hardware", "Webcam 640×480, 4 GB RAM mínimo (8 GB recomendado), ~2 GB de disco."],
        ["Red", "Solo para instalación inicial; ejecución 100 % local."],
    ], widths=[4.3, 11.4])
    caption(doc, "Tabla 21. Requisitos de instalación.")
    h2(doc, "8.2 Procedimiento")
    code(doc, """
py -3.10 -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
python gui_app.py        # o doble clic en iniciar_delisabores.bat
""")
    h2(doc, "8.3 Configuración")
    bullets(doc, [
        "Parámetros del motor: diccionario CONFIG en src/ai_engine.py.",
        "Matching Level: deslizador de la vista Control de Asistencia (50–99 %).",
        "Tema: vista Tema y Colores; se guarda en data/meta/preferences.json.",
        "Datos: carpeta data/ (no versionada en Git).",
    ])
    h2(doc, "8.4 Operación y copias de seguridad")
    numbers(doc, [
        "Respaldar periódicamente la llave maestra desde Lista Mensual → Exportar respaldo.",
        "Guardar el archivo .vault y su contraseña en un medio distinto al equipo.",
        "Revisar la integridad del historial (columna integrity_ok).",
        "No editar employee_log.csv manualmente.",
        "Reiniciar la aplicación después de actualizar el código.",
    ])

    # ---------------------------------------------------------- 9
    h1(doc, "9. Pruebas y aseguramiento de calidad")
    h2(doc, "9.1 Estrategia")
    para(doc,
         "Se combinaron pruebas de sintaxis, instanciación de la interfaz, diagnóstico del "
         "pipeline de visión, pruebas funcionales con cámara simulada (FakeCap) y "
         "verificación de integridad de datos. Todas las pruebas con datos reales se "
         "ejecutaron con respaldo y restauración de los archivos.")
    h2(doc, "9.2 Casos de prueba")
    table(doc, ["ID", "Escenario", "Resultado"], [
        ["CP-01", "Compilación de los cuatro módulos principales", "OK"],
        ["CP-02", "Instanciación y recorrido de las ocho vistas", "OK"],
        ["CP-03", "Detección de rostro con el método corregido", "1 rostro, confianza 0.89"],
        ["CP-04", "Registro → ENTRADA/SALIDA → historial → lista mensual", "OK, datos restaurados"],
        ["CP-05", "Flujo completo con cámara simulada", "ENTRADA + SALIDA, ML 100 %"],
        ["CP-06", "Prueba por fases de presencia", "1 ENTRADA y 1 SALIDA"],
        ["CP-07", "Aplicación de paletas y colores de letra", "OK, persisten entre sesiones"],
        ["CP-08", "Verificación HMAC del historial", "integrity_ok = True"],
    ], widths=[1.7, 9.0, 5.0])
    caption(doc, "Tabla 22. Casos de prueba y resultados.")
    h2(doc, "9.3 Prueba por fases de la lógica ENTRADA/SALIDA")
    table(doc, ["Fase", "Tiempo", "Escenario", "Resultado"], [
        ["A", "0–8 s", "Persona presente", "ENTRADA"],
        ["B", "8–22 s", "Sigue presente sin retirarse", "Sin eventos"],
        ["B2", "22–30 s", "Parpadeos < 10 s", "Sin eventos"],
        ["C", "30–42 s", "Ausencia continua > 10 s", "Sin eventos"],
        ["D", "42–58 s", "Regresa a aparecer", "SALIDA"],
    ], widths=[1.6, 2.4, 6.5, 5.2])
    caption(doc, "Tabla 23. Secuencia de la prueba por fases.")
    para(doc,
         "Resultado global: exactamente un evento ENTRADA y uno SALIDA, con fila en "
         "Historial y Registros y en Lista Mensual, y personas dentro = [] tras la salida.")
    h2(doc, "9.4 Defectos detectados y corregidos")
    table(doc, ["ID", "Síntoma", "Causa raíz", "Corrección"], [
        ["D-01", "«ROSTRO NO REGISTRADO» con perfiles válidos",
         "align=True ampliaba con borde negro y MediaPipe no detectaba; DeepFace devolvía el fondo como rostro.",
         "align=False + validación del resultado en _represent_faces()."],
        ["D-02", "La SALIDA nunca se registraba",
         "last_seen se actualizaba antes de comprobar la ausencia; la diferencia era siempre 0.",
         "Actualizar la presencia después de evaluar la marcación."],
        ["D-03", "SALIDA inmediata estando la persona presente",
         "Umbral de ausencia demasiado corto y sin control de presencia.",
         "presence_sim 0.50 y absence_reset_sec 10 s."],
        ["D-04", "TclError al cerrar una vista durante la cámara",
         "Resultados llegaban a widgets destruidos.",
         "Guarda _widget(name) en _handle_worker_result()."],
    ], widths=[1.3, 4.6, 5.8, 4.0])
    caption(doc, "Tabla 24. Defectos corregidos durante el desarrollo.")

    # ---------------------------------------------------------- 10
    h1(doc, "10. Mantenimiento y extensibilidad")
    h2(doc, "10.1 Guía rápida para extender el sistema")
    bullets(doc, [
        "Nueva vista: crear un método show_xxx con @_track_view, agregarlo al sidebar y "
        "usar _label/_button para respetar el tema.",
        "Nueva paleta: añadir una entrada en THEMES de src/theme.py con las 22 claves.",
        "Nueva regla del chatbot: agregar una tupla (palabras_clave, respuesta) en "
        "_get_bot_reply.",
        "Nuevo parámetro de visión: declararlo en CONFIG y consumirlo desde ai_engine.",
        "Nuevo reporte: agregar la función en persistence.py y una vista que la consuma.",
    ])
    h2(doc, "10.2 Riesgos y deuda técnica")
    table(doc, ["Riesgo", "Impacto", "Recomendación"], [
        ["Un solo equipo local sin réplica", "Pérdida de datos", "Respaldos periódicos de data/."],
        ["Modelo pesado en CPU", "Lentitud en equipos modestos", "skip_frames configurable; hardware adecuado."],
        ["Código legado del prototipo académico", "Confusión de mantenimiento", "Aislar o eliminar en una versión futura."],
        ["Sin autenticación de administrador", "Acceso físico a la configuración", "Agregar login local en versiones futuras."],
    ], widths=[5.0, 5.2, 5.5])
    caption(doc, "Tabla 25. Riesgos y deuda técnica.")
    h2(doc, "10.3 Trabajo futuro")
    bullets(doc, [
        "Reconocimiento con mascarilla o gafas mediante modelos complementarios.",
        "Reportes automáticos y alertas de jornadas incompletas.",
        "Soporte de múltiples cámaras y modo terminal de recepción.",
        "Respaldos automáticos cifrados del log de asistencia.",
        "Autenticación local de administrador.",
    ])

    # ---------------------------------------------------------- 11
    h1(doc, "11. Conclusiones")
    numbers(doc, [
        "El sistema cumple los requisitos funcionales de registro único, marcación "
        "automática de entrada/salida, reportes y seguridad de los datos.",
        "La corrección del pipeline de detección (align=False y validación del resultado) "
        "fue determinante para que el reconocimiento funcionara.",
        "La lógica de presencia y re-armado garantiza que la salida solo se registre "
        "cuando la persona se retira realmente.",
        "La combinación Fernet + HMAC-SHA256 + PBKDF2 protege confidencialidad e "
        "integridad con operación 100 % local.",
        "La arquitectura modular facilita el mantenimiento y la extensión del sistema.",
    ])

    # ---------------------------------------------------------- Anexos
    h1(doc, "Anexo A. Estructura del repositorio")
    code(doc, """
ReconocimientoFacial/
├── gui_app.py                  # Interfaz y orquestador
├── iniciar_delisabores.bat     # Lanzador Windows
├── recover_class.py            # Utilidad CLI heredada
├── requirements.txt
├── README.md
├── src/
│   ├── ai_engine.py            # Cámara + reconocimiento
│   ├── persistence.py          # Perfiles, historial, auditoría
│   ├── security_manager.py     # Cifrado y respaldos
│   └── theme.py                # Paletas y preferencias
├── data/                       # Datos locales (no versionado)
└── docs/                       # Documentación (Markdown, PDF, DOCX, Sphinx)
""")

    h1(doc, "Anexo B. Historial de commits relevante")
    table(doc, ["Commit", "Fecha", "Descripción"], [
        ["c8daea5", "20/11/2026", "Reconocimiento facial corregido."],
        ["cdbdaf6", "20/11/2026", "Datos e historial: personas dentro y consultas."],
        ["fc32b7c", "20/11/2026", "Interfaz: lista mensual, chatbot, temas."],
        ["02f0e03", "20/11/2026", "Documentación actualizada."],
        ["e95acbc", "20/11/2026", "Corrección align=False."],
        ["339e9ee", "20/11/2026", "Control ENTRADA/SALIDA con presencia."],
        ["c83368b", "21/11/2026", "Documentación completa en Markdown."],
    ], widths=[2.6, 3.0, 10.1])
    caption(doc, "Tabla 26. Commits principales del 20 y 21 de noviembre de 2026.")

    h1(doc, "Anexo C. Referencias")
    refs = [
        "Deng, J., Guo, J., Xue, N., Zafeiriou, S. (2019). ArcFace: Additive Angular "
        "Margin Loss for Deep Face Recognition. CVPR.",
        "Lugaresi, C. et al. (2019). MediaPipe: A Framework for Building Perception "
        "Pipelines. arXiv:1906.08172.",
        "Serengil, S., Ozpinar, A. (2020). DeepFace: Facial Attribute Analysis Using "
        "Convolutional Neural Networks. SSRN.",
        "RFC 2104 — HMAC: Keyed-Hashing for Message Authentication. IETF.",
        "RFC 8018 — PKCS #5: Password-Based Cryptography Specification (PBKDF2). IETF.",
        "cryptography.io — Fernet: especificación de cifrado simétrico autenticado.",
        "Python Software Foundation — Documentación de Python 3.10.",
        "OpenCV — Open Source Computer Vision Library.",
        "Google — TensorFlow 2.15 / Keras.",
        "CustomTkinter — Documentación de la biblioteca de interfaz.",
        f"Repositorio del proyecto: {REPO}.",
    ]
    for i, r in enumerate(refs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.add_run(f"[{i}] ").bold = True
        p.add_run(r)

    out = os.path.join(DOCS_DIR, "Documentación Técnica - DELISABORES.docx")
    doc.save(out)
    print("Documentación técnica generada:", out)


# ======================================================================
#  DOCUMENTO 2 · MANUAL DE USUARIO
# ======================================================================
def build_manual():
    doc = new_doc("Manual de Usuario")
    cover(doc, "MANUAL DE USUARIO",
          "Guía paso a paso para el control de asistencia")
    control_tabla(doc, "Emisión inicial del manual de usuario del sistema.")
    indice(doc)

    h1(doc, "1. Introducción")
    para(doc,
         "Bienvenido(a) a DELISABORES, el sistema de control de entrada y salida del "
         "personal mediante reconocimiento facial. Este manual explica, paso a paso, cómo "
         "registrar a los trabajadores, tomar la asistencia diaria, consultar los "
         "reportes y personalizar la aplicación.")
    para(doc, "La aplicación funciona sin internet: toda la información se guarda de "
              "forma segura en el computador de la empresa.")
    h2(doc, "1.1 ¿Qué puede hacer el sistema?")
    bullets(doc, [
        "Registrar el rostro de cada trabajador una sola vez.",
        "Marcar automáticamente la ENTRADA y la SALIDA con la cámara.",
        "Mostrar cuántas personas siguen dentro de las instalaciones.",
        "Consultar el historial y la lista mensual, y exportarlos a Excel.",
        "Personalizar los colores de la interfaz.",
        "Responder dudas mediante el asistente DeliBot.",
    ])

    h1(doc, "2. Antes de empezar")
    h2(doc, "2.1 Requisitos")
    bullets(doc, [
        "Computador con Windows 10 u 11 y una cámara web.",
        "Luz frontal suficiente sobre el rostro (evitar el contraluz).",
        "Ubicarse a una distancia en la que el rostro llene la elipse guía.",
    ])
    h2(doc, "2.2 Abrir la aplicación")
    numbers(doc, [
        "Abre la carpeta del proyecto.",
        "Haz doble clic en iniciar_delisabores.bat.",
        "Espera el aviso «Cargando modelo de reconocimiento facial» (la primera vez tarda más).",
        "Al abrir, verás la pantalla principal con el Dashboard.",
    ])
    note(doc, "Si la aplicación se cierra con un error, revisa el mensaje en la ventana "
              "negra y consulta la sección de solución de problemas (capítulo 11).")

    h1(doc, "3. La pantalla principal")
    para(doc, "El menú lateral izquierdo tiene las siguientes opciones:")
    table(doc, ["Opción", "Para qué sirve"], [
        ["Dashboard", "Resumen del día: trabajadores, entradas, salidas, personas dentro y último evento."],
        ["Registrar Trabajador", "Dar de alta el rostro de una persona nueva."],
        ["Control de Asistencia", "Tomar ENTRADA y SALIDA con la cámara."],
        ["Historial y Registros", "Consultar y exportar los registros."],
        ["Lista Mensual", "Reporte del mes con horas trabajadas."],
        ["Perfiles Biométricos", "Ver, editar o eliminar trabajadores registrados."],
        ["Chatbot de Ayuda", "Preguntar a DeliBot cómo funciona algo."],
        ["Tema y Colores", "Cambiar la apariencia de la aplicación."],
        ["Salir", "Cerrar la aplicación de forma segura."],
    ], widths=[4.6, 11.1])
    caption(doc, "Tabla 1. Opciones del menú lateral.")

    h1(doc, "4. Registrar un trabajador")
    note(doc, "Cada rostro puede registrarse una sola vez. Si intentas registrar a una "
              "persona que ya existe, el sistema lo rechazará.", label="Importante")
    numbers(doc, [
        "Entra a Registrar Trabajador.",
        "Escribe el nombre completo, el código o documento y el cargo (puedes elegirlo "
        "de la lista o escribir uno nuevo).",
        "Marca los días laborables (lunes a sábado).",
        "Lee y acepta el consentimiento informado.",
        "Pulsa ABRIR CÁMARA DE REGISTRO.",
        "Haz clic sobre la ventana de la cámara y presiona ESPACIO tres veces, siguiendo "
        "la guía: 1) mire al frente, 2) giro leve a la izquierda, 3) giro leve a la derecha.",
        "Espera la confirmación. El trabajador aparecerá en Perfiles Biométricos.",
    ])
    h2(doc, "4.1 Consejos para una buena captura")
    bullets(doc, [
        "Usa luz frontal y evita ventanas o lámparas detrás de la persona.",
        "Mantén el rostro dentro de la elipse guía.",
        "No uses gafas de sol ni accesorios que cubran el rostro.",
        "Si el sistema advierte «POCA LUZ» o «ENFOQUE POBRE», corrige la iluminación o limpia la cámara.",
    ])

    h1(doc, "5. Control de asistencia")
    h2(doc, "5.1 Tomar la entrada y la salida")
    numbers(doc, [
        "Entra a Control de Asistencia.",
        "Ajusta el Matching Level si es necesario (recomendado 75 %).",
        "Pulsa INICIAR CÁMARA y espera a que cargue el modelo.",
        "El trabajador se ubica de frente a la cámara: la primera marcación del día se "
        "registra como ENTRADA.",
        "La persona se retira del encuadre y permanece fuera más de 10 segundos; al "
        "volver, se registra la SALIDA.",
        "Al completar ambas marcaciones aparece «JORNADA COMPLETADA».",
        "Presiona ESC o cierra la ventana de la cámara para terminar.",
    ])
    note(doc, "Si la persona se queda frente a la cámara, el sistema NO marca la salida: "
              "muestra «Retírese y vuelva para la SALIDA». Es el comportamiento correcto.")
    h2(doc, "5.2 Matching Level")
    para(doc,
         "Es el porcentaje de parecido entre el rostro y los perfiles registrados. El "
         "valor recomendado es 75 %. Si el reconocimiento falla por mala luz, puedes "
         "bajarlo a 65–70 %; si necesitas mayor seguridad, súbelo.")
    h2(doc, "5.3 Personas dentro de instalaciones")
    para(doc,
         "La línea inferior de la vista muestra cuántas personas y quiénes están dentro "
         "(marcaron ENTRADA y aún no SALIDA). También aparece en el Dashboard y en la "
         "Lista Mensual. El conteo se reinicia cada día.")
    h2(doc, "5.4 Mensajes de la cámara")
    table(doc, ["Mensaje", "Significado"], [
        ["ESPERANDO ROSTRO…", "Aún no hay una cara válida en el cuadro."],
        ["ROSTRO NO DETECTADO · ACERQUESE O MEJORE LUZ", "No se pudo extraer un rostro válido."],
        ["ROSTRO NO REGISTRADO", "La cara no coincide con ningún perfil (o el nivel es bajo)."],
        ["ENTRADA: … · ML …%", "Entrada registrada correctamente."],
        ["SALIDA: … · ML …%", "Salida registrada correctamente."],
        ["Retírese y vuelva para la SALIDA", "La persona sigue frente a la cámara."],
        ["Espere Ns para otra marcación", "Deben pasar 15 segundos entre marcaciones."],
        ["JORNADA COMPLETADA", "Ya tiene entrada y salida del día."],
        ["DIA NO ASIGNADO", "Marcó un día que no está en sus días laborables."],
        ["ADVERTENCIA: POCA LUZ / ENFOQUE POBRE", "Mejora la iluminación o estabiliza la cámara."],
    ], widths=[7.2, 8.5])
    caption(doc, "Tabla 2. Mensajes de la barra de estado.")

    h1(doc, "6. Historial y Registros")
    numbers(doc, [
        "Entra a Historial y Registros.",
        "Filtra por fecha (AAAA-MM-DD), cargo o código. El campo de fecha trae el día actual.",
        "Pulsa Limpiar filtros para ver todos los registros.",
        "Revisa la tabla: fecha, día, código, nombre, cargo, entrada, salida, Matching "
        "Level, horas trabajadas e integridad.",
        "Pulsa Exportar para guardar los resultados en Excel.",
    ])

    h1(doc, "7. Lista Mensual")
    numbers(doc, [
        "Entra a Lista Mensual.",
        "Selecciona el mes y pulsa Ver mes.",
        "Consulta la tabla y el resumen (registros, trabajadores, entradas y salidas).",
        "Pulsa Exportar mes para guardar el reporte en Excel.",
        "En el bloque de seguridad puedes exportar o restaurar la llave maestra y exportar la auditoría.",
    ])
    note(doc, "El respaldo de la llave es fundamental: sin ella no se pueden leer los "
              "perfiles. Guárdalo junto con su contraseña en un lugar seguro.",
          label="Muy importante")

    h1(doc, "8. Perfiles Biométricos")
    numbers(doc, [
        "Entra a Perfiles Biométricos.",
        "La tabla muestra código, nombre, cargo, días y fecha de registro.",
        "Pulsa Editar para cambiar el cargo o los días laborables (no se recaptura el rostro).",
        "Pulsa Eliminar para borrar un perfil; confirma la acción. Queda registrada en la auditoría.",
    ])

    h1(doc, "9. Tema y Colores")
    numbers(doc, [
        "Entra a Tema y Colores.",
        "Elige una paleta: Oscuro, Claro/Blanco, Cálido o Frío, y pulsa Aplicar.",
        "Elige el color de las letras y pulsa Aplicar color de letra.",
        "La preferencia se guarda y se mantiene al volver a abrir la aplicación.",
    ])

    h1(doc, "10. Chatbot DeliBot")
    para(doc, "Escribe tu pregunta en lenguaje natural. Ejemplos:")
    table(doc, ["Pregunta", "Tema de la respuesta"], [
        ["¿Cómo registro un trabajador?", "Pasos del registro."],
        ["¿Qué es Matching Level?", "Significado y ajuste del umbral."],
        ["¿Cómo tomo la entrada y salida?", "Flujo de marcación."],
        ["¿Cuántas personas están dentro?", "Conteo de personas en instalaciones."],
        ["¿Cómo exporto a Excel?", "Exportaciones disponibles."],
        ["¿Dónde se guardan los datos?", "Seguridad y almacenamiento."],
        ["¿Cómo cambio los colores?", "Temas y preferencias."],
    ], widths=[7.4, 8.3])
    caption(doc, "Tabla 3. Ejemplos de preguntas para DeliBot.")

    h1(doc, "11. Preguntas frecuentes y solución de problemas")
    table(doc, ["Situación", "Solución"], [
        ["«ROSTRO NO REGISTRADO» con una persona registrada",
         "Verifica la luz y el enfoque; baja el Matching Level a 65–70 %. Si la apariencia cambió mucho, vuelve a registrar el rostro."],
        ["«ROSTRO NO DETECTADO»",
         "Acércate, mira de frente, mejora la iluminación y evita el contraluz."],
        ["No marca la SALIDA",
         "La persona debe salir del encuadre más de 10 segundos y volver a aparecer."],
        ["La cámara no abre",
         "Cierra otras aplicaciones que usen la webcam y verifica la cámara en Windows."],
        ["La aplicación tarda en iniciar",
         "Es normal la primera vez: TensorFlow carga el modelo (~40 s)."],
        ["El historial marca «alterado»",
         "Alguien editó el archivo de registros manualmente. Restaura una copia válida."],
        ["No recuerdo la contraseña del respaldo",
         "Sin la contraseña no se puede restaurar la llave; usa otra copia del respaldo."],
        ["Cambié de computador",
         "Copia la carpeta data/ completa o restaura la llave con el archivo .vault."],
    ], widths=[6.6, 9.1])
    caption(doc, "Tabla 4. Problemas frecuentes y soluciones.")

    h1(doc, "12. Buenas prácticas")
    bullets(doc, [
        "Registra a cada trabajador con buena luz y sin accesorios que cubran el rostro.",
        "No compartas el archivo secret.key ni la contraseña del respaldo.",
        "Exporta un respaldo de la llave después de registrar personal nuevo.",
        "Revisa el historial al final de cada jornada.",
        "Cierra la cámara con ESC antes de cerrar la aplicación.",
        "Mantén el equipo con la fecha y la hora correctas.",
    ])

    h1(doc, "13. Glosario")
    table(doc, ["Término", "Significado"], [
        ["ENTRADA", "Primera marcación del día."],
        ["SALIDA", "Segunda marcación del día, al retirarse y regresar."],
        ["Matching Level", "Porcentaje de parecido facial."],
        ["Personas dentro", "Quienes marcaron entrada y aún no salida."],
        ["Perfil biométrico", "Datos del trabajador y su vector facial cifrado."],
        ["Respaldo de llave", "Archivo .vault que permite recuperar el acceso a los datos."],
        ["DeliBot", "Asistente virtual de la aplicación."],
    ], widths=[4.4, 11.3])
    caption(doc, "Tabla 5. Glosario del usuario.")

    h1(doc, "14. Soporte")
    para(doc, "Si el problema no se resuelve con este manual:")
    numbers(doc, [
        "Consulta la Documentación Técnica del sistema.",
        "Pregunta a DeliBot dentro de la aplicación.",
        "Comunícate con el responsable técnico del proyecto e indica: mensaje de error, "
        "paso exacto y hora del incidente.",
    ])
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run(f"DELISABORES · Manual de Usuario · {FECHA}")
    r.italic = True; r.font.size = Pt(9); r.font.color.rgb = GRAY
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    out = os.path.join(DOCS_DIR, "Manual de Usuario - DELISABORES.docx")
    doc.save(out)
    print("Manual de usuario generado:", out)


if __name__ == "__main__":
    build_tecnica()
    build_manual()
