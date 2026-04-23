from modules.log_display.utils.draw_pattern_in_box import draw_pattern_in_box_manual, draw_pattern_in_box_calc
import streamlit as st
from modules.log_display.utils.library_pattern import LITH_LIBRARY
import plotly.graph_objects as go
import numpy as np

# =========================
# Helper Functions
# =========================
def header_line(style="solid", width=32):
    symbol_map = {
        "solid": "─",
        "dash": "-",
        "dot": "."
    }
    return symbol_map.get(style, "─") * width

def extract_las_header(las):
    if not las or not hasattr(las, "well"):
        return {}

    def safe_get(attr):
        return getattr(getattr(las.well, attr, None), "value", "Unknown")

    return {
        "well": safe_get("WELL"),
        "company": safe_get("COMP"),
        "field": safe_get("FLD"),
    }

def axis_ref(axis: str, index: int):
    if index == 1:
        return f"{axis} domain"
    return f"{axis}{index} domain"

# =========================================================
# GLOBAL HEADER (ROW 1 - FULL WIDTH)
# =========================================================
def render_global_header(fig, config, row=1, col=1):

    if not config:
        return

    company = config.get("company", "")
    field = config.get("field", "")
    well = config.get("well", "")
    date = config.get("date", "")
    theme = config.get("theme", "light")

    text_color = "#FFFFFF" if theme == "dark" else "#000000"

    try:
        subplot = fig.get_subplot(row, col)
        x_domain = subplot.xaxis.domain
        y_domain = subplot.yaxis.domain
    except:
        return

    x_center = sum(x_domain) / 2
    y_center = (y_domain[0] + y_domain[1]) / 2

    header_text = (
        f"<b>{well}</b><br>"
        f"Company : {company} | Field : {field} | Date : {date}"
    )

    fig.add_annotation(
        x=x_center,
        y=y_center,
        xref="paper",
        yref="paper",
        text=header_text,
        showarrow=False,
        align="center",
        font=dict(size=16, color=text_color)
    )
    
