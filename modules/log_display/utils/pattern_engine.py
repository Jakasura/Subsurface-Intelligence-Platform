# utils/pattern_engine.py

import os
from typing import Dict, List, Any, Optional
from math import ceil
from PIL import Image


# =========================================================
# BASE PATH (relative-safe)
# =========================================================

BASE_PATTERN_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "assets",
    "patterns"
)


# =========================================================
# PNG PATTERN LIBRARY
# =========================================================

PNG_PATTERN_LIBRARY: Dict[str, Dict[str, Any]] = {
    "SAND": {"file": "sand.png", "name": "Sandstone", "category": "clastic"},
    "SHALE": {"file": "shale.png", "name": "Shale", "category": "clastic"},
    "LIME": {"file": "lime.png", "name": "Limestone", "category": "carbonate"},
    "COAL": {"file": "coal.png", "name": "Coal", "category": "organic"},
    "DOLO": {"file": "dolo.png", "name": "Dolomite", "category": "carbonate"},
    "SILT": {"file": "silt.png", "name": "Siltstone", "category": "clastic"},
    "CLAY": {"file": "clay.png", "name": "Claystone", "category": "clastic"},
    "GRAV": {"file": "grav.png", "name": "Gravel", "category": "clastic"},
    "MUD": {"file": "mud.png", "name": "Mudstone", "category": "clastic"},
    "BAS": {"file": "bas.png", "name": "Basalt", "category": "igneous"},
    "CHERT": {"file": "chert.png", "name": "Chert", "category": "siliceous"},
    "MARL": {"file": "marl.png", "name": "Marl", "category": "mixed"},
}


# =========================================================
# VECTOR PATTERN LIBRARY
# =========================================================

VECTOR_PATTERN_LIBRARY: Dict[str, Dict[str, Any]] = {
    "SAND": {"color": "#f4d03f", "pattern_style": "dots"},
    "SHALE": {"color": "#95a5a6", "pattern_style": "horizontal_lines"},
    "LIME": {"color": "#3498db", "pattern_style": "diagonal_lines"},
    "COAL": {"color": "#2c3e50", "pattern_style": "solid"},
    "DOLO": {"color": "#e67e22", "pattern_style": "grid"},
    "SILT": {"color": "#d35400", "pattern_style": "small_dots"},
    "CLAY": {"color": "#a569bd", "pattern_style": "dots_lines"},
    "GRAV": {"color": "#7f8c8d", "pattern_style": "circles"},
    "MUD": {"color": "#5d6d7e", "pattern_style": "horizontal_dashes"},
    "BAS": {"color": "#17202a", "pattern_style": "vertical_lines"},
    "CHERT": {"color": "#1abc9c", "pattern_style": "crosshatch"},
    "MARL": {"color": "#52be80", "pattern_style": "dots_grid"},
}


# =========================================================
# IMAGE CACHE
# =========================================================

_PATTERN_CACHE: Dict[str, Image.Image] = {}


# =========================================================
# PNG LOAD FUNCTION
# =========================================================

def load_pattern_image(code: str) -> Optional[Image.Image]:
    """
    Load PNG pattern image and cache it.
    Returns PIL Image or None if not found.
    """

    if code in _PATTERN_CACHE:
        return _PATTERN_CACHE[code]

    meta = PNG_PATTERN_LIBRARY.get(code)
    if not meta:
        return None

    file_path = os.path.join(BASE_PATTERN_PATH, meta["file"])

    if not os.path.exists(file_path):
        return None

    img = Image.open(file_path)
    _PATTERN_CACHE[code] = img
    return img


# =========================================================
# ACCESSORS
# =========================================================

def get_png_pattern_path(code: str) -> Optional[str]:
    meta = PNG_PATTERN_LIBRARY.get(code)
    if not meta:
        return None
    return os.path.join(BASE_PATTERN_PATH, meta["file"])


def get_lithology_name(code: str) -> str:
    if code in PNG_PATTERN_LIBRARY:
        return PNG_PATTERN_LIBRARY[code]["name"]
    return code


def get_lithology_category(code: str) -> Optional[str]:
    meta = PNG_PATTERN_LIBRARY.get(code)
    if not meta:
        return None
    return meta.get("category")


def get_vector_color(code: str) -> str:
    return VECTOR_PATTERN_LIBRARY.get(code, {}).get("color", "#cccccc")


def get_vector_pattern(code: str) -> str:
    return VECTOR_PATTERN_LIBRARY.get(code, {}).get("pattern_style", "")


# =========================================================
# TILE CALCULATION (for PNG tiling)
# =========================================================

def compute_png_tiles(
    x_min: float,
    x_max: float,
    top: float,
    bottom: float,
    tile_size: float = 8
) -> List[Dict[str, float]]:
    """
    Compute tile positions for PNG repeat fill.
    """

    width = x_max - x_min
    height = bottom - top

    n_tiles_x = max(1, ceil(width / tile_size))
    n_tiles_y = max(1, ceil(height / tile_size))

    sizex = width / n_tiles_x
    sizey = height / n_tiles_y

    tiles = []

    for i in range(n_tiles_x):
        for j in range(n_tiles_y):
            tiles.append({
                "x": x_min + i * sizex,
                "y": top + j * sizey,
                "sizex": sizex,
                "sizey": sizey
            })

    return tiles


# =========================================================
# VALIDATION
# =========================================================

def validate_lith_volume(lith_dict: Dict[str, Dict[str, Any]]) -> bool:
    """
    Ensure total lith volume equals 100%.
    """
    total = sum(v.get("volume", 0) for v in lith_dict.values())
    return total == 100


# =========================================================
# UNIQUE LITH EXTRACTION
# =========================================================

def extract_used_lithologies(lith_data: List[Dict]) -> List[str]:
    """
    Extract unique lith codes from dataset.
    """
    used = []
    for zone in lith_data:
        for lith in zone.get("lith", {}):
            if lith not in used:
                used.append(lith)
    return used


# =========================================================
# CACHE CONTROL
# =========================================================

def clear_pattern_cache():
    _PATTERN_CACHE.clear()