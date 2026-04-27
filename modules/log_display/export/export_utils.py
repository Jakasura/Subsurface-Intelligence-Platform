import io
import copy
import base64
import math
import copy
import streamlit as st

from modules.log_display.renderers.figure_builder import build_log_figure
from utils.state_manager import get_meta
from modules.well_info import extract_well_info
from datetime import datetime

def get_export_theme(theme="dark"):
    if theme == "light":
        return {
            "paper_bg": "white",
            "plot_bg": "white",

            # global
            "font_color": "black",

            # card
            "card_bg": "#f9fafb",
            "card_border": "#22d3ee",

            # 🔥 NEW (pisah jelas)
            "card_title_color": "#0151ff",   # biru
            "card_value_color": "#111827",   # hitam strong

            # header
            "line": "#111827",
            "line_s": "#000000",
            "title_color": "#111827",
            "subtitle_color": "#374151",
            "subtitle_color_footer":"#000000",

            "grid": "rgba(0,0,0,0.1)"
        }

    # DARK
    return {
        "paper_bg": "#050814",
        "plot_bg": "#050814",

        # global
        "font_color": "#e5e7eb",

        # card
        "card_bg": "#0b1220",
        "card_border": "#22d3ee",

        # 🔥 NEW
        "card_title_color": "#22d3ee",   # cyan
        "card_value_color": "#ffffff",   # putih

        # header
        "line": "#22d3ee",
        "line_s": "#FFFFFF",
        "title_color": "#f97316",
        "subtitle_color": "#9ca3af",
        "subtitle_color_footer":"#ffffff",

        "grid": "rgba(255,255,255,0.1)"
    }

def add_footer(
    fig,
    theme_cfg,
    show_page_number=False,
    page_number=1,
):
    """
    Footer export:
    - Confidential text
    - Optional page number (only full depth)
    - Divider line
    - Theme aware
    """

    # =========================
    # FOOTER POSITION
    # =========================
    footer_line_y = -0.065
    footer_text_y = -0.09
    footer_page_y = -0.09

    # =========================
    # DIVIDER LINE
    # =========================
    fig.add_shape(
        type="line",
        x0=0,
        x1=1,
        y0=footer_line_y,
        y1=footer_line_y,
        xref="paper",
        yref="paper",
        line=dict(
            color=theme_cfg["line_s"],
            width=2
        )
    )

    # =========================
    # CONFIDENTIAL TEXT (CENTER)
    # =========================
    fig.add_annotation(
        text="<b>Confidential - Prepared by Subsurface Intelligence Platform</b>",
        x=0.5,
        y=footer_text_y,
        xref="paper",
        yref="paper",
        showarrow=False,
        xanchor="center",
        yanchor="middle",
        font=dict(
            size=18,
            color=theme_cfg["subtitle_color_footer"]
        )
    )

    # =========================
    # PAGE NUMBER (RIGHT)
    # =========================
    if show_page_number:
        fig.add_annotation(
            text=f"<b>Page {page_number}</b>",
            x=1,
            y=footer_page_y,
            xref="paper",
            yref="paper",
            showarrow=False,
            xanchor="right",
            yanchor="middle",
            font=dict(
                size=16,
                color=theme_cfg["subtitle_color_footer"]
            )
        )