# =========================================================
# CURVE HEADER (FIXED RESPONSIVE WIDTH)
# =========================================================
def render_curve_header(
    fig,
    track_name: str,
    curves: list,
    row: int,
    col: int,
    theme: str = "light",
    track_name_color: str = "#FFFFFF",
    track_name_size: int = 12,
    top_padding: float = 0.01,
    bottom_padding: float = 0.01,
):
    if curves is None:
        curves = []

    text_color = "#FFFFFF" if theme == "dark" else "#FFFFFF"
    border_color = "#FFFFFF" if theme == "dark" else "#FFFFFF"
    track_name_color = track_name_color or text_color

    subplot = fig.get_subplot(row, col)
    if subplot is None:
        return

    x0, x1 = subplot.xaxis.domain
    y0, y1 = subplot.yaxis.domain

    x_center = (x0 + x1) / 2
    track_width = x1 - x0   # domain (0–1)

    # 🔥 NEW: pixel-aware width
    fig_width = fig.layout.width or 1200
    track_pixel_width = track_width * fig_width

    header_top = y1 - top_padding
    header_bottom = y0 + bottom_padding
    usable_height = max(header_top - header_bottom, 0.05)

    # =========================
    # BOX HEADER
    # =========================
    fig.add_shape(
        type="rect",
        xref="paper",
        yref="paper",
        x0=x0,
        x1=x1,
        y0=header_bottom,
        y1=header_top,
        line=dict(color=border_color, width=1),
        fillcolor="rgba(0,0,0,0)",
        layer="below"
    )

    # =========================
    # TRACK NAME
    # =========================
    y_track_name = header_top - usable_height * 0.12

    fig.add_annotation(
        x=x_center,
        y=y_track_name,
        xref="paper",
        yref="paper",
        text=f"<b>{track_name}</b>",
        showarrow=False,
        align="center",
        xanchor="center",
        yanchor="middle",
        font=dict(size=track_name_size, color=track_name_color),
        name="track_header_curve",
    )

    if not curves:
        return

    # =========================
    # 🔥 RESPONSIVE CHARACTER CAPACITY (PIXEL BASED)
    # =========================
    char_px = 8  # approx monospace width
    total_char_capacity = int(track_pixel_width / char_px)

    # jangan terlalu kecil / terlalu besar
    total_char_capacity = max(10, min(total_char_capacity, 120))

    # =========================
    # LAYOUT
    # =========================
    y_first_curve = header_top - usable_height * 0.30
    curve_block_step = usable_height * 0.22
    scale_gap = usable_height * 0.08

    for i, curve in enumerate(curves):
        y_curve_name = y_first_curve - i * curve_block_step
        y_curve_scale = y_curve_name - scale_gap

        if y_curve_scale < header_bottom:
            break

        xmin = getattr(curve, "xmin", None)
        xmax = getattr(curve, "xmax", None)
        name = getattr(curve, "name", "")
        unit = getattr(curve, "unit", "")
        color = getattr(curve, "color", text_color)
        style = getattr(curve, "style", "solid")
        reverse = getattr(curve, "reverse", False)

        title = f"{name} ({unit})" if unit else name

        # =========================
        # SCALE TEXT (RESPONSIVE)
        # =========================
        scale_text = ""
        if xmin is not None and xmax is not None:
            display_xmin, display_xmax = (
                (xmax, xmin) if reverse else (xmin, xmax)
            )

            left_txt = f"{display_xmin:g}"
            right_txt = f"{display_xmax:g}"

            fixed_len = len(left_txt) + len(right_txt) + 2

            # 🔥 line length dari pixel capacity
            line_length = total_char_capacity - fixed_len

            # clamp lebih longgar
            line_length = max(3, min(line_length, 100))

            line = style_symbol(style, length=line_length)

            scale_text = f"{left_txt} {line} {right_txt}"

        # =========================
        # CURVE TITLE
        # =========================
        fig.add_annotation(
            x=x_center,
            y=y_curve_name,
            xref="paper",
            yref="paper",
            text=f"<b>{title}</b>",
            showarrow=False,
            align="center",
            xanchor="center",
            yanchor="middle",
            font=dict(size=12, color=color),
            name="curve_title"
        )

        # =========================
        # SCALE LINE TEXT
        # =========================
        fig.add_annotation(
            x=x_center,
            y=y_curve_scale,
            xref="paper",
            yref="paper",
            text=f"<span style='font-family:monospace'>{scale_text}</span>",
            showarrow=False,
            align="center",
            xanchor="center",
            yanchor="middle",
            font=dict(size=11, color=color),
            name="curve_scale"
        )

# =========================================================
# HELPER LITHOLOGY HEADER
# =========================================================
def _prepare_lith_header_canvas(fig, track_name, lith_config, row, col, theme="dark"):
    subplot = fig.get_subplot(row, col)
    if subplot is None:
        return None

    x_domain = subplot.xaxis.domain
    y_domain = subplot.yaxis.domain

    x0, x1 = x_domain
    y0, y1 = y_domain
    width = x1 - x0
    height = y1 - y0

    font_color = "white" if theme == "light" else "white"
    border_color = "white" if theme == "light" else "white"

    fig.add_shape(
        type="rect",
        xref="paper",
        yref="paper",
        x0=x0,
        x1=x1,
        y0=y0,
        y1=0.98,
        line=dict(color=border_color, width=1),
        fillcolor="rgba(0,0,0,0)",
        layer="below"
    )

    fig.add_annotation(
        x=(x0 + x1) / 2,
        y=y1 - 0.12 * height,
        xref="paper",
        yref="paper",
        text=f"<b>{track_name}</b>",
        showarrow=False,
        xanchor="center",
        yanchor="middle",
        font=dict(
            size=getattr(lith_config, "header_size", 12),
            color=getattr(lith_config, "header_color", font_color)
        ),
        align="center",
        name="track_header_lith_calc"
    )

    fig.update_xaxes(visible=False, row=row, col=col)
    fig.update_yaxes(visible=False, row=row, col=col)

    return {
        "x0": x0, "x1": x1, "y0": y0, "y1": y1,
        "width": width, "height": height,
        "font_color": font_color,
        "border_color": border_color
    }

