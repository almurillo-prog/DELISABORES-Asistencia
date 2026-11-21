#.\gui_app.py

"""
MÓDULO: Interfaz Gráfica y Orquestación - DELISABORES
DESCRIPCIÓN: Controlador principal basado en CustomTkinter. Gestiona el registro
biométrico del personal, el control de entradas/salidas en tiempo real y el
historial de asistencia de la empresa de perfumes DELISABORES.
"""

import os
# Silencia logs de TensorFlow
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import customtkinter as ctk
import datetime
import time
import queue
import pandas as pd
import multiprocessing

from src.security_manager import SecurityManager
from src.persistence import PersistenceManager, DIAS_MAP
from src.ai_engine import ai_camera_worker
from src import theme
from tkinter import messagebox, filedialog

# ==========================================================
# CONFIGURACIÓN DE MARCA Y CATÁLOGOS
# ==========================================================
BRAND_DARK = "#24182E"
BRAND_PURPLE = "#5B2C6F"
BRAND_GOLD = "#C9A227"
BRAND_GREEN = "#27ae60"
BRAND_RED = "#c0392b"

CARGOS = [
    "Gerente General",
    "Administrador",
    "Jefe de Ventas",
    "Perfumista",
    "Asesor de Ventas",
    "Cajero",
    "Almacenista",
    "Auxiliar de Aseo",
    "Seguridad",
    "Recursos Humanos",
    "Contador",
]

DIAS_LABORABLES = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado"]


def _track_view(method):
    """Recuerda cuál vista está abierta para poder re-renderizarla al cambiar el tema."""
    def wrapper(self, *args, **kwargs):
        self._current_view = method.__name__
        return method(self, *args, **kwargs)
    return wrapper


