# utils/color_utils.py

from typing import Tuple


# -----------------------------------------------------
# HEX TO RGB
# -----------------------------------------------------

def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")

    if len(hex_color) != 6:
        raise ValueError("Invalid hex color format")

    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


# -----------------------------------------------------
# RGBA STRING
# -----------------------------------------------------

def to_rgba(hex_color: str, alpha: float = 1.0) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return f"rgba({r},{g},{b},{alpha})"


# -----------------------------------------------------
# AUTO CONTRAST (black or white text)
# -----------------------------------------------------

def get_contrast_color(hex_color: str) -> str:
    r, g, b = hex_to_rgb(hex_color)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b)

    return "#000000" if luminance > 186 else "#FFFFFF"
    
    
# -----------------------------------------------------
# AVAILABLE PLOTLY COLORSCALES
# -----------------------------------------------------

import plotly.express as px

ALL_COLORSCALES = sorted(px.colors.named_colorscales())


# ======================================
# SAFE HEX → RGBA
# ======================================
def hex_to_rgba(hex_color, alpha=0.2):
    """Convert hex color to rgba safely."""
    if not hex_color or not isinstance(hex_color, str):
        hex_color = "#888888"

    hex_color = hex_color.lstrip("#")

    if len(hex_color) != 6:
        hex_color = "888888"

    try:
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
    except Exception:
        r, g, b = 136, 136, 136

    return f"rgba({r},{g},{b},{alpha})"