# =========================================================
# LITHOLOGY MANUAL HEADER
# =========================================================
def render_lithology_manual_header(
    fig,
    track_name,
    lith_config,
    row,
    col,
    mode="pattern",
    pattern_images=None,
    theme="dark"
):
    subplot = fig.get_subplot(row, col)
    if subplot is None:
        return

    x_domain = subplot.xaxis.domain
    y_domain = subplot.yaxis.domain

    x0, x1 = x_domain
    y0, y1 = y_domain
    width = x1 - x0
    height = y1 - y0

    font_color = "white" if theme == "light" else "white"
    border_color = "white" if theme == "light" else "white"

    # =====================================================
    # 1) BUILD LITH LIST
    # =====================================================
    lithologies = getattr(lith_config, "lithologies", None)

    if not lithologies:
        df_manual = st.session_state.get("lith_table")
        if df_manual is not None and not df_manual.empty and "Lithology" in df_manual.columns:
            codes = (
                df_manual["Lithology"]
                .dropna()
                .astype(str)
                .str.strip()
                .unique()
                .tolist()
            )
            lithologies = []
            for code in codes:
                lib = LITH_LIBRARY.get(code, {})
                lithologies.append({
                    "code": code,
                    "name": lib.get("name", code),
                    "color": lib.get("color", "#cccccc"),
                    "hatch": lib.get("hatch", "")
                })

    if not lithologies:
        return

    normalized_lithologies = []
    for lith in lithologies:
        if isinstance(lith, str):
            code = lith.strip()
            lib = LITH_LIBRARY.get(code, {})
            normalized_lithologies.append({
                "code": code,
                "name": lib.get("name", code),
                "color": lib.get("color", "#cccccc"),
                "hatch": lib.get("hatch", "")
            })
        else:
            code = str(lith.get("code", lith.get("name", ""))).strip()
            lib = LITH_LIBRARY.get(code, {})
            normalized_lithologies.append({
                "code": code,
                "name": lith.get("name", lib.get("name", code)),
                "color": lith.get("color", lib.get("color", "#cccccc")),
                "hatch": lith.get("hatch", lib.get("hatch", ""))
            })

    lithologies = normalized_lithologies

    # =====================================================
    # 2) OUTER HEADER BOX
    # =====================================================
    fig.add_shape(
        type="rect",
        xref="paper",
        yref="paper",
        x0=x0,
        x1=x1,
        y0=y0,
        y1=0.98,
        line=dict(color=border_color, width=1),
        fillcolor="rgba(0,0,0,0)",
        layer="below"
    )

    # =====================================================
    # 3) TITLE
    # =====================================================
    fig.add_annotation(
        x=(x0 + x1) / 2,
        y=y1 - 0.12 * height,
        xref="paper",
        yref="paper",
        text=f"<b>{track_name}</b>",
        showarrow=False,
        xanchor="center",
        yanchor="middle",
        font=dict(
            size=getattr(lith_config, "header_size", 12),
            color=getattr(lith_config, "header_color", font_color)
        ),
        align="center",
        name="track_header_lith_man"
    )

    # =====================================================
    # 4) ITEM LAYOUT
    # =====================================================
    n = len(lithologies)
    if n == 0:
        return

    side_pad = 0.02 * width
    usable_width = max(width - 2 * side_pad, 0.01)
    item_width = usable_width / n

    pattern_box_w = item_width * 0.58
    pattern_box_h = height * 0.28

    pattern_y_top = y0 + 0.62 * height
    pattern_y_bottom = pattern_y_top - pattern_box_h
    pattern_y_center = (pattern_y_top + pattern_y_bottom) / 2

    text_y = y0 + 0.20 * height

    pattern_text_map = {
        "..": "••••",
        "-.": "⟋•⟋•",
        "--": "────",
        "-|": "┼┼┼",
        "x": "×××",
        "+": "+++",
        "||": "│││",
        "-/": "⟋⟋⟋",
        "": ""
    }

    # =====================================================
    # 5) DRAW EACH LITH ITEM
    # =====================================================
    for i, lith in enumerate(lithologies):
        name = lith.get("name", lith.get("code", ""))
        color = lith.get("color", "#cccccc")
        hatch = lith.get("hatch", "")

        item_x0 = x0 + side_pad + i * item_width
        item_x1 = item_x0 + item_width
        item_center = (item_x0 + item_x1) / 2

        box_x0 = item_center - pattern_box_w / 2
        box_x1 = item_center + pattern_box_w / 2

        # warna dasar
        fig.add_shape(
            type="rect",
            xref="paper",
            yref="paper",
            x0=box_x0,
            x1=box_x1,
            y0=pattern_y_bottom,
            y1=pattern_y_top,
            line=dict(color=border_color, width=1),
            fillcolor=color,
            layer="above"
        )

        # pattern full area
        if hatch:
            draw_pattern_in_box_manual(
                fig,
                box_x0,
                box_x1,
                pattern_y_bottom,
                pattern_y_top,
                hatch,
                border_color
            )

        # label bawah
        fig.add_annotation(
            x=item_center,
            y=text_y,
            xref="paper",
            yref="paper",
            text=name,
            showarrow=False,
            xanchor="center",
            yanchor="middle",
            font=dict(
                size=getattr(lith_config, "legend_title_size_lith_man", 12),
                color=font_color
            ),
            align="center"
        )

    fig.update_xaxes(visible=False, row=row, col=col)
    fig.update_yaxes(visible=False, row=row, col=col)