def add_info_cards(
    fig,
    well_name,
    company,
    field,
    theme_cfg,
    extra_cards=None,
    y_shift=0,
    row_gap=0.08,      # 🔹 jarak antar row (VERTIKAL)
    col_gap=0.25,      # 🔹 jarak antar card (HORIZONTAL)
    card_half_width=0.12
):

    # =========================
    # BASE POSITIONS (ROW 1)
    # =========================
    row1_y0 = 1.02 + y_shift
    row1_y1 = 1.08 + y_shift

    # =========================
    # ROW 2 POSITION (pakai row_gap)
    # =========================
    row2_y0 = row1_y0 - row_gap
    row2_y1 = row1_y1 - row_gap

    # =========================
    # X POSITIONS (pakai col_gap)
    # =========================
    center = 0.5

    x_positions_1 = [
        center - col_gap,
        center,
        center + col_gap
    ]

    # =========================
    # ROW 1 (DEFAULT CARDS)
    # =========================
    base_cards = [
        ("WELL NAME", well_name),
        ("COMPANY", company),
        ("FIELD", field),
    ]

    for (title, value), x in zip(base_cards, x_positions_1):

        fig.add_shape(
            type="rect",
            x0=x - 0.12,
            x1=x + 0.12,
            y0=row1_y0,
            y1=row1_y1,
            xref="paper",
            yref="paper",
            line=dict(color=theme_cfg["card_border"], width=1),
            fillcolor=theme_cfg["card_bg"]
        )

        fig.add_annotation(
            text=f"<span style='color:{theme_cfg['card_title_color']}'>{title}</span>",
            x=x,
            y=1.07 + y_shift,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(size=14),
            xanchor="center"
        )

        fig.add_annotation(
            text=f"<b>{value}</b>",
            x=x,
            y=1.05 + y_shift,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(size=16, color=theme_cfg["card_value_color"]),
            xanchor="center"
        )

    def get_x_positions(n, center=0.5, gap=0.25):
        if n == 1:
            return [center]
        elif n == 2:
            return [center - gap/2, center + gap/2]
        elif n == 3:
            return [center - gap, center, center + gap]

    # =========================
    # ROW 2 (EXTRA CARDS)
    # =========================
    if extra_cards:

        extra_cards = extra_cards[:3]

        x_positions_2 = get_x_positions(len(extra_cards), center=center, gap=col_gap)

        for (title, value), x in zip(extra_cards, x_positions_2):

            fig.add_shape(
                type="rect",
                x0=x - card_half_width,
                x1=x + card_half_width,
                y0=row2_y0,
                y1=row2_y1,
                xref="paper",
                yref="paper",
                line=dict(color=theme_cfg["card_border"], width=1),
                fillcolor=theme_cfg["card_bg"]
            )

            fig.add_annotation(
                text=f"<span style='color:{theme_cfg['card_title_color']}'>{title}</span>",
                x=x,
                y=row2_y1 - 0.010,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(size=13),
                xanchor="center"
            )

            fig.add_annotation(
                text=f"<b>{value}</b>",
                x=x,
                y=row2_y0 + 0.031,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(size=15, color=theme_cfg["card_value_color"]),
                xanchor="center"
            )

