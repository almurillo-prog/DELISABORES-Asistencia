# src/theme.py
"""
Sistema de temas y paletas de color de DELISABORES.

Permite elegir entre paletas cálidas, frías, oscuras y claras (blanco),
además de personalizar el color de las letras. La preferencia se guarda
en data/meta/preferences.json para conservarse entre sesiones.
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFS_PATH = os.path.join(BASE_DIR, "data", "meta", "preferences.json")

# Opciones de color de letra disponibles en la interfaz.
TEXT_COLORS = {
    "auto": None,          # usa el color por defecto de la paleta
    "Blanco": "#FFFFFF",
    "Negro": "#1A1A1A",
    "Azul": "#2980B9",
    "Verde": "#27AE60",
    "Dorado": "#C9A227",
    "Rojo": "#E74C3C",
    "Gris": "#7F8C8D",
}

# Paletas disponibles: oscura, clara (blanco), cálida y fría.
THEMES = {
    "oscuro": {
        "label": "Oscuro",
        "mode": "dark",
        "sidebar": "#24182E",
        "sidebar_text": "#C9A227",
        "primary": "#5B2C6F",
        "primary_hover": "#7D3C98",
        "gold": "#C9A227",
        "text": "#FFFFFF",
        "dim": "#95A5A6",
        "card": "#34495E",
        "header": "#2C3E50",
        "success": "#27AE60",
        "success_hover": "#1E8449",
        "danger": "#C0392B",
        "danger_hover": "#962D22",
        "warning": "#E67E22",
        "warning_hover": "#D35400",
        "info": "#3498DB",
        "info_hover": "#2980B9",
        "neutral": "#7F8C8D",
        "neutral_hover": "#5D6D7E",
        "button_text": "#FFFFFF",
    },
    "claro": {
        "label": "Claro / Blanco",
        "mode": "light",
        "sidebar": "#FFFFFF",
        "sidebar_text": "#B7950B",
        "primary": "#2C74B3",
        "primary_hover": "#1F5A8F",
        "gold": "#B7950B",
        "text": "#1A1A1A",
        "dim": "#5D6D7E",
        "card": "#BDC3C7",
        "header": "#2C3E50",
        "success": "#1E8449",
        "success_hover": "#196F3D",
        "danger": "#C0392B",
        "danger_hover": "#962D22",
        "warning": "#CA6F1E",
        "warning_hover": "#BA4A00",
        "info": "#2471A3",
        "info_hover": "#1B4F72",
        "neutral": "#7F8C8D",
        "neutral_hover": "#5D6D7E",
        "button_text": "#FFFFFF",
    },
    "calido": {
        "label": "Cálido",
        "mode": "dark",
        "sidebar": "#3E2723",
        "sidebar_text": "#F5B041",
        "primary": "#E67E22",
        "primary_hover": "#CA6F1E",
        "gold": "#F5B041",
        "text": "#FFF3E0",
        "dim": "#E0C9A6",
        "card": "#5D4037",
        "header": "#4E342E",
        "success": "#27AE60",
        "success_hover": "#1E8449",
        "danger": "#E74C3C",
        "danger_hover": "#C0392B",
        "warning": "#F1C40F",
        "warning_hover": "#D4AC0D",
        "info": "#E67E22",
        "info_hover": "#CA6F1E",
        "neutral": "#8D6E63",
        "neutral_hover": "#6D4C41",
        "button_text": "#FFFFFF",
    },
    "frio": {
        "label": "Frío",
        "mode": "dark",
        "sidebar": "#1A2634",
        "sidebar_text": "#5DADE2",
        "primary": "#2980B9",
        "primary_hover": "#1F618D",
        "gold": "#5DADE2",
        "text": "#EAF6FF",
        "dim": "#A9CCE3",
        "card": "#2E5266",
        "header": "#213746",
        "success": "#1ABC9C",
        "success_hover": "#17A589",
        "danger": "#E74C3C",
        "danger_hover": "#C0392B",
        "warning": "#F1C40F",
        "warning_hover": "#D4AC0D",
        "info": "#3498DB",
        "info_hover": "#2471A3",
        "neutral": "#5D7F99",
        "neutral_hover": "#446A82",
        "button_text": "#FFFFFF",
    },
}

DEFAULT_PREFS = {"palette": "oscuro", "text_color": "auto"}


def load_prefs():
    """Carga las preferencias de tema; si no existen o están corruptas, usa los valores por defecto."""
    try:
        if os.path.exists(PREFS_PATH):
            with open(PREFS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            palette = data.get("palette", "oscuro")
            text_color = data.get("text_color", "auto")
            if palette not in THEMES:
                palette = "oscuro"
            if text_color not in TEXT_COLORS:
                text_color = "auto"
            return {"palette": palette, "text_color": text_color}
    except Exception:
        pass
    return dict(DEFAULT_PREFS)


def save_prefs(prefs):
    """Persiste las preferencias de tema en data/meta/preferences.json."""
    try:
        os.makedirs(os.path.dirname(PREFS_PATH), exist_ok=True)
        with open(PREFS_PATH, "w", encoding="utf-8") as f:
            json.dump(prefs, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"[ERROR THEME] No se pudieron guardar las preferencias: {e}")
        return False


def build_theme(palette=None, text_color=None):
    """
    Devuelve un diccionario de colores activo.
    Si text_color no es 'auto', sobrescribe el color de letra por defecto de la paleta.
    """
    prefs = load_prefs()
    palette = palette or prefs["palette"]
    text_color = text_color or prefs["text_color"]
    if palette not in THEMES:
        palette = "oscuro"

    theme = dict(THEMES[palette])
    theme["palette"] = palette
    theme["palette_label"] = THEMES[palette]["label"]
    theme["text_choice"] = text_color

    override = TEXT_COLORS.get(text_color)
    if override:
        theme["text"] = override

    return theme