# =========================================================
# LITHOLOGY CALC HEADER
# =========================================================
def render_lithology_calc_header(
    fig,
    track_name,
    lith_config,
    row,
    col,
    theme="dark"
):
    canvas = _prepare_lith_header_canvas(fig, track_name, lith_config, row, col, theme)
    if canvas is None:
        return

    x0, x1 = canvas["x0"], canvas["x1"]
    y0, y1 = canvas["y0"], canvas["y1"]
    width, height = canvas["width"], canvas["height"]
    font_color = canvas["font_color"]
    border_color = canvas["border_color"]

    calc_lithologies = [
        {"code": "ILLITE",  "name": "Shale",     "color": "#a9a9a9", "hatch": ".."},
        {"code": "QUARTZ",  "name": "Sandstone", "color": "#f4d03f", "hatch": "\\"},
        {"code": "CALCITE", "name": "Limestone", "color": "#5dade2", "hatch": "+"},
        {"code": "DOLO",    "name": "Dolomite",  "color": "#27ae60", "hatch": "-/"},
        {"code": "PHIT",    "name": "PHIT",      "color": "#000000", "hatch": ""}
    ]

    n = len(calc_lithologies)
    side_pad = 0.02 * width
    usable_width = max(width - 2 * side_pad, 0.01)
    item_width = usable_width / n
    pattern_box_w = item_width * 0.58
    pattern_box_h = height * 0.28
    pattern_y_top = y0 + 0.62 * height
    pattern_y_bottom = pattern_y_top - pattern_box_h
    text_y = y0 + 0.20 * height

    for i, lith in enumerate(calc_lithologies):
        name = lith["name"]
        color = lith["color"]
        hatch = lith["hatch"]

        item_x0 = x0 + side_pad + i * item_width
        item_x1 = item_x0 + item_width
        item_center = (item_x0 + item_x1) / 2

        box_x0 = item_center - pattern_box_w / 2
        box_x1 = item_center + pattern_box_w / 2

        fig.add_shape(
            type="rect",
            xref="paper",
            yref="paper",
            x0=box_x0,
            x1=box_x1,
            y0=pattern_y_bottom,
            y1=pattern_y_top,
            line=dict(color=border_color, width=1),
            fillcolor=color,
            layer="above"
        )

        if hatch:
            draw_pattern_in_box_calc(
                fig=fig,
                box_x0=box_x0,
                box_x1=box_x1,
                box_y0=pattern_y_bottom,
                box_y1=pattern_y_top,
                hatch=hatch,
                color=border_color
            )

        fig.add_annotation(
            x=item_center,
            y=text_y,
            xref="paper",
            yref="paper",
            text=name,
            showarrow=False,
            xanchor="center",
            yanchor="middle",
            font=dict(
                size=getattr(lith_config, "legend_title_size_lith_calc", 12),
                color=font_color
            ),
            align="center"
        )