def prepare_export_figure(
    fig,
    well_info=None,
    logo_path=None,
    title="WELL LOG DISPLAY",
    theme="dark",
    extra_cards=None,
    show_page_number=False,   # NEW
    page_number=1             # NEW
):
    theme_cfg = get_export_theme(theme)
    fig_export = copy.deepcopy(fig)

    # =========================
    # 🔥 GET WELL INFO (fallback dari state)
    # =========================
    if well_info is None:
        las = get_meta("las")
        well_info = extract_well_info(las) if las else {}

    well_name = well_info.get("Well Name", "Unknown")
    field = well_info.get("Field", "Unknown")
    company = well_info.get("Company", "Unknown")

    # =========================
    # 🔥 HEADER TEXT
    # =========================
    title_text = f"<b>{title}</b>"

    BASE_HEADER = 250
    ROW_HEIGHT = 110

    has_extra = bool(extra_cards)
    extra_rows = 1 if has_extra else 0

    header_height = BASE_HEADER + (extra_rows * ROW_HEIGHT)

    # 🔥 INI KUNCI
    y_shift = extra_rows * 0.08   # geser semua elemen header ke atas
    add_info_cards(fig_export, well_name, company, field, theme_cfg, extra_cards=extra_cards, y_shift=y_shift)
    # =========================
    # 🔥 BASE LAYOUT
    # =========================
    fig_export.update_layout(
        font=dict(size=18, color=theme_cfg["font_color"]),
        paper_bgcolor=theme_cfg["paper_bg"],
        plot_bgcolor=theme_cfg["plot_bg"],
        margin=dict(
            l=120,
            r=80,
            t=header_height,   # space untuk header + logo
            b=190
        )
    )

    fig_export.update_layout(
        uirevision="fixed-header"
    )

    # =========================
    # 🔥 HEADER (TITLE)
    # =========================
    fig_export.add_annotation(
        text=f"<b style='color:{theme_cfg['title_color']}'>{title}</b>",
        x=0.5,
        y=1.129 + y_shift,
        xref="paper",
        yref="paper",
        showarrow=False,
        align="center",
        yanchor="top",
        font=dict(size=28)
    )

    # =========================
    # 🔥 DATE (KANAN ATAS)
    # =========================
    date_str = datetime.now().strftime("%d %b %Y | %H:%M")

    fig_export.add_annotation(
        text=f"Generated: {date_str}",
        x=1,
        y=1.13 + y_shift,
        xref="paper",
        yref="paper",
        showarrow=False,
        xanchor="right",
        yanchor="top",
        font=dict(size=14, color="gray")
    )

    def get_logo_style(
        y_shift,
        has_extra,
        base_y=1.13,             # 🔥 kontrol posisi default Y di sini
        logo_extra_offset=0.06,
        base_size=0.12,
        extra_scale=1.25,
        base_x=0.02,              # 🔥 kontrol posisi default X di sini
        extra_x_offset=0.02
    ):
        # Y
        y_default = base_y + y_shift
        y = y_default - logo_extra_offset if has_extra else y_default

        # SIZE
        size = base_size * extra_scale if has_extra else base_size

        # X
        x = base_x + extra_x_offset if has_extra else base_x

        return x, y, size

    has_extra = bool(extra_cards)

    logo_x, logo_y, logo_size = get_logo_style(
        y_shift=y_shift,
        has_extra=has_extra,
        logo_extra_offset=0.039,   # turun
        base_size=0.12,
        extra_scale=1.3,          # 🔥 bikin lebih besar
        base_x=0.02,
        extra_x_offset=0.0      # 🔥 geser kanan
    )

    if logo_path:
        try:
            with open(logo_path, "rb") as f:
                encoded = base64.b64encode(f.read()).decode()

            fig_export.add_layout_image(
                dict(
                    source=f"data:image/png;base64,{encoded}",
                    x=logo_x,
                    y=logo_y,
                    xref="paper",
                    yref="paper",
                    sizex=logo_size,
                    sizey=logo_size,
                    xanchor="left",
                    yanchor="top"
                )
            )

        except Exception as e:
            print(f"Logo error: {e}")

    # =========================
    # 🔥 DIVIDER LINE
    # =========================
    def get_divider_y(y_shift, has_extra, row_gap):
        row1_y0 = 1.02 + y_shift

        if has_extra:
            row2_y0 = row1_y0 - row_gap
            return row2_y0 - 0.02   # sedikit jarak di bawah card
        else:
            return row1_y0 - 0.02

    has_extra = bool(extra_cards)

    divider_y = get_divider_y(
        y_shift=y_shift,
        has_extra=has_extra,
        row_gap=0.08   # samakan dengan add_info_cards
    )

    fig_export.add_shape(
        type="line",
        x0=0, x1=1,
        y0=divider_y,
        y1=divider_y,
        xref="paper",
        yref="paper",
        line=dict(color=theme_cfg["line"], width=2)
    )

    # =========================
    # AXIS STYLE
    # =========================
    fig_export.update_xaxes(
        tickfont=dict(size=20, color=theme_cfg["font_color"]),
        title_font=dict(size=22, color=theme_cfg["font_color"]),
        showgrid=True,
        gridcolor=theme_cfg["grid"],
        linecolor=theme_cfg["font_color"],
        zerolinecolor=theme_cfg["grid"]
    )

    fig_export.update_yaxes(
        tickfont=dict(size=20, color=theme_cfg["font_color"]),
        title_font=dict(size=22, color=theme_cfg["font_color"]),
        title_standoff=23,
        showgrid=True,
        gridcolor=theme_cfg["grid"],
        linecolor=theme_cfg["font_color"],
        zerolinecolor=theme_cfg["grid"]
    )

    fig_export.update_layout(
        yaxis=dict(domain=[0, 0.82]),   # plot area ONLY
    )

    # =========================
    # SCALE EXISTING ANNOTATIONS (track header dll)
    # =========================
    for ann in fig_export.layout.annotations:
        name = getattr(ann, "name", "")

        # ❌ jangan scale header global
        if name in ["track_header_curve", "track_header_lith_calc",
                    "track_header_lith_man", "track_header_image",
                    "track_header_triple_combo"
                    ]:
            continue

        if ann.font and ann.font.size:
            ann.font.size = int(ann.font.size * 1.5)

    # =========================
    # SCALE ONLY TRACK HEADER LITHOLOGY
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "track_header_lith_calc":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.1)

    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "track_header_lith_man":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.1)

    # =========================
    # SCALE LEGEND TITLE LITHOLOGY
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "legend_title_size_lith_calc":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.8)

    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "legend_title_size_lith_man":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.8)

    # =========================
    # SCALE TRACK HEADER CURVE
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "track_header_curve":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.1)

    # =========================
    # SCALE CURVE TITLE
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "curve_title":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.4)

    # =========================
    # SCALE CURVE SCALE TEXT
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "curve_scale":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.3)

    # =========================
    # SCALE TRACK HEADER IMAGE
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "track_header_image":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.1)

    # =========================
    # SCALE IMAGE SCALE TEXT
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") in ["image_scale_min", "image_scale_max"]:
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.4)

    # =========================
    # FORCE HEADER COLOR OVERRIDE
    # =========================
    # shapes (border header, dll)
    for shape in fig_export.layout.shapes:
        if shape.line:
            shape.line.color = theme_cfg["font_color"]

    # =========================
    # SCALE TRACK HEADER TRIPLE COMBO
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "track_header_triple_combo":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.6)

    # =========================
    # SCALE TRIPLE COMBO TITLE
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "triple_combo_title":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.4)

    # =========================
    # SCALE TRIPLE COMBO SCALE TEXT
    # =========================
    for ann in fig_export.layout.annotations:
        if getattr(ann, "name", "") == "triple_combo_scale":
            if ann.font and ann.font.size:
                ann.font.size = int(ann.font.size * 1.3)

    # =========================
    # FORCE HEADER COLOR (SELECTIVE)
    # =========================
    for ann in fig_export.layout.annotations:
        name = getattr(ann, "name", "")

        # ❌ SKIP curve-related (harus tetap warna curve)
        if name in ["curve_title", "curve_scale", "triple_combo_title", "triple_combo_scale"]:
            continue

        # ✅ sisanya ikut theme
        if ann.font:
            ann.font.color = theme_cfg["font_color"]

    # =========================
    # 🔥 TRACK SEPARATOR (CENTER BETWEEN TRACKS)
    # =========================
    domains = []

    # collect semua domain xaxis
    for axis_name in fig_export.layout:
        if not axis_name.startswith("xaxis"):
            continue

        axis = fig_export.layout[axis_name]
        dom = getattr(axis, "domain", None)

        if dom:
            domains.append(tuple(dom))

    # sort dari kiri ke kanan
    domains = sorted(domains, key=lambda x: x[0])

    # remove duplicate domain (penting untuk shared axes)
    unique_domains = []
    for d in domains:
        if d not in unique_domains:
            unique_domains.append(d)

    # buat separator di tengah gap antar domain
    for i in range(len(unique_domains) - 1):
        left_dom = unique_domains[i]
        right_dom = unique_domains[i + 1]

        gap_mid = (left_dom[1] + right_dom[0]) / 2

        fig_export.add_shape(
            type="line",
            x0=gap_mid,
            x1=gap_mid,
            y0=0.0,
            y1=0.98,  # stop sebelum header
            xref="paper",
            yref="paper",
            line=dict(
                color=theme_cfg["line_s"],
                width=1,
            ),
            layer="above"
        )

    add_footer(
        fig_export,
        theme_cfg=theme_cfg,
        show_page_number=show_page_number,
        page_number=page_number
    )

    return fig_export