# ==========================================================
# GUI ADMINISTRATIVA - DELISABORES
# ==========================================================
class ReconApp(ctk.CTk):
    """Controlador principal de la aplicación DELISABORES."""

    def __init__(self):
        super().__init__()
        self.title("DELISABORES | Control de Asistencia del Personal")
        self.geometry("1200x760+0+0")
        self.update_idletasks()
        self.after(0, lambda: self.state('zoomed'))

        self.sidebar_buttons = []
        self.console_logs = []
        self.worker_process = None
        self.current_camera_mode = None

        self.result_queue = multiprocessing.Queue()
        self.stop_event = multiprocessing.Event()

        self.security = SecurityManager()
        self.persistence = PersistenceManager(self.security)

        # Tema y paleta de colores activos (se guardan entre sesiones).
        self.T = theme.build_theme()
        self._current_view = "show_dashboard"
        ctk.set_appearance_mode(self.T.get("mode", "dark"))

        self._setup_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    # ------------------------------------------------------------------
    # LAYOUT GENERAL
    # ------------------------------------------------------------------
    def _setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._create_sidebar()
        self.main_view = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_view.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.show_dashboard()

    def _create_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=230, corner_radius=0, fg_color=BRAND_DARK)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        self._label(
            self.sidebar, text="DELISABORES",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=BRAND_GOLD
        ).pack(pady=(30, 0))
        self._label(
            self.sidebar, text="Perfumería · Control de Personal",
            font=ctk.CTkFont(size=11), text_color="#bdc3c7"
        ).pack(pady=(0, 25))

        opciones = [
            ("Dashboard", self.show_dashboard),
            ("Registrar Trabajador", self.show_enrollment),
            ("Control de Asistencia", self.show_live_attendance),
            ("Historial y Registros", self.show_history),
            ("Lista Mensual", self.show_monthly_list),
            ("Perfiles Biométricos", self.show_profiles),
            ("Chatbot de Ayuda", self.show_chatbot),
            ("Tema y Colores", self.show_theme_settings),
        ]

        for texto, comando in opciones:
            btn = self._button(
                self.sidebar, text=texto, command=comando,
                fg_color=BRAND_PURPLE, hover_color="#7D3C98",
                anchor="w", height=36
            )
            btn.pack(pady=5, padx=20, fill="x")
            self.sidebar_buttons.append(btn)

        self._label(
            self.sidebar, text="Jornada: Lunes a Sábado",
            font=ctk.CTkFont(size=10), text_color="#95a5a6"
        ).pack(side="bottom", pady=5)

        self._button(
            self.sidebar, text="Salir", fg_color=BRAND_RED,
            hover_color="#962d22", command=self._on_closing
        ).pack(side="bottom", pady=15, padx=20, fill="x")

    def _clear_view(self):
        for w in self.main_view.winfo_children():
            w.destroy()

    # ------------------------------------------------------------------
    # TEMAS Y COLORES
    # ------------------------------------------------------------------
    # Equivalencia entre los colores fijos del prototipo y las claves de
    # la paleta activa, para que todos los widgets cambien con el tema.
    _LEGACY_COLORS = {
        "#24182e": "sidebar",
        "#5b2c6f": "primary",
        "#7d3c98": "primary_hover",
        "#c9a227": "gold",
        "#27ae60": "success",
        "#1e8449": "success_hover",
        "#c0392b": "danger",
        "#962d22": "danger_hover",
        "#e67e22": "warning",
        "#d35400": "warning_hover",
        "#3498db": "info",
        "#2980b9": "info_hover",
        "#34495e": "card",
        "#2c3e50": "header",
        "#95a5a6": "dim",
        "#7f8c8d": "neutral",
        "#5d6d7e": "neutral_hover",
        "#bdc3c7": "dim",
    }

    def _map_color(self, color):
        """Traduce un color fijo al equivalente de la paleta activa."""
        if not isinstance(color, str):
            return color
        key = self._LEGACY_COLORS.get(color.lower())
        if key:
            return self.T.get(key, color)
        return color

    def _text_override(self):
        """Color de letra elegido por el usuario (None = color por defecto)."""
        return theme.TEXT_COLORS.get(self.T.get("text_choice", "auto"))

    def _label(self, parent, *args, **kwargs):
        """CTkLabel con los colores del tema activos."""
        if "text_color" in kwargs:
            kwargs["text_color"] = self._map_color(kwargs["text_color"])
        override = self._text_override()
        if override:
            kwargs["text_color"] = override
        else:
            kwargs.setdefault("text_color", self.T["text"])
        return ctk.CTkLabel(parent, *args, **kwargs)

    def _button(self, parent, *args, **kwargs):
        """CTkButton con los colores del tema activos."""
        if "fg_color" in kwargs:
            kwargs["fg_color"] = self._map_color(kwargs["fg_color"])
        if "hover_color" in kwargs:
            kwargs["hover_color"] = self._map_color(kwargs["hover_color"])
        override = self._text_override()
        if override:
            kwargs["text_color"] = override
        return ctk.CTkButton(parent, *args, **kwargs)

    def _rebind_brands(self):
        """Actualiza las constantes de marca con la paleta activa."""
        global BRAND_DARK, BRAND_PURPLE, BRAND_GOLD, BRAND_GREEN, BRAND_RED
        BRAND_DARK = self.T["sidebar"]
        BRAND_PURPLE = self.T["primary"]
        BRAND_GOLD = self.T["gold"]
        BRAND_GREEN = self.T["success"]
        BRAND_RED = self.T["danger"]

    def apply_theme(self, palette=None, text_color=None):
        """Aplica una paleta y/o color de letra, los guarda y repinta la vista."""
        prefs = theme.load_prefs()
        if palette:
            prefs["palette"] = palette
        if text_color:
            prefs["text_color"] = text_color
        theme.save_prefs(prefs)

        self.T = theme.build_theme()
        self._rebind_brands()
        ctk.set_appearance_mode(self.T.get("mode", "dark"))

        try:
            self.sidebar.destroy()
        except Exception:
            pass
        self.sidebar_buttons.clear()
        self._create_sidebar()
        self._refresh_view()
        self._log_to_console(
            f"Tema aplicado: {self.T['palette_label']} · letra {self.T['text_choice']}"
        )

    def _refresh_view(self):
        fn = getattr(self, getattr(self, "_current_view", "show_dashboard"), None)
        if callable(fn):
            fn()

    def _set_sidebar_state(self, state="normal"):
        for btn in self.sidebar_buttons:
            btn.configure(state=state)

    def _log_to_console(self, message):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {message}"
        self.console_logs.append(formatted_msg)
        if len(self.console_logs) > 40:
            self.console_logs.pop(0)

    # ------------------------------------------------------------------
    # DASHBOARD
    # ------------------------------------------------------------------
    @_track_view
    def show_dashboard(self):
        self._clear_view()
        stats = self.persistence.get_dashboard_stats()
        now = datetime.datetime.now()
        dia_actual = DIAS_MAP[now.weekday()].capitalize()

        self._label(
            self.main_view, text="DELISABORES",
            font=ctk.CTkFont(size=30, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=(15, 0))
        self._label(
            self.main_view, text="Sistema de Control de Entradas y Salidas del Personal",
            font=ctk.CTkFont(size=15)
        ).pack(pady=(0, 5))
        self._label(
            self.main_view,
            text=f"{dia_actual}, {now.strftime('%d/%m/%Y')} · {now.strftime('%H:%M:%S')}",
            font=ctk.CTkFont(size=13), text_color="#95a5a6"
        ).pack(pady=(0, 15))

        cards_frame = ctk.CTkFrame(self.main_view, fg_color="transparent")
        cards_frame.pack(fill="x", padx=30, pady=10)
        cards_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._create_stat_card(cards_frame, 0, "TRABAJADORES", str(stats["empleados"]), BRAND_GOLD)
        self._create_stat_card(cards_frame, 1, "ENTRADAS HOY", str(stats["entradas"]), BRAND_GREEN)
        self._create_stat_card(cards_frame, 2, "SALIDAS HOY", str(stats["salidas"]), "#3498db")
        self._create_stat_card(cards_frame, 3, "EN INSTALACIONES", str(stats["en_instalaciones"]), "#e67e22")

        self._label(
            self.main_view, text=f"Último evento: {stats['ultimo_evento']}",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(pady=(10, 2))

        dentro = stats.get("dentro") or []
        if dentro:
            nombres = " · ".join(
                f"{p['nombre']} (desde {p['hora_entrada']})" for p in dentro
            )
            texto_dentro = f"PERSONAS DENTRO: {len(dentro)} · {nombres}"
            color_dentro = BRAND_GREEN
        else:
            texto_dentro = "PERSONAS DENTRO: 0 · Nadie en instalaciones"
            color_dentro = "#95a5a6"
        self._label(
            self.main_view, text=texto_dentro,
            font=ctk.CTkFont(size=13, weight="bold"), text_color=color_dentro
        ).pack(pady=(0, 10))

        actions = ctk.CTkFrame(self.main_view, fg_color="transparent")
        actions.pack(pady=5)
        self._button(
            actions, text="Registrar trabajador", fg_color=BRAND_PURPLE,
            hover_color="#7D3C98", command=self.show_enrollment
        ).pack(side="left", padx=8)
        self._button(
            actions, text="Iniciar control de asistencia", fg_color=BRAND_GREEN,
            hover_color="#1e8449", command=self.show_live_attendance
        ).pack(side="left", padx=8)
        self._button(
            actions, text="Ver historial", fg_color="#3498db",
            hover_color="#2980b9", command=self.show_history
        ).pack(side="left", padx=8)

        self._label(
            self.main_view, text="REGISTRO DE EVENTOS",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(pady=(20, 5))

        self.console_box = ctk.CTkTextbox(
            self.main_view, height=190, width=900, font=("Consolas", 12)
        )
        self.console_box.pack(pady=5, padx=40)
        for log in self.console_logs:
            self.console_box.insert("end", log + "\n")
        self.console_box.see("end")
        self.console_box.configure(state="disabled")

    def _create_stat_card(self, parent, col, title, value, color):
        card = ctk.CTkFrame(parent, border_width=2, border_color="#34495e")
        card.grid(row=0, column=col, padx=8, sticky="nsew")
        self._label(
            card, text=title, font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#95a5a6"
        ).pack(pady=(12, 0))
        self._label(
            card, text=value, font=ctk.CTkFont(size=34, weight="bold"),
            text_color=color
        ).pack(pady=(0, 12))

    # ------------------------------------------------------------------
    # REGISTRO DE TRABAJADOR
    # ------------------------------------------------------------------
    @_track_view
    def show_enrollment(self):
        self._clear_view()
        self._label(
            self.main_view, text="REGISTRO DE TRABAJADOR",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=(10, 5))
        self._label(
            self.main_view,
            text="Registre el rostro una sola vez. El sistema evitará duplicados por Matching Level.",
            font=ctk.CTkFont(size=12), text_color="#95a5a6"
        ).pack(pady=(0, 10))

        form = ctk.CTkFrame(self.main_view)
        form.pack(pady=5, padx=60, fill="x")

        self.ent_name = ctk.CTkEntry(form, placeholder_text="Nombre completo", width=420)
        self.ent_name.pack(pady=6)

        self.ent_code = ctk.CTkEntry(form, placeholder_text="Código / documento del trabajador", width=420)
        self.ent_code.pack(pady=6)

        cargo_row = ctk.CTkFrame(form, fg_color="transparent")
        cargo_row.pack(pady=6)
        self._label(cargo_row, text="Cargo:", width=60).pack(side="left", padx=5)
        self.ent_cargo = ctk.CTkComboBox(cargo_row, values=CARGOS, width=330)
        self.ent_cargo.set(CARGOS[0])
        self.ent_cargo.pack(side="left", padx=5)

        self._label(form, text="Días laborables:", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 2))
        days_frame = ctk.CTkFrame(form, fg_color="transparent")
        days_frame.pack(pady=(0, 10))

        self.day_vars = {}
        for dia in DIAS_LABORABLES:
            var = ctk.BooleanVar(value=True)
            self.day_vars[dia] = var
            ctk.CTkCheckBox(
                days_frame, text=dia.capitalize(), variable=var, width=95
            ).pack(side="left", padx=3)

        self._button(
            self.main_view, text="ABRIR CÁMARA DE REGISTRO",
            fg_color=BRAND_PURPLE, hover_color="#7D3C98",
            height=40, command=self._launch_enroll_worker
        ).pack(pady=15)

        self._label(
            self.main_view,
            text="En la ventana de la cámara: haga clic sobre ella y presione ESPACIO 3 veces "
                 "(frente, izquierda y derecha).",
            font=ctk.CTkFont(size=11), text_color="#f1c40f"
        ).pack(pady=(0, 5))

        self.enroll_status = self._label(self.main_view, text="")
        self.enroll_status.pack(pady=5)

        self._label(
            self.main_view, text="Aviso de Privacidad y Consentimiento Informado",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(pady=(10, 5))

        consent_text = (
            "DELISABORES informa que este sistema tiene como finalidad exclusiva el control "
            "de entrada y salida del personal. Para tal fin se requiere el tratamiento de datos "
            "biométricos sensibles (características faciales), los cuales se transforman de forma "
            "inmediata en un vector numérico cifrado; la fotografía original no se almacena en disco. "
            "Como titular de la información usted puede conocer, actualizar o solicitar la supresión "
            "de sus datos en cualquier momento. Al continuar y abrir la cámara, usted manifiesta su "
            "consentimiento previo, expreso e informado para el tratamiento de sus datos biométricos "
            "con fines laborales de control de asistencia."
        )
        privacy_box = ctk.CTkTextbox(
            self.main_view, width=650, height=150, corner_radius=10,
            border_width=1, wrap="word", font=ctk.CTkFont(size=11)
        )
        privacy_box.insert("0.0", consent_text)
        privacy_box.configure(state="disabled", padx=12, pady=10)
        privacy_box.pack(pady=(0, 15), padx=40)

    def _launch_enroll_worker(self):
        n = self.ent_name.get().strip()
        c = self.ent_code.get().strip()
        cargo = self.ent_cargo.get().strip()
        dias = [d for d, v in self.day_vars.items() if v.get()]

        if not n or not c:
            messagebox.showwarning("Datos incompletos", "Debe ingresar nombre y código del trabajador.")
            return
        if not cargo:
            messagebox.showwarning("Datos incompletos", "Debe seleccionar o escribir un cargo.")
            return
        if not dias:
            messagebox.showwarning("Datos incompletos", "Seleccione al menos un día laborable.")
            return

        all_profiles = self.persistence.load_profiles()
        if str(c) in all_profiles:
            messagebox.showerror(
                "Código duplicado",
                f"El código {c} ya está registrado a nombre de: {all_profiles[str(c)].get('nombre', 'N/A')}"
            )
            return

        confirm = messagebox.askyesno(
            "Confirmación de seguridad",
            "¿Ha leído el aviso de privacidad y autoriza el tratamiento de su dato biométrico?"
        )
        if not confirm:
            messagebox.showinfo("Proceso cancelado", "No se realizó el registro sin autorización.")
            return

        self.enroll_status.configure(text="Iniciando cámara...", text_color="#3498db")
        self._start_camera_worker("enroll", (n, c, cargo, dias))

    # ------------------------------------------------------------------
    # CONTROL DE ASISTENCIA
    # ------------------------------------------------------------------
    @_track_view
    def show_live_attendance(self):
        self._clear_view()
        self._label(
            self.main_view, text="CONTROL DE ASISTENCIA",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=(10, 5))
        self._label(
            self.main_view,
            text="La cámara reconocerá al trabajador y registrará automáticamente ENTRADA o SALIDA.",
            font=ctk.CTkFont(size=13)
        ).pack(pady=5)
        self._label(
            self.main_view,
            text="Primera marcación del día = ENTRADA · Segunda marcación = SALIDA",
            font=ctk.CTkFont(size=12), text_color="#95a5a6"
        ).pack(pady=(0, 2))
        self._label(
            self.main_view,
            text="Después de marcar la entrada, la persona debe retirarse de la cámara; "
                 "al volver a aparecer se registra la salida.",
            font=ctk.CTkFont(size=11), text_color="#f1c40f"
        ).pack(pady=(0, 15))

        ml_frame = ctk.CTkFrame(self.main_view)
        ml_frame.pack(pady=10, padx=80, fill="x")
        self._label(
            ml_frame, text="Matching Level mínimo:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(side="left", padx=15, pady=12)

        self.ml_value_label = self._label(
            ml_frame, text="75%", font=ctk.CTkFont(size=13, weight="bold"),
            text_color=BRAND_GREEN, width=60
        )
        self.ml_slider = ctk.CTkSlider(
            ml_frame, from_=50, to=99, number_of_steps=49,
            command=self._update_ml_label
        )
        self.ml_slider.set(75)
        self.ml_slider.pack(side="left", padx=10, expand=True, fill="x")
        self.ml_value_label.pack(side="left", padx=10)

        self._button(
            self.main_view, text="INICIAR CÁMARA",
            fg_color=BRAND_GREEN, hover_color="#1e8449",
            height=45, width=260, command=self._start_attendance_worker
        ).pack(pady=20)

        self.lbl_last_reg = self._label(
            self.main_view, text="Esperando marcaciones...",
            font=ctk.CTkFont(size=15, weight="bold")
        )
        self.lbl_last_reg.pack(pady=15)

        stats = self.persistence.get_dashboard_stats()
        self.lbl_inside = self._label(
            self.main_view,
            text=self._inside_text(stats),
            font=ctk.CTkFont(size=12), text_color="#95a5a6"
        )
        self.lbl_inside.pack(pady=5)

    @staticmethod
    def _inside_text(stats):
        dentro = stats.get("dentro") or []
        base = (f"Hoy: {stats['entradas']} entradas · {stats['salidas']} salidas · "
                f"{stats['en_instalaciones']} personas en instalaciones")
        if dentro:
            base += " · Dentro: " + ", ".join(p["nombre"] for p in dentro)
        return base

    def _update_ml_label(self, value):
        self.ml_value_label.configure(text=f"{int(round(value))}%")

    def _start_attendance_worker(self):
        if not self.persistence.load_profiles():
            messagebox.showwarning(
                "Sin trabajadores",
                "No hay trabajadores registrados.\nRegistre al menos una persona antes de tomar asistencia."
            )
            return

        threshold = self.ml_slider.get() / 100.0
        self._log_to_console("Control de asistencia iniciado.")
        self._start_camera_worker("attendance", (None, None, None, None), threshold)

    # ------------------------------------------------------------------
    # ORQUESTACIÓN DEL WORKER DE CÁMARA
    # ------------------------------------------------------------------
    def _start_camera_worker(self, mode, data, threshold=None):
        name, code, cargo, dias = data
        self.current_camera_mode = mode
        self.stop_event.clear()
        self._set_sidebar_state("disabled")

        proc = multiprocessing.Process(
            target=ai_camera_worker,
            args=(mode, name, code, cargo, dias, self.result_queue, self.stop_event, threshold)
        )
        proc.daemon = True
        self.worker_process = proc
        proc.start()
        self.after(100, lambda: self._listen_for_result(proc))

    def _listen_for_result(self, proc):
        if proc is not self.worker_process:
            return
        try:
            while True:
                res = self.result_queue.get_nowait()
                self._handle_worker_result(res)
        except queue.Empty:
            pass

        if proc.is_alive():
            self.after(100, lambda: self._listen_for_result(proc))
        else:
            self.after(250, lambda: self._finalize_worker(proc))

    def _finalize_worker(self, proc):
        if proc is not self.worker_process:
            return
        try:
            while True:
                res = self.result_queue.get_nowait()
                self._handle_worker_result(res)
        except queue.Empty:
            pass

        self._set_sidebar_state("normal")
        self.worker_process = None
        self.current_camera_mode = None

    def _widget(self, name):
        """Devuelve la etiqueta solo si todavía existe en pantalla."""
        w = getattr(self, name, None)
        try:
            if w is not None and w.winfo_exists():
                return w
        except Exception:
            pass
        return None

    def _handle_worker_result(self, res):
        if not isinstance(res, dict):
            # Compatibilidad con mensajes de texto del prototipo anterior.
            lbl = self._widget('enroll_status')
            if res == "SUCCESS" and lbl:
                lbl.configure(text="✅ PROCESO COMPLETADO", text_color=BRAND_GREEN)
            return

        status = res.get("status")

        if status == "info":
            message = res.get("message", "")
            self._log_to_console(message)
            lbl = self._widget('lbl_last_reg')
            if lbl:
                lbl.configure(text=message, text_color=self._map_color("#3498db"))
            if self.current_camera_mode == "enroll":
                lbl = self._widget('enroll_status')
                if lbl:
                    lbl.configure(text=message, text_color=self._map_color("#3498db"))

        elif status == "success":
            tipo = res.get("tipo", "")
            nombre = res.get("nombre", "")
            cargo = res.get("cargo", "")
            ml = res.get("matching_level", 0)
            hora = res.get("hora", "")
            msg = f"{tipo} · {nombre} · {cargo} · {hora} · ML {ml:.1f}%"
            lbl = self._widget('lbl_last_reg')
            if lbl:
                color = self._map_color(BRAND_GREEN if tipo == "ENTRADA" else "#3498db")
                lbl.configure(text=f"✅ {msg}", text_color=color)
            self._log_to_console(msg)
            lbl = self._widget('lbl_inside')
            if lbl:
                lbl.configure(
                    text=self._inside_text(self.persistence.get_dashboard_stats())
                )

        elif status == "enrolled":
            nombre = res.get("nombre", "")
            lbl = self._widget('enroll_status')
            if lbl:
                lbl.configure(
                    text=f"✅ TRABAJADOR REGISTRADO: {nombre}", text_color=BRAND_GREEN
                )
            for field in ('ent_code', 'ent_name'):
                w = self._widget(field)
                if w:
                    w.delete(0, 'end')
            self._log_to_console(f"Trabajador registrado: {nombre}")
            self.persistence.log_admin_action(
                "CREATE_EMPLOYEE", res.get("codigo", ""),
                f"Registro biométrico de {nombre} ({res.get('cargo', '')})"
            )

        elif status == "duplicate":
            lbl = self._widget('enroll_status')
            if lbl:
                lbl.configure(
                    text="⚠️ REGISTRO DUPLICADO: el rostro ya existe",
                    text_color=self._map_color("#f1c40f")
                )
            self._log_to_console("Registro rechazado: rostro duplicado.")

        elif status == "cancelled":
            lbl = self._widget('enroll_status') if self.current_camera_mode == "enroll" else None
            if lbl:
                lbl.configure(text="⚠️ CÁMARA CERRADA",
                              text_color=self._map_color("#f1c40f"))
            self._log_to_console("Cámara cerrada por el usuario.")

        elif status == "error":
            message = res.get("message", "Error desconocido")
            self._log_to_console(f"ERROR: {message}")
            messagebox.showerror("Error", message)

    # ------------------------------------------------------------------
    # HISTORIAL Y REGISTROS
    # ------------------------------------------------------------------
    @_track_view
    def show_history(self):
        self._clear_view()
        self._label(
            self.main_view, text="HISTORIAL Y REGISTROS",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=(10, 5))

        filter_frame = ctk.CTkFrame(self.main_view)
        filter_frame.pack(fill="x", padx=20, pady=10)

        self._label(filter_frame, text="Fecha:").grid(row=0, column=0, padx=8, pady=10)
        self.date_filter_entry = ctk.CTkEntry(filter_frame, placeholder_text="AAAA-MM-DD", width=120)
        self.date_filter_entry.grid(row=0, column=1, padx=8)
        self.date_filter_entry.insert(0, datetime.datetime.now().strftime('%Y-%m-%d'))

        self._label(filter_frame, text="Cargo:").grid(row=0, column=2, padx=8)
        cargos = ["Todos"] + self.persistence.get_cargos()
        self.cargo_filter_var = ctk.StringVar(value="Todos")
        self.cargo_filter = ctk.CTkComboBox(
            filter_frame, values=cargos, variable=self.cargo_filter_var, width=180
        )
        self.cargo_filter.grid(row=0, column=3, padx=8)

        self._label(filter_frame, text="Código:").grid(row=0, column=4, padx=8)
        self.code_filter_entry = ctk.CTkEntry(filter_frame, placeholder_text="Buscar código", width=120)
        self.code_filter_entry.grid(row=0, column=5, padx=8)

        self._button(
            filter_frame, text="Filtrar", width=90, fg_color=BRAND_PURPLE,
            hover_color="#7D3C98", command=self._generate_history_logic
        ).grid(row=0, column=6, padx=8)

        self._button(
            filter_frame, text="Exportar", width=90, fg_color=BRAND_GREEN,
            hover_color="#1e8449", command=self._export_history_to_excel
        ).grid(row=0, column=7, padx=8)

        self._button(
            filter_frame, text="Limpiar", width=80, fg_color="#7f8c8d",
            hover_color="#5d6d7e", command=self._clear_history_filters
        ).grid(row=0, column=8, padx=8)

        header_frame = ctk.CTkFrame(self.main_view, fg_color="#2c3e50", height=30)
        header_frame.pack(fill="x", padx=20, pady=(5, 0))

        self.history_headers = ["Fecha", "Día", "Código", "Nombre", "Cargo",
                                "Entrada", "Salida", "Matching Level"]
        self.history_widths = [95, 85, 100, 180, 140, 80, 80, 120]
        for i, text in enumerate(self.history_headers):
            self._label(
                header_frame, text=text, text_color="white", width=self.history_widths[i],
                font=ctk.CTkFont(weight="bold", size=11)
            ).pack(side="left", padx=4)

        self.history_scroll = ctk.CTkScrollableFrame(self.main_view, fg_color="transparent")
        self.history_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        self.history_summary = self._label(self.main_view, text="", font=ctk.CTkFont(size=11))
        self.history_summary.pack(pady=(0, 8))

        self._generate_history_logic()

    def _clear_history_filters(self):
        self.date_filter_entry.delete(0, 'end')
        self.code_filter_entry.delete(0, 'end')
        self.cargo_filter_var.set("Todos")
        self._generate_history_logic()

    def _get_filtered_history(self):
        date_query = self.date_filter_entry.get().strip()
        code_query = self.code_filter_entry.get().strip()
        cargo_query = self.cargo_filter_var.get()
        return self.persistence.get_daily_history(date_query, code_query, cargo_query)

    def _generate_history_logic(self):
        for widget in self.history_scroll.winfo_children():
            widget.destroy()

        df = self._get_filtered_history()
        if df.empty:
            self._label(
                self.history_scroll, text="No hay registros para los filtros seleccionados."
            ).pack(pady=20)
            self.history_summary.configure(text="")
            return

        for _, row in df.iterrows():
            is_valid = bool(row.get('integrity_ok', True))
            row_bg = "transparent" if is_valid else "#532222"
            text_color = "white" if is_valid else "#e74c3c"
            prefix = "" if is_valid else "⚠️ "

            f_row = ctk.CTkFrame(self.history_scroll, fg_color=row_bg)
            f_row.pack(fill="x", pady=1)

            try:
                ml_text = f"{float(row['matching_level']):.1f}%"
            except Exception:
                ml_text = "N/A"

            values = [
                row['fecha'],
                str(row['dia']).capitalize(),
                row['codigo_empleado'],
                prefix + str(row['nombre']),
                row['cargo'],
                row['hora_entrada'] or "—",
                row['hora_salida'] or "—",
                ml_text,
            ]

            for i, val in enumerate(values):
                self._label(
                    f_row, text=val, width=self.history_widths[i], anchor="w",
                    text_color=text_color, font=ctk.CTkFont(size=11)
                ).pack(side="left", padx=4)

            if not is_valid:
                self.persistence.log_admin_action(
                    "INTEGRITY_VIOLATION", row['codigo_empleado'],
                    f"Registro alterado detectado el {row['fecha']}"
                )

            ctk.CTkFrame(self.history_scroll, height=1, fg_color="#34495e").pack(fill="x", padx=5)

        self.history_summary.configure(
            text=f"{len(df)} registro(s) encontrados · El Matching Level indica el porcentaje de coincidencia facial."
        )

    def _export_history_to_excel(self):
        df = self._get_filtered_history()
        if df.empty:
            messagebox.showwarning("Exportar", "No hay datos para exportar.")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"Historial_Delisabores_{datetime.datetime.now().strftime('%Y%m%d')}"
        )
        if not filename:
            return

        export_df = df.copy()
        export_df = export_df.rename(columns={
            "fecha": "Fecha",
            "dia": "Día",
            "codigo_empleado": "Código",
            "nombre": "Nombre",
            "cargo": "Cargo",
            "hora_entrada": "Hora Entrada",
            "hora_salida": "Hora Salida",
            "matching_level": "Matching Level (%)",
            "matching_entrada": "ML Entrada (%)",
            "matching_salida": "ML Salida (%)",
            "horas_trabajadas": "Horas Trabajadas",
            "integrity_ok": "Integridad OK",
        })
        try:
            export_df.to_excel(filename, index=False, engine='openpyxl')
            messagebox.showinfo("Éxito", f"Historial exportado en:\n{filename}")
            self.persistence.log_admin_action(
                "EXPORT_REPORT", "SYSTEM",
                f"Exportación de historial: {os.path.basename(filename)}"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el archivo: {e}")

    # ------------------------------------------------------------------
    # LISTA MENSUAL
    # ------------------------------------------------------------------
    def _month_options(self, count=24):
        now = datetime.date.today().replace(day=1)
        months = []
        for _ in range(count):
            months.append(now.strftime("%Y-%m"))
            if now.month == 1:
                now = now.replace(year=now.year - 1, month=12)
            else:
                now = now.replace(month=now.month - 1)
        return ["Todos"] + months

    @_track_view
    def show_monthly_list(self):
        self._clear_view()
        self._label(
            self.main_view, text="LISTA MENSUAL DE ASISTENCIA",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=(10, 5))
        self._label(
            self.main_view,
            text="Consulte las entradas y salidas de todos los trabajadores durante el mes.",
            font=ctk.CTkFont(size=12), text_color="#95a5a6"
        ).pack(pady=(0, 10))

        filter_frame = ctk.CTkFrame(self.main_view)
        filter_frame.pack(fill="x", padx=20, pady=5)

        self._label(filter_frame, text="Mes:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(15, 5), pady=12)
        self.month_filter_var = ctk.StringVar(value=datetime.date.today().strftime("%Y-%m"))
        self.month_filter = ctk.CTkComboBox(
            filter_frame, values=self._month_options(), variable=self.month_filter_var,
            width=140
        )
        self.month_filter.pack(side="left", padx=5)

        self._button(
            filter_frame, text="Ver mes", width=90, fg_color=BRAND_PURPLE,
            hover_color="#7D3C98", command=self._generate_monthly_list
        ).pack(side="left", padx=8)

        self._button(
            filter_frame, text="Exportar mes", width=120, fg_color=BRAND_GREEN,
            hover_color="#1e8449", command=self._export_monthly_to_excel
        ).pack(side="left", padx=8)

        self.month_summary = self._label(
            self.main_view, text="", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.month_summary.pack(pady=(8, 2))

        self.month_inside = self._label(
            self.main_view, text="", font=ctk.CTkFont(size=12)
        )
        self.month_inside.pack(pady=(0, 4))

        header_frame = ctk.CTkFrame(self.main_view, fg_color="#2c3e50", height=30)
        header_frame.pack(fill="x", padx=20, pady=(5, 0))

        self.month_headers = ["Fecha", "Día", "Código", "Nombre", "Cargo",
                              "Entrada", "Salida", "Matching Level", "Horas"]
        self.month_widths = [90, 80, 90, 170, 130, 75, 75, 115, 80]
        for i, text in enumerate(self.month_headers):
            self._label(
                header_frame, text=text, text_color="white", width=self.month_widths[i],
                font=ctk.CTkFont(weight="bold", size=11)
            ).pack(side="left", padx=4)

        self.month_scroll = ctk.CTkScrollableFrame(self.main_view, fg_color="transparent")
        self.month_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 5))

        self._generate_monthly_list()

        security = ctk.CTkFrame(self.main_view, fg_color="transparent")
        security.pack(pady=(0, 8))
        self._label(security, text="Seguridad y auditoría:", font=ctk.CTkFont(size=10),
                     text_color="#7f8c8d").pack(side="left", padx=5)
        self._button(security, text="Exportar Llave", width=110, height=24,
                      fg_color="#e67e22", hover_color="#d35400",
                      command=self._handle_key_backup).pack(side="left", padx=2)
        self._button(security, text="Restaurar Llave", width=110, height=24,
                      fg_color=BRAND_GREEN, hover_color="#1e8449",
                      command=self._handle_key_restore).pack(side="left", padx=2)
        self._button(security, text="Exportar Auditoría", width=130, height=24,
                      fg_color="#3498db", hover_color="#2980b9",
                      command=self._export_audit_to_excel).pack(side="left", padx=2)

    def _month_data(self):
        if hasattr(self, "month_filter") and self.month_filter.winfo_exists():
            month = self.month_filter.get()
        else:
            month = datetime.date.today().strftime("%Y-%m")
        if not month or month == "Todos":
            return self.persistence.get_daily_history("")
        return self.persistence.get_daily_history(month)

    def _generate_monthly_list(self):
        for widget in self.month_scroll.winfo_children():
            widget.destroy()

        df = self._month_data()
        month = self.month_filter.get()
        profiles = self.persistence.load_profiles()

        if hasattr(self, "month_inside") and self.month_inside.winfo_exists():
            inside = self.persistence.get_people_inside()
            if inside:
                self.month_inside.configure(
                    text=f"Personas dentro de instalaciones: {len(inside)} · "
                         + ", ".join(p["nombre"] for p in inside),
                    text_color="#2ecc71"
                )
            else:
                self.month_inside.configure(
                    text="Personas dentro de instalaciones: 0",
                    text_color="#95a5a6"
                )

        if df.empty:
            self.month_summary.configure(
                text=f"Sin marcaciones registradas en {month}. Trabajadores registrados: {len(profiles)}",
                text_color="#f1c40f"
            )
            self._label(
                self.month_scroll,
                text="No hay entradas ni salidas en el mes seleccionado.",
                font=ctk.CTkFont(size=13, weight="bold")
            ).pack(pady=(15, 5))
            if profiles:
                self._label(
                    self.month_scroll, text="Trabajadores registrados:",
                    font=ctk.CTkFont(size=12, weight="bold"), text_color="#95a5a6"
                ).pack(pady=(10, 2))
                for code, info in profiles.items():
                    dias = info.get('dias', [])
                    dias_txt = ", ".join(d.capitalize() for d in dias) if dias else "No asignados"
                    self._label(
                        self.month_scroll,
                        text=f"{code} · {info.get('nombre', 'N/A')} · "
                             f"{info.get('cargo', 'Sin cargo')} · {dias_txt}",
                        font=ctk.CTkFont(size=11)
                    ).pack(pady=1)
            return

        unique_workers = df['codigo_empleado'].nunique()
        entradas = int((df['hora_entrada'].astype(str).str.len() > 0).sum())
        salidas = int((df['hora_salida'].astype(str).str.len() > 0).sum())
        self.month_summary.configure(
            text=f"Mes {month} · Registros: {len(df)} · Trabajadores: {unique_workers} · "
                 f"Entradas: {entradas} · Salidas: {salidas}",
            text_color="#2ecc71"
        )

        for _, row in df.iterrows():
            is_valid = bool(row.get('integrity_ok', True))
            row_bg = "transparent" if is_valid else "#532222"
            text_color = "white" if is_valid else "#e74c3c"
            prefix = "" if is_valid else "⚠️ "

            f_row = ctk.CTkFrame(self.month_scroll, fg_color=row_bg)
            f_row.pack(fill="x", pady=1)

            try:
                ml_text = f"{float(row['matching_level']):.1f}%"
            except Exception:
                ml_text = "N/A"

            values = [
                row['fecha'],
                str(row['dia']).capitalize(),
                row['codigo_empleado'],
                prefix + str(row['nombre']),
                row['cargo'],
                row['hora_entrada'] or "—",
                row['hora_salida'] or "—",
                ml_text,
                row['horas_trabajadas'] or "—",
            ]

            for i, val in enumerate(values):
                self._label(
                    f_row, text=val, width=self.month_widths[i], anchor="w",
                    text_color=text_color, font=ctk.CTkFont(size=11)
                ).pack(side="left", padx=4)

            ctk.CTkFrame(self.month_scroll, height=1, fg_color="#34495e").pack(fill="x", padx=5)

    def _export_monthly_to_excel(self):
        df = self._month_data()
        if df.empty:
            messagebox.showwarning("Exportar", "No hay registros en el mes seleccionado.")
            return

        month = self.month_filter.get().replace("Todos", "Todos_los_meses")
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"Lista_Mensual_Delisabores_{month}"
        )
        if not filename:
            return

        export_df = df.rename(columns={
            "fecha": "Fecha",
            "dia": "Día",
            "codigo_empleado": "Código",
            "nombre": "Nombre",
            "cargo": "Cargo",
            "hora_entrada": "Hora Entrada",
            "hora_salida": "Hora Salida",
            "matching_level": "Matching Level (%)",
            "matching_entrada": "ML Entrada (%)",
            "matching_salida": "ML Salida (%)",
            "horas_trabajadas": "Horas Trabajadas",
            "integrity_ok": "Integridad OK",
        })
        try:
            export_df.to_excel(filename, index=False, engine='openpyxl')
            messagebox.showinfo("Éxito", f"Lista mensual exportada en:\n{filename}")
            self.persistence.log_admin_action(
                "EXPORT_REPORT", "SYSTEM",
                f"Exportación de lista mensual: {os.path.basename(filename)}"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el archivo: {e}")

    # ------------------------------------------------------------------
    # CHATBOT DE AYUDA
    # ------------------------------------------------------------------
    @_track_view
    def show_chatbot(self):
        self._clear_view()
        if not hasattr(self, "chat_messages"):
            self.chat_messages = []

        self._label(
            self.main_view, text="DELIBOT · ASISTENTE VIRTUAL",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=(10, 5))
        self._label(
            self.main_view,
            text="Pregúntame cómo usar la interfaz, los botones y qué significa cada dato.",
            font=ctk.CTkFont(size=12), text_color="#95a5a6"
        ).pack(pady=(0, 10))

        self.chat_display = ctk.CTkTextbox(
            self.main_view, height=360, wrap="word", font=ctk.CTkFont(size=12)
        )
        self.chat_display.pack(fill="both", expand=True, padx=40, pady=5)
        self.chat_display.configure(state="disabled")
        self._render_chat()

        quick_frame = ctk.CTkFrame(self.main_view, fg_color="transparent")
        quick_frame.pack(pady=5)
        quick_questions = [
            "¿Cómo registro un trabajador?",
            "¿Cómo tomo entrada y salida?",
            "¿Qué es Matching Level?",
            "¿Qué significa cada dato?",
            "¿Cómo funciona la lista mensual?",
        ]
        for q in quick_questions:
            self._button(
                quick_frame, text=q, height=26, fg_color="#34495e",
                hover_color="#5d6d7e", command=lambda t=q: self._ask_bot(t)
            ).pack(side="left", padx=3)

        input_frame = ctk.CTkFrame(self.main_view, fg_color="transparent")
        input_frame.pack(fill="x", padx=40, pady=(5, 15))
        self.chat_entry = ctk.CTkEntry(
            input_frame, placeholder_text="Escribe tu pregunta y presiona Enviar..."
        )
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.chat_entry.bind("<Return>", lambda event: self._send_chat_message())
        self._button(
            input_frame, text="Enviar", width=100, fg_color=BRAND_PURPLE,
            hover_color="#7D3C98", command=self._send_chat_message
        ).pack(side="right")

    def _render_chat(self):
        if not hasattr(self, "chat_display") or not self.chat_display.winfo_exists():
            return
        self.chat_display.configure(state="normal")
        self.chat_display.delete("0.0", "end")
        if not self.chat_messages:
            self.chat_messages.append((
                "DeliBot",
                "¡Hola! Soy DeliBot, tu asistente de DELISABORES. Puedo explicarte el registro "
                "de trabajadores, el control de entrada/salida, el Matching Level, el historial, "
                "la lista mensual, los perfiles biométricos y la seguridad de los datos. "
                "¿Qué deseas saber?"
            ))
        for sender, text in self.chat_messages:
            self.chat_display.insert("end", f"{sender}:\n{text}\n\n")
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def _ask_bot(self, question):
        if hasattr(self, "chat_entry") and self.chat_entry.winfo_exists():
            self.chat_entry.delete(0, "end")
            self.chat_entry.insert(0, question)
        self._send_chat_message()

    def _send_chat_message(self):
        if not hasattr(self, "chat_entry") or not self.chat_entry.winfo_exists():
            return
        text = self.chat_entry.get().strip()
        if not text:
            return
        self.chat_entry.delete(0, "end")
        self.chat_messages.append(("Tú", text))
        reply = self._get_bot_reply(text)
        self.chat_messages.append(("DeliBot", reply))
        self._render_chat()

    @staticmethod
    def _normalize_question(text):
        import unicodedata
        text = unicodedata.normalize('NFD', text.lower())
        return ''.join(c for c in text if unicodedata.category(c) != 'Mn')

    def _get_bot_reply(self, text):
        q = self._normalize_question(text)

        rules = [
            (["hola", "buenas", "buenos dias", "buenas tardes"],
             "¡Hola! Bienvenido a DELISABORES. Puedo ayudarte con el registro de trabajadores, "
             "el control de asistencia, el historial, la lista mensual y la seguridad. ¿Qué necesitas?"),

            (["registrar", "registro", "capturar rostro", "nuevo trabajador", "agregar trabajador"],
             "Para registrar un trabajador:\n"
             "1. Entra a 'Registrar Trabajador'.\n"
             "2. Escribe nombre completo, código/documento y cargo.\n"
             "3. Marca los días laborables (lunes a sábado).\n"
             "4. Acepta el consentimiento y pulsa 'ABRIR CÁMARA DE REGISTRO'.\n"
             "5. En la ventana de la cámara haz clic sobre ella y presiona ESPACIO 3 veces: "
             "frente, izquierda y derecha.\n"
             "Al terminar, el perfil queda guardado y aparece en 'Perfiles Biométricos'."),

            (["matching", "nivel de coincidencia", "umbral", "porcentaje", "similitud"],
             "El Matching Level es el porcentaje de parecido entre el rostro que ve la cámara y los "
             "rostros registrados. En 'Control de Asistencia' puedes ajustar el mínimo con el control "
             "deslizante (50% a 99%). Un valor más alto exige mayor parecido; el valor recomendado es 75%. "
             "El porcentaje obtenido se guarda en el historial."),

            (["entrada", "salida", "asistencia", "marcar", "marcacion", "tomo"],
             "Para tomar asistencia:\n"
             "1. Entra a 'Control de Asistencia'.\n"
             "2. Ajusta el Matching Level si lo necesitas.\n"
             "3. Pulsa 'INICIAR CÁMARA' y espera a que cargue el modelo.\n"
             "4. El trabajador debe mirar de frente a la cámara.\n"
             "La primera marcación del día se guarda como ENTRADA y la segunda como SALIDA. "
             "El sistema no permite duplicar la misma marcación el mismo día."),

            (["historial", "registros", "consultar asistencia", "reporte"],
             "En 'Historial y Registros' puedes filtrar por fecha, cargo y código. La tabla muestra "
             "fecha, día, código, nombre, cargo, hora de entrada, hora de salida y Matching Level. "
             "También puedes exportar los resultados a Excel con el botón 'Exportar'."),

            (["mensual", "lista mensual", "mes"],
             "La 'Lista Mensual' agrupa las entradas y salidas por mes. Selecciona el mes y pulsa "
             "'Ver mes'. Muestra fecha, día, código, nombre, cargo, hora de entrada, hora de salida, "
             "Matching Level y horas trabajadas. Puedes exportar el mes completo a Excel."),

            (["perfil", "perfiles", "editar", "eliminar", "borrar trabajador"],
             "En 'Perfiles Biométricos' ves todos los trabajadores registrados con su código, nombre, "
             "cargo, días laborables y fecha de registro. 'Editar' permite cambiar cargo y días. "
             "'Eliminar' borra el perfil biométrico de forma permanente y queda registrado en auditoría."),

            (["dashboard", "inicio", "panel", "estadistica", "estadisticas"],
             "El Dashboard muestra un resumen del día: trabajadores registrados, entradas, salidas, "
             "personas que siguen en instalaciones y el último evento. También tiene accesos rápidos "
             "para registrar, tomar asistencia y ver el historial."),

            (["significa", "columnas", "campos", "cada dato", "los datos que"],
             "Los datos que verás significan:\n"
             "• Fecha: día de la marcación (AAAA-MM-DD).\n"
             "• Día: lunes a sábado.\n"
             "• Código: identificación del trabajador.\n"
             "• Nombre: nombre completo registrado.\n"
             "• Cargo: puesto de trabajo.\n"
             "• Entrada: hora de la primera marcación del día.\n"
             "• Salida: hora de la segunda marcación del día.\n"
             "• Matching Level: porcentaje de coincidencia facial.\n"
             "• Horas: tiempo transcurrido entre entrada y salida."),

            (["cargo", "cargos", "puesto"],
             "El cargo es el puesto del trabajador dentro de DELISABORES (por ejemplo: Gerente General, "
             "Perfumista, Asesor de Ventas, Cajero, Almacenista). Al registrarlo puedes elegir uno de la "
             "lista o escribir uno nuevo. Después puedes cambiarlo en 'Perfiles Biométricos'."),

            (["dias", "días", "laborables", "horario", "lunes", "sabado", "sábado"],
             "Los días laborables indican qué días trabaja la persona (lunes a sábado). Se eligen al "
             "registrar y se pueden editar en 'Perfiles Biométricos'. Si una persona marca un día no "
             "asignado, la cámara lo advierte con 'DÍA NO ASIGNADO'."),

            (["camara", "cámara", "no reconoce", "no me reconoce", "no captura", "lento", "tarda"],
             "Si la cámara no reconoce o tarda:\n"
             "• Espera a que termine 'CARGANDO MODELO DE RECONOCIMIENTO' (la primera vez tarda más).\n"
             "• Haz clic sobre la ventana de la cámara antes de presionar ESPACIO.\n"
             "• Ubícate de frente, con buena luz y sin contraluz.\n"
             "• Baja un poco el Matching Level (por ejemplo a 65%-70%).\n"
             "• Verifica que el rostro esté registrado en 'Perfiles Biométricos'.\n"
             "• Si cambió mucho tu apariencia, vuelve a registrar el rostro."),

            (["exportar", "excel", "descargar"],
             "Puedes exportar a Excel desde 'Historial y Registros' (botón Exportar), desde 'Lista Mensual' "
             "(Exportar mes) y la auditoría desde los botones de seguridad de la Lista Mensual."),

            (["seguridad", "cifrado", "datos guardan", "donde se guarda", "guardan", "carpeta", "almacen", "llave", "backup", "respaldo"],
             "Los datos se guardan localmente en la carpeta 'data' del proyecto. Los vectores faciales "
             "están cifrados con AES-256 y cada marcación se firma con HMAC-SHA256 para detectar "
             "alteraciones. En la parte inferior de 'Lista Mensual' puedes exportar/restaurar la llave "
             "maestra y exportar la auditoría. Guarda el respaldo y su contraseña en un lugar seguro."),

            (["tema", "colores", "color de letra", "paleta", "oscuro", "claro", "calido", "frio", "blanco"],
             "En 'Tema y Colores' puedes personalizar la interfaz:\\n"
             "• Cuatro paletas: Oscuro, Claro/Blanco, Cálido y Frío.\\n"
             "• Color de las letras: automático o uno a elección (blanco, negro, azul, verde, "
             "dorado, rojo, gris).\\n"
             "• Al elegir, la selección se guarda y se mantiene en las próximas sesiones.\\n"
             "Pulsa 'Aplicar' en la paleta o 'Aplicar color de letra' para ver el cambio al instante."),

            (["dentro", "instalaciones", "cuantas personas", "cuantas estan", "presentes"],
             "El sistema cuenta las personas dentro de las instalaciones: quien marca ENTRADA y "
             "aún no marca SALIDA está dentro. La cantidad y los nombres aparecen:\\n"
             "• En el Dashboard (tarjeta 'EN INSTALACIONES' y línea 'PERSONAS DENTRO').\\n"
             "• En 'Control de Asistencia' (línea inferior con los nombres).\\n"
             "• En 'Lista Mensual' (línea 'Personas dentro de instalaciones').\\n"
             "El conteo se reinicia cada día."),

            (["agradezco", "gracias", "muchas gracias"],
             "¡Con gusto! Si necesitas otra cosa, aquí estoy para ayudarte con DELISABORES."),

            (["chatbot", "asistente", "deli bot", "delibot", "ayuda"],
             "Soy DeliBot, tu asistente dentro de DELISABORES. Te explico para qué sirve cada botón y "
             "cada dato del sistema. Prueba preguntar: '¿Cómo registro un trabajador?', "
             "'¿Qué es Matching Level?' o '¿Cómo funciona la lista mensual?'."),
        ]

        for keywords, answer in rules:
            if any(k in q for k in keywords):
                return answer

        return (
            "No entendí esa pregunta. Puedo explicarte estos temas:\n"
            "• Registrar trabajador\n"
            "• Control de entrada y salida\n"
            "• Matching Level\n"
            "• Historial y registros\n"
            "• Lista mensual\n"
            "• Perfiles biométricos\n"
            "• Cargos y días laborables\n"
            "• Cámara y reconocimiento\n"
            "• Seguridad y respaldos\n"
            "Escribe, por ejemplo: '¿Cómo tomo la entrada y salida?'"
        )

    # ------------------------------------------------------------------
    # TEMA Y COLORES
    # ------------------------------------------------------------------
    @_track_view
    def show_theme_settings(self):
        self._clear_view()
        self._label(
            self.main_view, text="TEMA Y COLORES",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=(10, 5))
        self._label(
            self.main_view,
            text="Elija la paleta de la interfaz y el color de las letras. "
                 "La selección se guarda y se mantiene en las próximas sesiones.",
            font=ctk.CTkFont(size=12), text_color="#95a5a6"
        ).pack(pady=(0, 15))

        self._label(
            self.main_view, text="Paletas disponibles:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(0, 8))

        palettes_frame = ctk.CTkFrame(self.main_view, fg_color="transparent")
        palettes_frame.pack(pady=5)

        for key, defn in theme.THEMES.items():
            active = (key == self.T.get("palette"))
            card = ctk.CTkFrame(
                palettes_frame, width=250, height=170,
                border_width=2,
                border_color=self.T["gold"] if active else self.T["card"]
            )
            card.pack(side="left", padx=10, pady=5)
            card.pack_propagate(False)

            swatch = ctk.CTkFrame(card, height=34, fg_color=defn["sidebar"])
            swatch.pack(fill="x", padx=12, pady=(12, 8))
            self._label(
                swatch, text=defn["label"],
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=defn["sidebar_text"]
            ).pack(pady=4)

            self._label(
                card, text=f"Letras por defecto: {defn['text']}",
                font=ctk.CTkFont(size=11), text_color=defn["dim"]
            ).pack()

            self._label(
                card,
                text="PALETA ACTIVA" if active else "Tema de la interfaz",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=self.T["gold"] if active else self.T["dim"]
            ).pack(pady=(2, 8))

            self._button(
                card, text="Seleccionada" if active else "Aplicar",
                width=130, state="disabled" if active else "normal",
                fg_color=self.T["primary"],
                command=lambda k=key: self.apply_theme(palette=k)
            ).pack()

        self._label(
            self.main_view, text="Color de las letras:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(22, 5))

        color_frame = ctk.CTkFrame(self.main_view, fg_color="transparent")
        color_frame.pack(pady=5)

        display_labels = {"auto": "Automático (por defecto de la paleta)"}
        self._tc_options = list(theme.TEXT_COLORS.keys())
        self._tc_labels = [display_labels.get(k, k) for k in self._tc_options]
        current_key = self.T.get("text_choice", "auto")
        self.text_color_var = ctk.StringVar(
            value=display_labels.get(current_key, current_key)
        )
        ctk.CTkComboBox(
            color_frame, values=self._tc_labels, variable=self.text_color_var, width=300
        ).pack(side="left", padx=5)
        self._button(
            color_frame, text="Aplicar color de letra", width=190,
            fg_color=BRAND_PURPLE, command=self._apply_text_color
        ).pack(side="left", padx=8)

        preview = ctk.CTkFrame(self.main_view, fg_color=self.T["card"], corner_radius=10)
        preview.pack(fill="x", padx=80, pady=(25, 10))
        self._label(
            preview, text="Vista previa: DELISABORES · Control de Entradas y Salidas",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(14, 4))
        self._label(
            preview,
            text="Así se verán los textos del sistema con el tema y el color de letra elegidos.",
            font=ctk.CTkFont(size=12)
        ).pack(pady=(0, 14))

        self._label(
            self.main_view,
            text="Consejo: en paletas claras use letras negras o azules; en paletas oscuras "
                 "use letras blancas o doradas.",
            font=ctk.CTkFont(size=11), text_color="#f1c40f"
        ).pack(pady=(10, 15))

    def _apply_text_color(self):
        label = self.text_color_var.get()
        key = "auto"
        if label in self._tc_labels:
            key = self._tc_options[self._tc_labels.index(label)]
        self.apply_theme(text_color=key)

    # ------------------------------------------------------------------
    # PERFILES BIOMÉTRICOS
    # ------------------------------------------------------------------
    @_track_view
    def show_profiles(self):
        self._clear_view()
        self._label(
            self.main_view, text="PERFILES BIOMÉTRICOS DEL PERSONAL",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=10)

        header_frame = ctk.CTkFrame(self.main_view, fg_color="#2c3e50", height=30)
        header_frame.pack(fill="x", padx=30, pady=(5, 0))

        headers = ["Código", "Nombre", "Cargo", "Días laborables", "Registro", "Acciones"]
        widths = [100, 190, 150, 260, 120, 150]
        for i, text in enumerate(headers):
            self._label(
                header_frame, text=text, text_color="white", width=widths[i],
                font=ctk.CTkFont(weight="bold", size=11)
            ).pack(side="left", padx=5)

        scroll_frame = ctk.CTkScrollableFrame(self.main_view, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        profiles = self.persistence.load_profiles()
        if not profiles:
            self._label(scroll_frame, text="No hay trabajadores registrados.").pack(pady=20)
            return

        for code, info in profiles.items():
            row = ctk.CTkFrame(scroll_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)

            dias = info.get('dias', [])
            dias_txt = ", ".join(d.capitalize() for d in dias) if dias else "No asignados"
            fecha_reg = info.get('fecha_registro', 'N/A')
            if isinstance(fecha_reg, str) and len(fecha_reg) >= 10:
                fecha_reg = fecha_reg[:10]

            self._label(row, text=code, width=widths[0], anchor="w").pack(side="left", padx=5)
            self._label(row, text=info.get('nombre', 'N/A'), width=widths[1], anchor="w").pack(side="left", padx=5)
            self._label(row, text=info.get('cargo', 'Sin cargo'), width=widths[2], anchor="w").pack(side="left", padx=5)
            self._label(row, text=dias_txt, width=widths[3], anchor="w",
                         font=ctk.CTkFont(size=10)).pack(side="left", padx=5)
            self._label(row, text=fecha_reg, width=widths[4], anchor="w").pack(side="left", padx=5)

            actions = ctk.CTkFrame(row, fg_color="transparent", width=widths[5])
            actions.pack(side="left", padx=5)
            self._button(
                actions, text="Editar", width=65, height=24, fg_color="#3498db",
                hover_color="#2980b9", command=lambda c=code: self._edit_profile_logic(c)
            ).pack(side="left", padx=3)
            self._button(
                actions, text="Eliminar", width=70, height=24, fg_color=BRAND_RED,
                hover_color="#962d22",
                command=lambda c=code, n=info.get('nombre'): self._delete_profile_logic(c, n)
            ).pack(side="left", padx=3)

            ctk.CTkFrame(scroll_frame, height=1, fg_color="#34495e").pack(fill="x")

    def _edit_profile_logic(self, code):
        profiles = self.persistence.load_profiles()
        info = profiles.get(code, {})

        win = ctk.CTkToplevel(self)
        win.title(f"Editar perfil {code}")
        win.geometry("430x430")
        win.grab_set()

        self._label(win, text=info.get('nombre', 'N/A'),
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=12)

        self._label(win, text="Cargo:").pack()
        cargo_combo = ctk.CTkComboBox(win, values=CARGOS, width=300)
        cargo_combo.set(info.get('cargo', CARGOS[0]))
        cargo_combo.pack(pady=5)

        self._label(win, text="Días laborables:").pack(pady=(10, 2))
        days_frame = ctk.CTkFrame(win, fg_color="transparent")
        days_frame.pack(pady=5)
        vars_dias = {}
        current_days = info.get('dias', [])
        for dia in DIAS_LABORABLES:
            var = ctk.BooleanVar(value=dia in current_days)
            vars_dias[dia] = var
            ctk.CTkCheckBox(days_frame, text=dia.capitalize(), variable=var, width=95).pack(side="left", padx=2)

        def guardar():
            nuevo_cargo = cargo_combo.get().strip() or "Sin cargo"
            nuevos_dias = [d for d, v in vars_dias.items() if v.get()]
            if self.persistence.update_profile_metadata(code, nuevo_cargo, nuevos_dias):
                self.persistence.log_admin_action(
                    "UPDATE_EMPLOYEE", code,
                    f"Cargo: {nuevo_cargo} · Días: {', '.join(nuevos_dias)}"
                )
                win.destroy()
                self.show_profiles()
            else:
                messagebox.showerror("Error", "No se pudo actualizar el perfil.")

        self._button(win, text="Guardar cambios", fg_color=BRAND_GREEN,
                      hover_color="#1e8449", command=guardar).pack(pady=20)
        self._button(win, text="Cancelar", fg_color="#7f8c8d",
                      hover_color="#5d6d7e", command=win.destroy).pack()

    def _delete_profile_logic(self, code, name):
        msg = f"¿Está seguro de eliminar el perfil de {name} ({code})?\nEsta acción no se puede deshacer."
        if not messagebox.askyesno("Confirmar eliminación", msg):
            return

        if self.persistence.delete_profile(code):
            self.persistence.log_admin_action(
                "DELETE_PROFILE", code,
                f"Perfil biométrico de {name} eliminado permanentemente."
            )
            messagebox.showinfo("Éxito", f"Perfil de {name} eliminado.")
            self.show_profiles()
        else:
            messagebox.showerror("Error", "No se pudo eliminar el perfil.")

    # ------------------------------------------------------------------
    # SISTEMA Y AUDITORÍA
    # ------------------------------------------------------------------
    @_track_view
    def show_admin_audit(self):
        logs = self.persistence.get_admin_audit_logs()
        self._clear_view()

        self._label(
            self.main_view, text="SISTEMA Y AUDITORÍA",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=BRAND_GOLD
        ).pack(pady=10)

        f_keys = ctk.CTkFrame(self.main_view, fg_color="transparent")
        f_keys.pack(pady=5)

        self._button(
            f_keys, text="Exportar Llave", fg_color="#e67e22", hover_color="#d35400",
            command=self._handle_key_backup, width=130, height=28
        ).pack(side="left", padx=5)
        self._button(
            f_keys, text="Restaurar Llave", fg_color=BRAND_GREEN, hover_color="#1e8449",
            command=self._handle_key_restore, width=130, height=28
        ).pack(side="left", padx=5)
        self._button(
            f_keys, text="Exportar Auditoría", fg_color="#3498db", hover_color="#2980b9",
            command=self._export_audit_to_excel, width=160, height=28
        ).pack(side="left", padx=5)

        telemetry = self.persistence.get_system_telemetry()
        self._label(
            self.main_view,
            text=f"Perfiles: {telemetry['biometria']['rostros_registrados']} · "
                 f"Base biométrica: {telemetry['biometria']['peso_base_datos']} · "
                 f"Historial: {telemetry['logs']['asistencia']}",
            font=ctk.CTkFont(size=11), text_color="#95a5a6"
        ).pack(pady=5)

        self._label(
            self.main_view,
            text=f"Carpeta de datos: {os.path.dirname(self.persistence.profiles_path)}",
            font=ctk.CTkFont(size=10), text_color="#7f8c8d"
        ).pack(pady=(0, 5))

        scroll_frame = ctk.CTkScrollableFrame(self.main_view, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, padx=10, pady=5)

        if not logs:
            self._label(scroll_frame, text="No hay eventos registrados.").pack(pady=10)
            return

        header_frame = ctk.CTkFrame(scroll_frame, fg_color="#2c3e50", height=25)
        header_frame.pack(fill="x", pady=(0, 2))
        headers = ["Fecha/Hora", "Evento", "Objeto", "Descripción"]
        widths = [140, 150, 110, 460]
        for i, text in enumerate(headers):
            self._label(
                header_frame, text=text, text_color="white", width=widths[i],
                font=ctk.CTkFont(size=10, weight="bold"), anchor="w"
            ).pack(side="left", padx=3)

        for log in reversed(logs[-40:]):
            f_row = ctk.CTkFrame(scroll_frame, fg_color="transparent")
            f_row.pack(fill="x", pady=0)

            ts = log['timestamp'].split('.')[0].replace('T', ' ')
            event_type = log['event_type']
            target_id = log['target_id']
            description = log['description']
            if len(description) > 85:
                description = description[:85] + "..."

            event_color = "#3498db" if ("CREATE" in event_type or "ENROLL" in event_type) else \
                "#e74c3c" if "DELETE" in event_type else \
                "#f39c12" if "SESSION" in event_type else "#95a5a6"

            self._label(f_row, text=ts, width=widths[0], font=ctk.CTkFont(size=10),
                         anchor="w", text_color="#bdc3c7").pack(side="left", padx=3)
            self._label(f_row, text=event_type, width=widths[1],
                         font=ctk.CTkFont(size=10, weight="bold"), anchor="w",
                         text_color=event_color).pack(side="left", padx=3)
            self._label(f_row, text=target_id, width=widths[2], font=ctk.CTkFont(size=10),
                         anchor="w", text_color="#ecf0f1").pack(side="left", padx=3)
            self._label(f_row, text=description, width=widths[3], font=ctk.CTkFont(size=10),
                         anchor="w", text_color="#95a5a6").pack(side="left", padx=3)

    def _export_audit_to_excel(self):
        logs = self.persistence.get_admin_audit_logs()
        if not logs:
            messagebox.showwarning("Exportar", "No hay registros de auditoría para exportar.")
            return

        df = pd.DataFrame(logs).sort_values(by='timestamp', ascending=False)
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"Auditoria_Delisabores_{datetime.datetime.now().strftime('%Y%m%d')}"
        )
        if filename:
            try:
                df.to_excel(filename, index=False, engine='openpyxl')
                messagebox.showinfo("Éxito", f"Auditoría exportada a:\n{filename}")
                self.persistence.log_admin_action(
                    "EXPORT_AUDIT", "SYSTEM", "Exportación completa del log de auditoría"
                )
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo exportar el archivo: {e}")

    def _handle_key_backup(self):
        filepath = filedialog.asksaveasfilename(
            defaultextension=".vault",
            filetypes=[("Security Vault", "*.vault")],
            title="Guardar respaldo de seguridad",
            initialfile="backup_delisabores.vault"
        )
        if not filepath:
            return

        dialog = ctk.CTkInputDialog(text="Cree una contraseña para proteger este respaldo:",
                                    title="Cifrar Backup")
        pw = dialog.get_input()
        if not pw:
            return

        try:
            if self.security.export_key_backup(pw, filepath):
                messagebox.showinfo("Éxito", "Respaldo generado correctamente.\n"
                                             "Guarde el archivo y la contraseña en un lugar seguro.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar la llave: {str(e)}")

    def _handle_key_restore(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("Security Vault", "*.vault")],
            title="Seleccione el archivo de respaldo"
        )
        if not filepath:
            return

        dialog = ctk.CTkInputDialog(text="Ingrese la contraseña de recuperación:",
                                    title="Descifrar Backup")
        pw = dialog.get_input()
        if not pw:
            return

        confirm = messagebox.askyesno(
            "Restauración crítica",
            "Al restaurar una llave se sobrescribirá la actual. Si no coincide con la base "
            "de datos, perderá el acceso a los perfiles registrados.\n\n¿Desea continuar?"
        )
        if not confirm:
            return

        try:
            if self.security.import_key_backup(pw, filepath):
                messagebox.showinfo("Éxito", "Llave restaurada correctamente.\n"
                                             "El sistema se cerrará para aplicar los cambios.")
                self._on_closing()
            else:
                messagebox.showerror("Error", "Contraseña incorrecta o archivo de respaldo inválido.")
        except Exception as e:
            messagebox.showerror("Error crítico", f"Fallo en la restauración: {str(e)}")

    # ------------------------------------------------------------------
    # CIERRE SEGURO
    # ------------------------------------------------------------------
    def _on_closing(self):
        self.stop_event.set()
        if self.worker_process and self.worker_process.is_alive():
            self.worker_process.terminate()
        self.destroy()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    app = ReconApp()
    app.mainloop()