# =========================================================
# Global Header Triple Combo
# =========================================================
def render_global_header_for_triple_combo(
    fig,
    track_name: str,
    col_start: int,
    col_span: int = 3,
    theme: str = "light",
    track_name_color: str = "#FFFFFF",
    track_name_size: int = 18,
    y_offset: float = 0.001,
):
    text_color = "#FFFFFF" if theme == "dark" else "#000000"
    track_name_color = track_name_color or text_color

    xaxis_start = "xaxis" if col_start == 1 else f"xaxis{col_start}"
    end_col = col_start + col_span - 1
    xaxis_end = "xaxis" if end_col == 1 else f"xaxis{end_col}"

    x0 = fig.layout[xaxis_start].domain[0]
    x1 = fig.layout[xaxis_end].domain[1]
    x_center = (x0 + x1) / 2

    # row 1 domain
    yaxis_row1 = "yaxis"
    row1_bottom, row1_top = fig.layout[yaxis_row1].domain
    y = row1_top - y_offset

    fig.add_annotation(
        x=x_center,
        y=y,
        xref="paper",
        yref="paper",
        text=f"<b>{track_name}</b>",
        showarrow=False,
        align="center",
        font=dict(size=track_name_size, color=track_name_color),
    )


# ======================================================
# Helper untuk konversi line style ke simbol header (panjang sama)
# ======================================================
def style_symbol(style: str, length: int = 40) -> str:
    """
    Convert line style to a repeated symbol string for header.
    Semua style akan punya panjang visual sama.
    """
    if style == "solid":
        return "─" * length
    elif style == "dash":
        return "−" * length   # minus panjang, satu karakter
    elif style == "dot":
        return "·" * length   # titik tunggal
    return "─" * length

# =========================================================
# TRIPLE COMBO HEADER (FIXED PER TRACK)
# =========================================================
def style_symbol(style: str, length: int = 40) -> str:
    if style == "solid":
        return "─" * length
    elif style == "dash":
        return "−" * length
    elif style == "dot":
        return "·" * length
    return "─" * length


def _get_xaxis_name(col_idx: int) -> str:
    return "xaxis" if col_idx == 1 else f"xaxis{col_idx}"


def _get_yaxis_name(row: int, col: int, total_cols: int) -> str:
    axis_num = (row - 1) * total_cols + col
    return "yaxis" if axis_num == 1 else f"yaxis{axis_num}"