def export_figure(
    fig=None,
    config=None,
    df=None,
    format="png",
    width=3200,
    height=2000,
    scale=2,
    theme="dark",
    full_depth=False,
    chunk_size=500,
    extra_cards=None,
    pdf_mode="multi"   # 🔥 NEW → default tetap lama
):
    """
    Export figure ke bytes (PNG / PDF)
    """
    try:
        # =====================================================
        # 🔥 FULL DEPTH MODE (PNG → MULTIPLE IMAGES)
        # =====================================================
        if full_depth and format == "png" and config is not None and df is not None:

            full_min = float(config.full_depth_min)
            full_max = float(config.full_depth_max)

            total_range = full_max - full_min
            n_chunks = math.ceil(total_range / chunk_size)

            images = []

            for i in range(n_chunks):
                cfg = copy.deepcopy(config)

                cfg.window_enabled = True
                cfg.window_top = full_min + i * chunk_size
                cfg.window_size = chunk_size

                fig_chunk = build_log_figure(cfg, df)

                fig_export = prepare_export_figure(
                    fig_chunk,
                    well_info=get_meta("well_info", {}),
                    logo_path="assets/petrophysics_logo.png",
                    title="SUBSURFACE INTELLIGENCE PLATFORM",
                    theme=theme,
                    extra_cards=extra_cards,
                    show_page_number=True,
                    page_number=i + 1
                )

                buf = io.BytesIO()
                fig_export.write_image(
                    buf,
                    format="png",
                    width=width,
                    height=height,
                    scale=scale
                )

                images.append(buf.getvalue())

            return images  # list of PNG


        # =====================================================
        # 🔥 FULL DEPTH MODE (PDF → SINGLE LONG PAGE)
        # =====================================================
        if full_depth and format == "pdf" and config is not None and df is not None:

            full_min = float(config.full_depth_min)
            full_max = float(config.full_depth_max)

            total_range = full_max - full_min
            n_chunks = math.ceil(total_range / chunk_size)

            # ============================================
            # MODE 1 → MULTI PDF (EXISTING)
            # ============================================
            if pdf_mode == "multi":
                pdf_pages = []
                for i in range(n_chunks):
                    cfg = copy.deepcopy(config)

                    cfg.window_enabled = True
                    cfg.window_top = full_min + i * chunk_size
                    cfg.window_size = chunk_size

                    fig_chunk = build_log_figure(cfg, df)

                    fig_export = prepare_export_figure(
                        fig_chunk,
                        well_info=get_meta("well_info", {}),
                        logo_path="assets/petrophysics_logo.png",
                        title="SUBSURFACE INTELLIGENCE PLATFORM",
                        theme=theme,
                        extra_cards=extra_cards,
                        show_page_number=True,
                        page_number=i + 1
                    )

                    buf = io.BytesIO()
                    fig_export.write_image(buf, format="pdf", width=width, height=2000, scale=scale)

                    pdf_pages.append(buf.getvalue())

                return pdf_pages

            # ============================================
            # MODE 2 → SINGLE PDF (PAGE BREAK)
            # ============================================
            elif pdf_mode == "single":

                from PIL import Image

                pil_images = []

                for i in range(n_chunks):
                    cfg = copy.deepcopy(config)

                    cfg.window_enabled = True
                    cfg.window_top = full_min + i * chunk_size
                    cfg.window_size = chunk_size

                    fig_chunk = build_log_figure(cfg, df)

                    fig_export = prepare_export_figure(
                        fig_chunk,
                        well_info=get_meta("well_info", {}),
                        logo_path="assets/petrophysics_logo.png",
                        title="SUBSURFACE INTELLIGENCE PLATFORM",
                        theme=theme,
                        extra_cards=extra_cards,
                        show_page_number=True,
                        page_number=i + 1
                    )

                    # Export ke PNG buffer
                    img_buf = io.BytesIO()
                    fig_export.write_image(
                        img_buf,
                        format="png",
                        width=width,
                        height=height,
                        scale=scale
                    )

                    img_buf.seek(0)

                    # Convert ke PIL
                    img = Image.open(img_buf).convert("RGB")
                    pil_images.append(img)

                # Gabung jadi single multipage PDF
                pdf_buf = io.BytesIO()

                if pil_images:
                    pil_images[0].save(
                        pdf_buf,
                        format="PDF",
                        save_all=True,
                        append_images=pil_images[1:]
                    )

                return pdf_buf.getvalue()

        if full_depth and format == "svg" and config is not None and df is not None:

            full_min = float(config.full_depth_min)
            full_max = float(config.full_depth_max)

            total_range = full_max - full_min
            n_chunks = math.ceil(total_range / chunk_size)

            images = []

            for i in range(n_chunks):
                cfg = copy.deepcopy(config)

                cfg.window_enabled = True
                cfg.window_top = full_min + i * chunk_size
                cfg.window_size = chunk_size

                fig_chunk = build_log_figure(cfg, df)

                fig_export = prepare_export_figure(
                    fig_chunk,
                    well_info=get_meta("well_info", {}),
                    logo_path="assets/petrophysics_logo.png",
                    title="SUBSURFACE INTELLIGENCE PLATFORM",
                    theme=theme,
                    extra_cards=extra_cards,
                    show_page_number=True,
                    page_number=i + 1
                )

                buf = io.BytesIO()
                fig_export.write_image(
                    buf,
                    format="svg",
                    width=width,
                    height=height,
                    scale=scale
                )

                images.append(buf.getvalue())

            return images  # list of svg

        # =====================================================
        # 🔥 NORMAL EXPORT (SAME AS DISPLAY)
        # =====================================================
        if fig is not None:

            fig_export = prepare_export_figure(
                fig,
                well_info=get_meta("well_info", {}),
                logo_path="assets/petrophysics_logo.png",
                title="SUBSURFACE INTELLIGENCE PLATFORM",
                theme=theme,
                extra_cards=extra_cards,
                show_page_number=True,
                page_number=1
            )

            buf = io.BytesIO()
            fig_export.write_image(
                buf,
                format=format,
                width=width,
                height=height,
                scale=scale
            )

            return buf.getvalue()


        # =====================================================
        # ❌ FALLBACK (TIDAK ADA DATA)
        # =====================================================
        return None

    except Exception as e:
        st.exception(e)
        return None