def render_triple_combo_header(
    fig,
    track_name: str,
    track1: list,
    track2: list,
    track3: list,
    row: int,
    col: int,
    theme: str = "light",
    track_name_color: str = "#000000",
    track_name_size: int = 16,
    top_margin: float = 0.01,
):
    text_color = "#FFFFFF" if theme == "dark" else "#FFFFFF"
    border_color = "#FFFFFF" if theme == "dark" else "#FFFFFF"
    track_name_color = track_name_color or text_color

    groups = [("Track 1", track1), ("Track 2", track2), ("Track 3", track3)]

    if not any(len(tr) > 0 for _, tr in groups):
        return

    total_cols = len(fig._grid_ref[0])

    yaxis_name = _get_yaxis_name(row=row, col=col, total_cols=total_cols)
    row_bottom, row_top = fig.layout[yaxis_name].domain

    header_top = row_top - 0.01
    header_bottom = row_bottom + 0.01
    usable_height = max(header_top - header_bottom, 0.05)

    y_subtrack = header_top - usable_height * 0.16
    y_first_curve = header_top - usable_height * 0.34
    curve_step = usable_height * 0.24
    scale_gap = usable_height * 0.08

    for offset, (subtrack_name, curves) in enumerate(groups):
        if not curves:
            continue

        col_current = col + offset
        xaxis_name = _get_xaxis_name(col_current)
        x0, x1 = fig.layout[xaxis_name].domain
        x_center = (x0 + x1) / 2

        # BOX HEADER
        fig.add_shape(
            type="rect",
            xref="paper",
            yref="paper",
            x0=x0,
            x1=x1,
            y0=header_bottom,
            y1=0.96,
            line=dict(color=border_color, width=1),
            fillcolor="rgba(0,0,0,0)",
            layer="below"
        )

        fig.add_annotation(
            x=x_center,
            y=y_subtrack,
            xref="paper",
            yref="paper",
            text=f"<b>{subtrack_name}</b>",
            showarrow=False,
            align="center",
            xanchor="center",
            yanchor="middle",
            font=dict(size=14, color=track_name_color),
            name="track_header_triple_combo"

        )

        for i, curve in enumerate(curves):
            y_curve_name = y_first_curve - i * curve_step
            y_curve_scale = y_curve_name - scale_gap

            name = getattr(curve, "name", "")
            unit = getattr(curve, "unit", "")
            color = getattr(curve, "color", text_color)
            style = getattr(curve, "style", "solid")
            xmin = getattr(curve, "xmin", 0)
            xmax = getattr(curve, "xmax", 1)
            reverse = getattr(curve, "reverse", False)

            display_xmin, display_xmax = (xmax, xmin) if reverse else (xmin, xmax)
            title_text = f"{name} ({unit})" if unit else name
            line = style_symbol(style, length=18)
            scale_text = f"{display_xmin:g} {line} {display_xmax:g}"

            fig.add_annotation(
                x=x_center,
                y=y_curve_name,
                xref="paper",
                yref="paper",
                text=f"<b>{title_text}</b>",
                showarrow=False,
                align="center",
                xanchor="center",
                yanchor="middle",
                font=dict(size=12, color=color),
                name="triple_combo_title"
            )

            fig.add_annotation(
                x=x_center,
                y=y_curve_scale,
                xref="paper",
                yref="paper",
                text=f"<span style='font-family:monospace'>{scale_text}</span>",
                showarrow=False,
                align="center",
                xanchor="center",
                yanchor="middle",
                font=dict(size=11, color=color),
                name="triple_combo_scale"
            )

def build_gradient_image(gradients, width=256, height=6):
    import numpy as np
    from PIL import Image
    import matplotlib.colors as mcolors

    # =========================
    # CLEAN & SORT
    # =========================
    gradients = sorted(gradients, key=lambda g: g["position"])

    positions = []
    colors = []

    for g in gradients:
        pos = float(g["position"])
        col = g["color"]

        # normalize warna
        try:
            col = mcolors.to_rgba(col)
        except:
            col = (1, 1, 1, 1)

        positions.append(pos)
        colors.append(col)

    # clamp posisi (0–1)
    positions[0] = max(0.0, positions[0])
    positions[-1] = min(1.0, positions[-1])

    # =========================
    # BUILD COLORMAP
    # =========================
    cmap = mcolors.LinearSegmentedColormap.from_list(
        "custom",
        list(zip(positions, colors))
    )

    # =========================
    # BUILD IMAGE
    # =========================
    gradient = np.linspace(0, 1, width)
    gradient = np.tile(gradient, (height, 1))

    img = (cmap(gradient) * 255).astype(np.uint8)

    return Image.fromarray(img)

def render_image_header(
    fig,
    track,
    row,
    col,
    theme="light",
    track_name_color="#FFFFFF",
    track_name_size=12,
    top_padding=0.01,
    bottom_padding=0.01,
    bar_width_ratio=0.7,        # panjang bar
    bar_height_ratio=0.15,      # 🔥 ketebalan bar
    bar_vertical_offset=0.4,   # 🔥 posisi turun dari atas
    title_offset_ratio=0.12     # 🔥 posisi title
):
    cfg = track.image_config
    if not cfg:
        return

    subplot = fig.get_subplot(row, col)
    if subplot is None:
        return

    x0, x1 = subplot.xaxis.domain
    y0, y1 = subplot.yaxis.domain

    x_center = (x0 + x1) / 2

    header_top = y1 - top_padding
    header_bottom = y0 + bottom_padding
    usable_height = max(header_top - header_bottom, 0.05)

    # =========================
    # BOX HEADER
    # =========================
    fig.add_shape(
        type="rect",
        xref="paper",
        yref="paper",
        x0=x0,
        x1=x1,
        y0=header_bottom,
        y1=0.98,
        line=dict(color="#FFFFFF", width=1),
        fillcolor="rgba(0,0,0,0)",
        layer="below"
    )

    # =========================
    # TRACK NAME
    # =========================
    fig.add_annotation(
        x=x_center,
        y=header_top - usable_height * title_offset_ratio,
        xref="paper",
        yref="paper",
        text=f"<b>{track.name}</b>",
        showarrow=False,
        xanchor="center",
        font=dict(size=track_name_size, color=track_name_color),
        name="track_header_image"
    )

    # =========================
    # GRADIENT BAR
    # =========================
    cmap = cfg.colormap
    if not isinstance(cmap, dict):
        return

    gradients = cmap["resource"]["gradients"]

    # 🔥 posisi bar (bisa diturunin)
    bar_y_top = header_top - usable_height * bar_vertical_offset
    bar_height = usable_height * bar_height_ratio
    bar_y_bottom = bar_y_top - bar_height

    # 🔥 panjang bar (centered)
    total_width = (x1 - x0)
    bar_width = total_width * bar_width_ratio

    bar_x0 = x_center - bar_width / 2
    bar_x1 = x_center + bar_width / 2

    # 🔥 build image
    img = build_gradient_image(gradients, width=512, height=12)

    fig.add_layout_image(
        dict(
            source=img,
            xref="paper",
            yref="paper",
            x=bar_x0,
            y=bar_y_top,
            sizex=(bar_x1 - bar_x0),
            sizey=bar_height,
            xanchor="left",
            yanchor="top",
            sizing="stretch",
            layer="above"
        )
    )

    # =========================
    # SCALE TEXT
    # =========================
    zmin = cmap["resource"].get("minValue")
    zmax = cmap["resource"].get("maxValue")

    fig.add_annotation(
        x=bar_x0,
        y=bar_y_bottom - usable_height * 0.08,
        xref="paper",
        yref="paper",
        text=f"{zmin:g}",
        showarrow=False,
        xanchor="left",
        font=dict(size=10, color="#FFFFFF"),
        name="image_scale_min"
    )

    fig.add_annotation(
        x=bar_x1,
        y=bar_y_bottom - usable_height * 0.08,
        xref="paper",
        yref="paper",
        text=f"{zmax:g}",
        showarrow=False,
        xanchor="right",
        font=dict(size=10, color="#FFFFFF"),
        name="image_scale_max" 
    )