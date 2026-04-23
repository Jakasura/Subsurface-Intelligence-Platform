import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
import re
import pandas as pd
import io
from datetime import datetime
from modules.well_info import extract_well_info

from utils.lithology_module import (
lithology_editor_png,
lithology_editor_pattern,
plot_lithology_legend,
plot_lithology_track_png,
plot_lithology_track_pattern,
add_lithology_header_png
)

# =========================
# Helper Functions
# =========================
def safe_key(s):
    return re.sub(r'\W+', '_', str(s))

def style_symbol(style):
    return {"solid": "────", "dash": "- - -", "dot": "· · ·"}.get(style, "────")

def hex_to_rgba(hex_color, alpha=0.2):
    """Convert hex color to rgba string with alpha"""
    hex_color = hex_color.lstrip('#')
    r, g, b = int(hex_color[:2],16), int(hex_color[2:4],16), int(hex_color[4:6],16)
    return f"rgba({r},{g},{b},{alpha})"

def header_line(style="solid", width=22):
    symbol_map = {"solid": "─", "dash": "-", "dot": "."}
    return symbol_map.get(style, "─") * width

def make_curve_header_html(curve_name, unit, xmin, xmax, color="#000000", style="solid", reverse=False):
    """Create HTML for curve header with scale"""
    symbol_map = {"solid": "─", "dash": "-", "dot": "."}
    scale_line = symbol_map.get(style, "─") * 18
    scale_text = f"{xmax:g} {scale_line} {xmin:g}" if reverse else f"{xmin:g} {scale_line} {xmax:g}"
    return f"<span style='color:{color}'><b>{curve_name} ({unit})</b><br>{scale_text}</span>"

def generate_log_ticks_fixed(xmin, xmax):
    major = []
    minor = []
    xmin = float(xmin)
    xmax = float(xmax)
    pmin = int(np.floor(np.log10(xmin)))
    pmax = int(np.ceil(np.log10(xmax)))

    for p in range(pmin, pmax):
        decade_start = 10**p
        for i in range(1, 11):
            val = decade_start * i
            if xmin <= val <= xmax:
                if i == 1:
                    major.append(val)
                else:
                    minor.append(val)

    # tambahkan xmax jika belum masuk
    if xmax not in major and xmax not in minor:
        major.append(xmax)

    return major, minor

def add_gradient_shading(
    fig,
    depth,
    curve,
    x_min,
    x_max,
    baseline,
    colorscale,
    row,
    col,
    showscale=False
):
    depth = np.array(depth)
    curve = np.array(curve)
    nx = 200
    x = np.linspace(x_min, x_max, nx)
    z = np.full((len(depth), nx), np.nan)
    for i in range(len(depth)):
        val = curve[i]
        if np.isnan(val):
            continue
        if val >= baseline:
            mask = (x >= baseline) & (x <= val)
            z[i, mask] = x[mask] - baseline
        else:
            mask = (x <= baseline) & (x >= val)
            z[i, mask] = baseline - x[mask]
    zmax = np.nanmax(z)
    fig.add_trace(
        go.Heatmap(
            x=x,
            y=depth,
            z=z,
            colorscale=colorscale,
            zmin=0,
            zmax=zmax,
            showscale=showscale,
            hoverinfo="skip"
        ),
        row=row,
        col=col
    )

ALL_COLORSCALES = [

    "Viridis",
    "Rainbow",
    "Jet",
    "Turbo",

    "Plasma",
    "Inferno",
    "Magma",
    "Cividis",

    "Portland",
    "Electric",
    "Hot",
    "Blackbody",

    "Earth",
    "Picnic",
    "RdYlBu",
    "Spectral",

    "Greys",
    "YlGnBu",
    "Blues",
    "Reds"

]

# ============================================
# PATTERN HELPER
# ============================================
def get_pattern(shape_name):
    mapping = {
        "Solid": "",
        "Dots": ".",
        "Horizontal Lines": "-",
        "Vertical Lines": "|",
        "Cross": "+",
        "Diagonal /": "/",
        "Diagonal \\": "\\",
        "X Cross":"x",
    }
    return mapping.get(shape_name, "")

# =========================
# Main Function
# =========================
def render_log_display(df, las=None):
    depth_min = float(df.index.min())
    depth_max = float(df.index.max())

    n_tracks = st.slider("Number of Tracks", 1, 6, 1)

    # =========================
    # Depth Control
    # =========================
    with st.expander("Depth Control", expanded=True):
        auto_depth = st.checkbox("Auto Depth Range", True)
        reverse_depth = st.checkbox("Reverse Y-axis (Depth)", True)

        if auto_depth:
            top_depth, bottom_depth = depth_min, depth_max
        else:
            top_depth = st.number_input("Top Depth", value=depth_min)
            bottom_depth = st.number_input("Bottom Depth", value=depth_max)

    plot_df = df.loc[top_depth:bottom_depth]
    depth_range = abs(bottom_depth - top_depth)

    if plot_df.empty:
        st.warning("No valid data in the selected depth range.")
        return

    # =========================
    # LITHOLOGY HEADER HEIGHT FIX
    # =========================
    max_lith_count = 0

    for t in range(n_tracks):
        if st.session_state.get(f"track_type_{t}") == "Lithology Track":
            lith_data = st.session_state.get("lithology_data", [])
            used_lith = set()
            for zone in lith_data:
                for lith in zone.get("lith", {}).keys():
                    used_lith.add(lith)
            max_lith_count = max(max_lith_count, len(used_lith))

    # hitung jumlah row lithology
    lith_rows = (max_lith_count + 3) // 4  # max 4 per row

    # =========================
    # Track Header Setup
    # =========================
    # n_header_lines_per_track = [1 + len(st.session_state.get(f"curves_{t}", [])) for t in range(n_tracks)]
    # max_header_lines = max(n_header_lines_per_track)

    max_header_lines = 0
    max_lith_rows = 0

    for t in range(n_tracks):

        # ===== CURVE HEADER =====
        if st.session_state.get(f"track_type_{t}") == "Curve Track":
            curve_count = len(st.session_state.get(f"curves_{t}", []))
            header_lines = 1 + curve_count
            max_header_lines = max(max_header_lines, header_lines)

        # ===== LITH HEADER =====
        if st.session_state.get(f"track_type_{t}") == "Lithology Track":
            lith_data = st.session_state.get("lithology_data", [])
            used_lith = set()

            for zone in lith_data:
                for lith in zone.get("lith", {}).keys():
                    used_lith.add(lith)

            lith_count = len(used_lith)

            # misal max 4 per row
            lith_rows = (lith_count + 3) // 4
            max_lith_rows = max(max_lith_rows, lith_rows)

    # HEADER_LINE_HEIGHT = 26
    # HEADER_PADDING = 8

    # LITH_ROW_HEIGHT = 60  # sesuai STEP_Y kamu

    # header_height_px = (
        # HEADER_PADDING
        # + max_header_lines * HEADER_LINE_HEIGHT
        # + lith_rows * LITH_ROW_HEIGHT
    # )
    
    HEADER_LINE_HEIGHT = 26
    HEADER_PADDING = 8
    LITH_ROW_HEIGHT = 60

    header_height_px = (
        HEADER_PADDING
        + max_header_lines * HEADER_LINE_HEIGHT
        + max_lith_rows * LITH_ROW_HEIGHT
    )
    
    fig_height = int(depth_range * 0.15)
    header_ratio = max(0.12, min(header_height_px / fig_height, 0.35))
    header_ratio = min(header_ratio, 0.35)


    # =========================
    # CREATE SUBPLOTS  ✅ FIXED
    # =========================
    horizontal_spacing = max(0.05, 0.05 - n_tracks*0.01)
    global_ratio = 0.10
    track_header_ratio = 0.15
    track_ratio = 1 - global_ratio - track_header_ratio

    fig = make_subplots(
        rows=3,
        cols=n_tracks,
        shared_yaxes=True,
        vertical_spacing=0.02,
        horizontal_spacing=horizontal_spacing,
        row_heights=[
            global_ratio,
            track_header_ratio,
            track_ratio
        ],
        specs=[
            # ROW 1 → GLOBAL HEADER (FULL WIDTH)
            [{"colspan": n_tracks, "type": "xy"}] + [None]*(n_tracks-1),

            # ROW 2 → HEADER PER TRACK
            [{"type":"xy"} for _ in range(n_tracks)],

            # ROW 3 → TRACK PLOT
            [{"type":"xy"} for _ in range(n_tracks)]
        ]
    )
    
    # ROW 1 (global header)
    fig.update_xaxes(showticklabels=False, row=1, col=1)
    fig.update_yaxes(showticklabels=False, row=1, col=1)

    # ROW 2 (track header row)
    for t in range(n_tracks):
        fig.update_xaxes(visible=False, row=2, col=t+1)
        fig.update_yaxes(visible=False, row=2, col=t+1)
    
    fig.update_layout(
        margin=dict(
            l=100,
            r=80,
            t=40,
            b=40
        )
    )
    
    # =========================
    # HEADER AXIS CONFIG ✅ FIX
    # =========================
    for t in range(n_tracks):
        fig.update_xaxes(
            showgrid=False,
            ticks="",
            showticklabels=False,
            fixedrange=True,
            row=2,
            col=t+1
        )

    # =========================
    # MAIN AXIS CONFIG ✅ FIX
    # =========================
    for t in range(n_tracks):
        scale_type = st.session_state.get(f"scale_{t}", "Linear")
        fig.update_xaxes(
            type="log" if scale_type=="Log" else "linear",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.25)",
            minor=dict(
                showgrid=True,
                gridcolor="rgba(255,255,255,0.15)"
            ) if scale_type=="Log" else None,
            fixedrange=False,
            row=3,
            col=t+1
        )
        


    with st.expander("🧾 Header Settings", expanded=True):
        export_display = "LOG DISPLAY"  # default value

        st.markdown("### 🧾 Header Settings")
        well_info = extract_well_info(las)

        c1, c2, c3, c4, c5, c6 = st.columns(6)

        with c1:
            export_company = st.text_input("Company", well_info.get("Company", "PERTAMINA"), key="log_header_company")
        with c2:
            export_field = st.text_input("Field", well_info.get("Field", "JAKASURA"), key="log_header_field")
        with c3:
            export_well = st.text_input("Well Name", well_info.get("Well Name", "JKS-01"), key="log_header_well")
        with c4:
            export_date = st.text_input("Date", datetime.today().strftime("%d-%b-%Y"), key="log_header_date")
        with c5:
            export_display = st.text_input("Display", export_display, key="log_header_display")
        with c6:
            header_theme = st.selectbox("Theme", ["Light", "Dark"], key="log_header_theme")

    # =========================
    # THEME COLOR SYSTEM
    # =========================

    if header_theme == "Light":

        paper_bg = "#ffffff"
        plot_bg = "#ffffff"

        grid_color_major = "rgba(0,0,0,0.25)"
        grid_color_minor = "rgba(0,0,0,0.12)"

        axis_color = "#000000"
        font_color = "#000000"

    else:

        paper_bg = "#000000"
        plot_bg = "#000000"

        grid_color_major = "rgba(255,255,255,0.25)"
        grid_color_minor = "rgba(255,255,255,0.12)"

        axis_color = "#ffffff"
        font_color = "#ffffff"
    theme = header_theme.lower()
    
    # =========================
    # HEADER THEME (Manual Select)
    # =========================
    header_color = "black" if header_theme == "Light" else "white"
    header_bg = "white" if header_theme == "Light" else "black"
    fig.update_layout(

        paper_bgcolor=paper_bg,
        plot_bgcolor=plot_bg,

        font=dict(
            color=font_color
        )

    )

    fig.add_annotation(
        text=(
            f"<b>{export_display}</b><br><br>"
            f"Company   : {export_company}<br>"
            f"Field     : {export_field}<br>"
            f"Well Name : {export_well}<br>"
            f"Date      : {export_date}"
        ),
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.979,
        showarrow=False,
        xanchor="center",
        yanchor="top",
        font=dict(size=18, family="Times New Roman", color=header_color)
    )

    fig.add_shape(
        type="line",
        xref="paper", yref="paper",
        x0=0, x1=1,
        y0=0.99, y1=0.99,
        line=dict(color=header_color, width=2)
    )

    fig.add_shape(
        type="line",
        xref="paper", yref="paper",
        x0=0, x1=1,
        y0=0.86, y1=0.86,
        line=dict(color=header_color, width=2)
    )

    # =========================
    # Loop Tracks
    # =========================
    for t in range(n_tracks):
        # ✅ DEFINE DI SINI
        track_xmin = []
        track_xmax = []
        with st.expander(f"Track {t+1}", expanded=True):
            
            # ==========================================
            # TRACK TYPE SELECTOR (LEVEL TRACK)
            # ==========================================

            track_type = st.selectbox(
                "Track Type",
                ["Curve Track", "Lithology Track"],
                key=f"track_type_{t}"
            )


            # default berdasarkan theme
            default_track_color = "#000000" if theme == "light" else "#ffffff"

            # ambil dari session_state
            track_color_key = f"track_name_color_{t}"

            # override otomatis jika belum ada atau masih default lama
            if track_color_key not in st.session_state:
                st.session_state[track_color_key] = default_track_color

            # Track Name
            track_name = st.text_input("Track Name", value=f"Track {t+1}", key=f"track_name_{t}")
            col_a, col_b = st.columns(2)
            with col_a:
                track_name_color = st.color_picker("Track Name Color", key=f"track_name_color_{t}")
            with col_b:
                track_name_size = st.slider("Track Name Size", 10, 24, 16, key=f"track_name_size_{t}")

            track_header_lines = [
                f"<span style='color:{track_name_color}; font-size:{track_name_size}px; font-weight:bold'>{track_name}</span>"
            ]

            # # ====================================
            # # ✅ NEW — TRACK TYPE CHECKBOX
            # # ====================================

            # col1, col2 = st.columns(2)

            # with col1:
                # enable_curve_track = st.checkbox(
                    # "Enable Curve Track",
                    # value=True,
                    # key=f"enable_curve_{t}"
                # )

            # with col2:
                # enable_lith_track = st.checkbox(
                    # "Enable Lithology Track",
                    # value=False,
                    # key=f"enable_lith_{t}"
                # )

            # Track header lines
            # track_header_lines = [
                # f"<span style='color:{track_name_color}; font-size:{track_name_size}px; font-weight:bold'>{track_name}</span>"
            # ]

            if track_type == "Curve Track":
                curves = st.multiselect("Select Curves", plot_df.columns, default=plot_df.columns.tolist()[:1], key=f"curves_{t}")
                scale_type = st.selectbox("Scale Type", ["Linear", "Log"], key=f"scale_{t}")


                for c in curves:
                    if plot_df[c].isna().all(): continue

                    # Curve unit from LAS
                    unit = ""
                    if las is not None and c in las.curves:
                        curve_obj = las.curves[c]
                        unit = getattr(curve_obj, "unit", "") or getattr(curve_obj, "UOM", "") or getattr(curve_obj, "UNIT", "")

                    data_min, data_max = float(plot_df[c].min()), float(plot_df[c].max())
                    # X min/max inputs
                    if scale_type == "Linear":
                        c1, c2 = st.columns(2)
                        with c1: xmin = st.number_input(f"X Min ({c})", value=data_min, key=f"xmin_{t}_{safe_key(c)}")
                        with c2: xmax = st.number_input(f"X Max ({c})", value=data_max, key=f"xmax_{t}_{safe_key(c)}")
                    else:
                        c1, c2 = st.columns(2)
                        with c1: xmin = st.number_input(f"Log Min ({c})", value=max(data_min,1e-6), min_value=1e-6, format="%.4f", key=f"logmin_{t}_{safe_key(c)}")
                        with c2: xmax = st.number_input(f"Log Max ({c})", value=max(data_max,data_min*1.01), min_value=xmin*1.01, format="%.1f", key=f"logmax_{t}_{safe_key(c)}")

                    track_xmin.append(xmin)
                    track_xmax.append(xmax)


                    reverse_axis = st.checkbox("Reverse X-axis", False, key=f"rev_{t}_{safe_key(c)}")

                    # ✅ FIX — LETAKKAN DI SINI
                    padding = (xmax - xmin) * 0.04


                    # Line/Points/Label settings
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        show_line = st.checkbox("Line", True, key=f"line_{t}_{safe_key(c)}")
                        line_style = st.selectbox("Style", ["solid","dash","dot"], key=f"ls_{t}_{safe_key(c)}")
                        line_color = st.color_picker("Color","#f97316", key=f"lc_{t}_{safe_key(c)}")
                        line_width = st.slider("Width",1,6,2,key=f"lw_{t}_{safe_key(c)}")
                    with col2:
                        show_point = st.checkbox("Points",False,key=f"pt_{t}_{safe_key(c)}")
                        marker_shape = st.selectbox("Shape", ["circle","square","triangle-up","diamond"], key=f"ms_{t}_{safe_key(c)}")
                        marker_color = st.color_picker("Color","#22d3ee", key=f"mc_{t}_{safe_key(c)}")
                        marker_size = st.slider("Size",4,12,6,key=f"mz_{t}_{safe_key(c)}")
                    with col3:
                        show_label = st.checkbox("Label", False, key=f"lb_{t}_{safe_key(c)}")
                        label_position = st.selectbox("Pos", ["left","center","right"], index=2, key=f"lbpos_{t}_{safe_key(c)}")
                        label_size = st.slider("Size",8,30,12,key=f"lbs_{t}_{safe_key(c)}")
                        label_precision = st.number_input("Precision",0,6,2,key=f"lbprec_{t}_{safe_key(c)}")
                        label_color = st.color_picker("Color","#e5e7eb", key=f"lbc_{t}_{safe_key(c)}")
                        label_step = st.number_input("Step", value=50.0, key=f"lbp_{t}_{safe_key(c)}")

                    # ===============================
                    # Track header HTML
                    # ===============================
                    if unit:
                        track_header_lines.append(make_curve_header_html(c, unit, xmin, xmax, line_color, line_style, reverse_axis))
                    else:
                        track_header_lines.append(f"<span style='color:{line_color}'>{style_symbol(line_style)} {c}</span>")

                    # ===============================
                    # Plot curve — FIX REVERSE PER CURVE
                    # ===============================
                    x_data = plot_df[c].copy()
                    if scale_type == "Log":
                        x_data = x_data[x_data > 0]
                    y_data = plot_df.loc[x_data.index].index

                    # ============================================
                    # APPLY REVERSE PER CURVE (INI KUNCINYA)
                    # ============================================
                    track_min = xmin
                    track_max = xmax


                    if reverse_axis:
                        x_plot = track_max - (x_data - track_min)
                    else:
                        x_plot = x_data.copy()

                    # do NOT normalize for log axis
                    x_data = plot_df[c].copy()
                    if scale_type == "Log":
                        x_data = x_data[x_data > 0]

                    # Labels
                    text_vals, text_pos = None, None
                    if show_label:
                        step = max(1,int(label_step))
                        text_vals = [f"{v:.{label_precision}f}" if i%step==0 else "" for i,v in enumerate(x_data)]
                        text_pos = {"left":"middle left","center":"middle center","right":"middle right"}[label_position]

                    mode="lines" if show_line else ""
                    if show_point: mode="markers" if mode=="" else mode+"+markers"
                    if show_label: mode+="+text"

                    fig.add_trace(go.Scatter(
                        x=x_plot, y=y_data, name=c, mode=mode, text=text_vals, textposition=text_pos,
                        textfont=dict(size=label_size,color=label_color), showlegend=False,hovertemplate=
                        "<b>%{fullData.name}</b><br>" +
                        "Depth: %{y}<br>" +
                        "Value: %{x}<extra></extra>",
                        line=dict(color=line_color,dash=line_style,width=line_width),
                        marker=dict(size=marker_size,symbol=marker_shape,color=marker_color)
                    ), row=3,col=t+1)

                    # x-axis setup for header row
                    fig.update_xaxes(type="log" if scale_type=="Log" else "linear", showgrid=True, gridcolor="rgba(255,255,255,0.25)",
                                     minor=dict(showgrid=True,gridcolor="rgba(255,255,255,0.15)") if scale_type=="Log" else None,
                                     row=2,col=t+1, fixedrange=False)


            # ====================================
            # ✅ LITHOLOGY TRACK WITH PNG
            # ====================================
            # elif track_type == "Lithology Track":

                # lith_data = lithology_editor_png()
                # pattern_images = {

                    # "SAND":"patterns/sand.png",
                    # "LIME":"patterns/lime.png",
                    # "SHALE":"patterns/shale.png",
                    # "COAL":"patterns/coal.png",
                    # "DOLO": "patterns/dolo.png",
            # "SILT": "patterns/silt.png",
                    # "CLAY": "patterns/clay.png",
                    # "GRAV": "patterns/grav.png",
                    # "MUD": "patterns/mud.png",
                    # "BAS": "patterns/bas.png",
                    # "CHERT": "patterns/chert.png",
                    # "SANDYSH": "patterns/sandysh.png",
                    # "LIMYSH": "patterns/limysh.png",
                    # "MARL": "patterns/marl.png",
                    # "FOSSIL": "patterns/fossil.png",
                    # "TILL": "patterns/till.png",
                    # "GYP": "patterns/gyp.png",
                    # "ANHY": "patterns/anhy.png",
                    # "SILTCLAY": "patterns/siltclay.png",
                    # "SANDLIME": "patterns/sandlime.png"
                # }
                # plot_lithology_track_png(
                    # fig,
                    # lith_data,
                    # pattern_images,
                    # track_col=t+1,
                    # track_row=3,
                    # total_tracks=n_tracks
                # )

                # fig.update_xaxes(
                    # type="linear",
                    # range=[0,100],
                    # autorange=False,
                    # fixedrange=True,
                    # row=3,
                    # col=t+1
                # )
                # track_header_lines.append("LITHOLOGY")


            # ===============================
            # ✅ LITHOLOGY TRACK WITHOUT PNG
            # ===============================
            # elif track_type=="Lithology Track":
                # lith_data = lithology_editor_pattern()
                # plot_lithology_track_pattern(fig, lith_data, t+1, 2, n_tracks)
                # fig.update_xaxes(type="linear", range=[0,100], autorange=False, fixedrange=True, row=3, col=t+1)
                # fig.update_yaxes(autorange="reversed", row=3, col=t+1)
                # track_header_lines.append("LITHOLOGY")



            elif track_type=="Lithology Track":

                lith_data = lithology_editor_pattern()

                # ============================
                # PLOT TRACK (ROW 3)
                # ============================
                axis_color = "black" if theme == "light" else "white"

                fig.update_xaxes(
                    type="linear",
                    range=[0,100],
                    autorange=False,
                    fixedrange=False,
                    
                    showgrid=True,
                    gridcolor=grid_color_major,

                    zeroline=True,
                    zerolinecolor=grid_color_major,

                    linecolor=axis_color,
                    tickfont=dict(color=axis_color),

                    minor=dict(
                        showgrid=True,
                        gridcolor=grid_color_minor
                    ),

                    title_font=dict(color=axis_color),
                    color=axis_color,

                    row=3,
                    col=t+1
                )

                fig.update_yaxes(
                    autorange="reversed",
                    fixedrange=False,
                    
                    showgrid=True,
                    gridcolor=grid_color_major,

                    zerolinecolor=grid_color_major,

                    linecolor=axis_color,
                    tickfont=dict(color=axis_color),
                    
                    row=3,
                    col=t+1
                )

                # PLOT setelah axis fix
                plot_lithology_track_pattern(
                    fig,
                    lith_data,
                    t+1,
                    3,
                    n_tracks,
                    theme=theme   # ← INI FIX NYA
                )


                # ============================
                # HEADER (ROW 2)
                # ============================

                pattern_images = {
                    "SAND":"patterns/sand.png",
                    "LIME":"patterns/lime.png",
                    "SHALE":"patterns/shale.png",
                    "COAL":"patterns/coal.png",
                    "DOLO":"patterns/dolo.png",
                    "SILT":"patterns/silt.png",
                    "CLAY":"patterns/clay.png",
                    "GRAV":"patterns/grav.png",
                    "MUD":"patterns/mud.png",
                    "BAS":"patterns/bas.png",
                    "CHERT":"patterns/chert.png",
                    "SANDYSH":"patterns/sandysh.png",
                    "LIMYSH":"patterns/limysh.png",
                    "MARL":"patterns/marl.png",
                    "FOSSIL":"patterns/fossil.png",
                    "TILL":"patterns/till.png",
                    "GYP":"patterns/gyp.png",
                    "ANHY":"patterns/anhy.png",
                    "SILTCLAY":"patterns/siltclay.png",
                    "SANDLIME":"patterns/sandlime.png"
                }

                add_lithology_header_png(fig, lith_data, pattern_images, t+1, 2, n_tracks, theme=theme)
                
            # =========================
            # HEADER FINAL RENDER — TRUE FINAL FIX
            # =========================
            if track_type == "Curve Track" and len(track_xmin) > 0:

                xmin_final = min(track_xmin)
                xmax_final = max(track_xmax)
                range_final = [xmin_final, xmax_final]

                # =========================
                # FINAL TRACK AXIS SETTING ✅ FIX
                # =========================
                if scale_type == "Log":

                    xmin_safe = max(float(xmin_final), 1e-6)
                    xmax_safe = max(float(xmax_final), xmin_safe * 1.01)
                    range_final = [np.log10(xmin_safe), np.log10(xmax_safe)]

                    major, minor = generate_log_ticks_fixed(xmin_safe, xmax_safe)


                    fig.update_xaxes(
                        type="log",
                        range=range_final,
                        tickmode="array",
                        tickvals=major,   # ✅ hanya major untuk label
                        ticktext=[f"{v:g}" for v in major],
                        showgrid=True,

                        gridcolor=grid_color_major,

                        zeroline=True,
                        zerolinecolor=grid_color_major,

                        linecolor=axis_color,
                        tickfont=dict(color=axis_color),

                        minor=dict(
                            showgrid=True,
                            gridcolor=grid_color_minor
                        ),

                        autorange=False,
                        row=3,
                        col=t+1
                    )
                else:
                    range_final = [xmin_final, xmax_final]
                    fig.update_xaxes(
                        type="linear",
                        range=range_final,
                        autorange=False,
                        
                        showgrid=True,
                        gridcolor=grid_color_major,

                        zeroline=True,
                        zerolinecolor=grid_color_major,

                        linecolor=axis_color,
                        tickfont=dict(color=axis_color),

                        minor=dict(
                            showgrid=True,
                            gridcolor=grid_color_minor
                        ),
                        
                        row=3,
                        col=t+1
                    )
            header_html = "<br>".join(track_header_lines)

            # ambil domain subplot header
            # ambil axis subplot HEADER ROW (row=2)
            xaxis = fig.get_subplot(2, t+1).xaxis
            yaxis = fig.get_subplot(2, t+1).yaxis

            x_domain = xaxis.domain
            y_domain = yaxis.domain

            fig.add_annotation(
                text=header_html,
                x=(x_domain[0] + x_domain[1]) / 2,
                y=y_domain[0],
                xref="paper",
                yref="paper",
                xanchor="center",
                yanchor="bottom",
                align="center",
                showarrow=False,
                font=dict(
                    size=14,
                    family="monospace",
                    color=axis_color
                )
            )

    # ==================================================
    # ZONATION PANEL
    # ==================================================
    if "zones" not in st.session_state:
        st.session_state["zones"] = []

    def hex_to_rgba(hex_color, alpha=0.2):
        """Convert hex color to rgba string safely."""
        if not hex_color or not isinstance(hex_color, str):
            hex_color = "#888888"  # fallback default
        hex_color = hex_color.lstrip('#')
        if len(hex_color) != 6:
            hex_color = "888888"  # fallback jika format salah
        try:
            r, g, b = int(hex_color[0:2],16), int(hex_color[2:4],16), int(hex_color[4:6],16)
        except:
            r, g, b = 136, 136, 136
        return f"rgba({r},{g},{b},{alpha})"

    with st.expander("Zonation", expanded=False):
        zone_action = st.selectbox("Action", ["Add Zone", "Interactive Table"])

        # ================= Add Zone =================
        if zone_action == "Add Zone":
            z_top = st.number_input("Top Depth", value=top_depth, key="zone_top")
            z_bottom = st.number_input("Bottom Depth", value=top_depth+10, key="zone_bottom")
            z_label = st.text_input("Zone Label", "Zone", key="zone_label")
            z_color = st.color_picker("Zone Color", "#888888", key="zone_color")
            z_alpha = st.slider("Transparency", 0.0, 1.0, 0.2, step=0.05, key="zone_alpha")

            if st.button("Add Zone"):
                st.session_state["zones"].append({
                    "top": z_top,
                    "bottom": z_bottom,
                    "label": z_label,
                    "color": z_color,
                    "alpha": z_alpha
                })

        # ================= Interactive Table =================
        elif zone_action == "Interactive Table":
            if st.session_state["zones"]:
                df_zones = pd.DataFrame(st.session_state["zones"])
                for col, default in zip(["top","bottom","label","color","alpha"], [0,10,"Zone","#888888",0.2]):
                    if col not in df_zones.columns:
                        df_zones[col] = default
                    df_zones[col] = df_zones[col].fillna(default)

                edited_df = st.data_editor(
                    df_zones,
                    use_container_width=True,
                    num_rows="dynamic",
                    key="zones_editor"
                )
                st.session_state["zones"] = edited_df.to_dict("records")
            else:
                st.info("No zones defined yet.")

        # ==================================================
        # ZONATION FULL TRACK WIDTH — REAL FINAL FIX
        # ==================================================
        if st.session_state.get("zones"):
            for t in range(n_tracks):
                for z in st.session_state["zones"]:
                    z_top = float(z.get("top", depth_min))
                    z_bottom = float(z.get("bottom", depth_max))
                    z_label = z.get("label", "Zone")
                    z_color = z.get("color", "#888888")
                    z_alpha = float(z.get("alpha", 0.2))

                    # RECTANGLE
                    fig.add_shape(
                        type="rect",
                        x0=0,
                        x1=1,
                        y0=z_top,
                        y1=z_bottom,
                        xref="x domain",
                        yref="y",
                        fillcolor=hex_to_rgba(z_color, z_alpha),
                        line=dict(width=0),
                        layer="below",
                        row=3,
                        col=t+1
                    )

                    # LABEL
                    fig.add_annotation(
                        x=0.5,
                        y=(z_top + z_bottom)/2,
                        xref="x domain",
                        yref="y",
                        text=z_label,
                        showarrow=False,
                        font=dict(size=14, color="red"),
                        row=3,
                        col=t+1
                    )




    # ================================
    # CURVE SHADING PER TRACK
    # ================================
    with st.expander("Curve Shading / Fill", expanded=False):
        for t in range(n_tracks):
            st.markdown(f"### Shading for Track {t+1}")
            shade_enabled = st.checkbox(f"Enable Shading Track {t+1}", key=f"shade_enable_{t}")

            if not shade_enabled:
                continue

            # Ambil curves yang dipilih user di track ini
            track_curves = st.session_state.get(f"curves_{t}", [])
            if len(track_curves) < 1:
                st.info("Please select at least one curve in this track to apply shading.")
                continue

            # Pilih tipe shading
            shading_type = st.selectbox(
                f"Shading Type Track {t+1}",
                ["To Baseline", "Between Two Curves", "To Track Border"],
                key=f"shade_type_{t}"
            )

            # ============================================
            # NEW — PATTERN OPTIONS
            # ============================================
            shade_pattern = st.selectbox(
                "Pattern",
                [
                    "Solid",
                    "Dots",
                    "Horizontal Lines",
                    "Vertical Lines",
                    "Cross",
                    "Diagonal /",
                    "Diagonal \\",
                    "X Cross"
                ],
                key=f"shade_pattern_{t}"
            )
            shade_pattern_size = st.slider(
                "Pattern Size",
                2,
                20,
                6,
                key=f"shade_pattern_size_{t}"
            )
            shade_pattern_density = st.slider(
                "Pattern Density",
                0.1,
                1.0,
                0.4,
                key=f"shade_pattern_density_{t}"
            )
            pattern_shape = get_pattern(shade_pattern)

            # ============================================

            # Warna dan opacity
            shade_color = st.color_picker(f"Shading Color Track {t+1}", "#888888", key=f"shade_color_{t}")
            shade_opacity = st.slider(f"Opacity", 0.0, 1.0, 0.3, step=0.05, key=f"shade_opacity_{t}")

            y_vals = plot_df.index

            # -----------------------------
            # BETWEEN TWO CURVES — FIXED FOR REVERSE PER CURVE
            # -----------------------------
            if shading_type == "Between Two Curves":

                curve_main = st.selectbox(
                    "Main Curve",
                    options=track_curves,
                    key=f"shade_main_curve_{t}"
                )
                available_ref_curves = [
                    c for c in track_curves if c != curve_main
                ]
                curve_ref = st.selectbox(
                    "Reference Curve",
                    options=available_ref_curves,
                    key=f"shade_ref_curve_{t}"
                )
                df_shade = plot_df[[curve_main, curve_ref]].dropna()
                if df_shade.empty:
                    st.warning("No overlapping data.")
                    continue
                y_curve = df_shade.index.values


                # ============================================
                # GET USER SETTINGS
                # ============================================

                xmin_main = st.session_state[f"xmin_{t}_{safe_key(curve_main)}"] \
                    if scale_type == "Linear" else \
                    st.session_state[f"logmin_{t}_{safe_key(curve_main)}"]

                xmax_main = st.session_state[f"xmax_{t}_{safe_key(curve_main)}"] \
                    if scale_type == "Linear" else \
                    st.session_state[f"logmax_{t}_{safe_key(curve_main)}"]

                xmin_ref = st.session_state[f"xmin_{t}_{safe_key(curve_ref)}"] \
                    if scale_type == "Linear" else \
                    st.session_state[f"logmin_{t}_{safe_key(curve_ref)}"]

                xmax_ref = st.session_state[f"xmax_{t}_{safe_key(curve_ref)}"] \
                    if scale_type == "Linear" else \
                    st.session_state[f"logmax_{t}_{safe_key(curve_ref)}"]


                reverse_main = st.session_state.get(
                    f"rev_{t}_{safe_key(curve_main)}",
                    False
                )
                reverse_ref = st.session_state.get(
                    f"rev_{t}_{safe_key(curve_ref)}",
                    False
                )
                x_main = df_shade[curve_main].values
                x_ref = df_shade[curve_ref].values


                # ============================================
                # APPLY REVERSE SAME AS PLOT
                # ============================================

                if reverse_main:

                    x_main = xmax_main - (x_main - xmin_main)
                if reverse_ref:

                    x_ref = xmax_ref - (x_ref - xmin_ref)

                # ============================================
                # BUILD POLYGON
                # ============================================

                x_poly = np.concatenate([x_main, x_ref[::-1]])
                y_poly = np.concatenate([y_curve, y_curve[::-1]])

                fig.add_trace(
                    go.Scatter(
                        x=x_poly,
                        y=y_poly,
                        fill="toself",
                        fillcolor=hex_to_rgba(
                            shade_color,
                            shade_opacity
                        ),
                        fillpattern=dict(
                            shape=pattern_shape,
                            fgcolor=shade_color,
                            size=shade_pattern_size,
                            solidity=shade_pattern_density,
                        ),
                        line=dict(width=0),
                        mode="lines",
                        showlegend=False,
                        hovertemplate=None,
                        hoverinfo="skip",
                    ),
                    row=3,
                    col=t+1
                )

            # -----------------------------
            # TO BASELINE — GRADIENT + PATTERN
            # -----------------------------
            elif shading_type == "To Baseline":

                curve = st.selectbox(
                    "Select Curve",
                    options=track_curves,
                    key=f"shade_baseline_curve_{t}"
                )

                baseline_val = st.number_input(
                    "Baseline Value",
                    value=0.0,
                    key=f"shade_baseline_val_{t}"
                )

                # ==========================
                # ENABLE COLOR SCALE
                # ==========================
                enable_colorscale = st.checkbox(
                    "Enable Color Scale",
                    value=False,
                    key=f"enable_colorscale_{t}"
                )
                if enable_colorscale:
                    colorscale = st.selectbox(
                        "Color Scale",
                        [
                            "Viridis",
                            "Rainbow",
                            "Jet",
                            "RdBu",
                            "Spectral",
                            "Plasma",
                            "Cividis",
                            "Turbo",
                            "Portland",
                            "Picnic",
                            "Greys",
                            "YlGnBu",
                            "Hot",
                            "Electric"
                        ],

                        key=f"shade_colorscale_{t}"
                    )

                # -------------------------
                # INTERPOLATE
                # -------------------------
                curve_series = plot_df[curve].reindex(y_vals)
                curve_interp = curve_series.interpolate(
                    method="linear",
                    limit_area="inside"
                )

                valid_min = curve_series.first_valid_index()
                valid_max = curve_series.last_valid_index()
                mask = (y_vals >= valid_min) & (y_vals <= valid_max)
                x_upper = np.where(mask, curve_interp, baseline_val)
                x_lower = np.full_like(y_vals, baseline_val)

                # ==========================
                # SOLID COLOR MODE (ORIGINAL)
                # ==========================
                if not enable_colorscale:
                    fig.add_trace(
                        go.Scatter(
                            x=np.concatenate([x_upper, x_lower[::-1]]),
                            y=np.concatenate([y_vals, y_vals[::-1]]),
                            fill="toself",
                            fillcolor=hex_to_rgba(shade_color, shade_opacity),
                            fillpattern=dict(
                                shape=pattern_shape,
                                fgcolor=shade_color,
                                size=shade_pattern_size,
                                solidity=shade_pattern_density,
                            ),
                            line=dict(width=0),
                            mode="lines",
                            showlegend=False,
                            hoverinfo="skip",
                        ),
                        row=3,
                        col=t+1
                    )

                # ==========================
                # COLOR SCALE MODE
                # ==========================
                else:
                    import plotly.express as px
                    cmap = px.colors.get_colorscale(colorscale)
                    amplitude = x_upper - baseline_val
                    amp_min = np.nanmin(amplitude)
                    amp_max = np.nanmax(amplitude)

                    for i in range(len(y_vals)-1):
                        if np.isnan(amplitude[i]):
                            continue

                        norm = (amplitude[i] - amp_min) / (amp_max - amp_min + 1e-9)
                        color = px.colors.sample_colorscale(
                            cmap,
                            norm
                        )[0]

                        fig.add_trace(
                            go.Scatter(
                                x=[
                                    x_upper[i],
                                    x_upper[i+1],
                                    baseline_val,
                                    baseline_val
                                ],
                                y=[
                                    y_vals[i],
                                    y_vals[i+1],
                                    y_vals[i+1],
                                    y_vals[i]
                                ],
                                fill="toself",
                                fillcolor=color.replace(
                                    "rgb",
                                    "rgba"
                                ).replace(
                                    ")",
                                    f",{shade_opacity})"
                                ),
                                line=dict(width=0),
                                mode="lines",
                                showlegend=False,
                                hoverinfo="skip",
                            ),
                            row=3,
                            col=t+1
                        )

                    # =====================
                    # PATTERN OVERLAY
                    # =====================
                    fig.add_trace(
                        go.Scatter(
                            x=np.concatenate([x_upper, x_lower[::-1]]),
                            y=np.concatenate([y_vals, y_vals[::-1]]),
                            fill="toself",
                            fillcolor="rgba(0,0,0,0)",
                            fillpattern=dict(
                                shape=pattern_shape,
                                fgcolor=shade_color,
                                size=shade_pattern_size,
                                solidity=shade_pattern_density,
                            ),
                            line=dict(width=0),
                            mode="lines",
                            showlegend=False,
                            hoverinfo="skip",
                        ),
                        row=3,
                        col=t+1
                    )
                    
            # -----------------------------
            # TO TRACK BORDER
            # -----------------------------
            elif shading_type == "To Track Border":

                curve = st.selectbox(
                    "Select Curve",
                    options=track_curves,
                    key=f"shade_border_curve_{t}"
                )

                direction = st.selectbox(
                    "Direction",
                    ["Left", "Right"],
                    key=f"shade_border_dir_{t}"
                )

                # ==========================
                # ENABLE COLOR SCALE
                # ==========================
                enable_colorscale = st.checkbox(
                    "Enable Color Scale",
                    value=False,
                    key=f"enable_colorscale_border_{t}"
                )

                if enable_colorscale:
                    colorscale = st.selectbox(
                        "Color Scale",
                        [
                            "Viridis",
                            "Rainbow",
                            "Jet",
                            "RdBu",
                            "Spectral",
                            "Plasma",
                            "Cividis",
                            "Turbo",
                            "Portland",
                            "Picnic",
                            "Greys",
                            "YlGnBu",
                            "Hot",
                            "Electric"
                        ],

                        key=f"shade_colorscale_border_{t}"
                    )

                # ==========================
                # GET VALID DATA
                # ==========================
                df_curve = plot_df[[curve]].dropna()
                if df_curve.empty:
                    st.warning("No data in this curve for shading.")
                    continue

                x_curve = df_curve[curve].values
                y_curve = df_curve.index.values

                if direction == "Left":
                    border = np.zeros_like(x_curve)
                    amplitude = x_curve - border
                    x_upper = x_curve
                    x_lower = border
                else:
                    border = np.full_like(x_curve, xmax)
                    amplitude = border - x_curve
                    x_upper = border
                    x_lower = x_curve

                # ==========================
                # SOLID COLOR MODE (ORIGINAL)
                # ==========================
                if not enable_colorscale:
                    fig.add_trace(
                        go.Scatter(
                            x=np.concatenate([x_upper, x_lower[::-1]]),
                            y=np.concatenate([y_curve, y_curve[::-1]]),
                            fill="toself",
                            fillcolor=hex_to_rgba(shade_color, shade_opacity),
                            fillpattern=dict(
                                shape=pattern_shape,
                                fgcolor=shade_color,
                                size=shade_pattern_size,
                                solidity=shade_pattern_density,
                            ),
                            line=dict(width=0),
                            mode="lines",
                            showlegend=False,
                            hoverinfo="skip",
                        ),
                        row=3,
                        col=t+1

                    )

                # ==========================
                # COLOR SCALE MODE
                # ==========================
                else:
                    import plotly.express as px
                    cmap = px.colors.get_colorscale(colorscale)
                    amp_min = np.nanmin(amplitude)
                    amp_max = np.nanmax(amplitude)

                    for i in range(len(y_curve)-1):
                        if np.isnan(amplitude[i]):
                            continue

                        norm = (amplitude[i] - amp_min) / (amp_max - amp_min + 1e-9)
                        color = px.colors.sample_colorscale(
                            cmap,
                            norm
                        )[0]

                        fig.add_trace(
                            go.Scatter(
                                x=[
                                    x_upper[i],
                                    x_upper[i+1],
                                    x_lower[i+1],
                                    x_lower[i]
                                ],
                                y=[
                                    y_curve[i],
                                    y_curve[i+1],
                                    y_curve[i+1],
                                    y_curve[i]
                                ],
                                fill="toself",
                                fillcolor=color.replace(
                                    "rgb",
                                    "rgba"
                                ).replace(
                                    ")",
                                    f",{shade_opacity})"
                                ),
                                line=dict(width=0),
                                mode="lines",
                                showlegend=False,
                                hoverinfo="skip",
                            ),
                            row=3,
                            col=t+1
                        )

                    # ==========================
                    # PATTERN OVERLAY
                    # ==========================
                    fig.add_trace(
                        go.Scatter(
                            x=np.concatenate([x_upper, x_lower[::-1]]),
                            y=np.concatenate([y_curve, y_curve[::-1]]),
                            fill="toself",
                            fillcolor="rgba(0,0,0,0)",
                            fillpattern=dict(
                                shape=pattern_shape,
                                fgcolor=shade_color,
                                size=shade_pattern_size,
                                solidity=shade_pattern_density,
                            ),
                            line=dict(width=0),
                            mode="lines",
                            showlegend=False,
                            hoverinfo="skip",
                        ),
                        row=3,
                        col=t+1
                    )


    depth_range = bottom_depth - top_depth
    fig_height = int(depth_range * 0.25)  # tweak 0.3–0.5

    # =========================
    # FINAL Y AXIS CONFIG  ✅ FIX
    # =========================
    for t in range(n_tracks):
        fig.update_yaxes(
            title_text="Depth" if t == 0 else None,
            autorange="reversed" if reverse_depth else True,
            showgrid=True,
            
            gridcolor=grid_color_major,

            zerolinecolor=grid_color_major,

            linecolor=axis_color,
            tickfont=dict(color=axis_color),
            
            title_font=dict(color=axis_color),
            row=3,
            col=t+1
        )

        fig.update_xaxes(          
            showgrid=True,
            gridcolor=grid_color_major,

            zeroline=True,
            zerolinecolor=grid_color_major,

            linecolor=axis_color,
            tickfont=dict(color=axis_color),

            minor=dict(
                showgrid=True,
                gridcolor=grid_color_minor
            ),
            
            row=3,
            col=t+1
        )

    fig.update_layout(
        autosize=True,
        width=500,
        height=fig_height
    )

    fig.update_yaxes(
        title_text="Depth",
        
        showgrid=True,
        gridcolor=grid_color_major,

        zerolinecolor=grid_color_major,

        linecolor=axis_color,
        tickfont=dict(color=axis_color),
        
        row=3,
        col=1
    )


    # ================================
    # Render Figure
    # ================================
    st.plotly_chart(fig, use_container_width=True)

    # st.write(lith)
    
    st.divider()
    

    # ================================
    # DOWNLOAD LOG DISPLAY
    # ================================
    st.markdown("### 📥 Download Log Display")

    # EXPORT SETTINGS
    with st.expander("⚙️ Export Settings", True):
        e1, e2, e3, e4 = st.columns(4)
        with e1:
            export_format = st.selectbox("Format", ["PNG", "JPG", "SVG", "PDF"], key="log_export_format")
        with e2:
            export_dpi = st.selectbox("Resolution", [150,300,600,800,1000], 1, key="log_export_dpi")
        with e3:
            export_width = st.number_input("Width", 1200, step=100, key="log_export_width")
        with e4:
            export_theme = st.selectbox("Theme", ["Light","Dark"], key="log_export_theme")

    # GENERATE
    import copy

    if st.button("Generate Download", key="generate_download_btn"):

        scale = export_dpi / 96

        base_width = fig.layout.width or 1000
        base_height = fig.layout.height or 600
        export_height = int(base_height * (export_width / base_width))

        # ==========================
        # TEMPLATE ROW HEIGHT (PIXEL)
        # ==========================
        row1_px = 60
        row2_px = 240
        row3_px = export_height - row1_px - row2_px

        total = row1_px + row2_px + row3_px

        # ==========================
        # REBUILD SUBPLOTS
        # ==========================
        export_fig = make_subplots(
            rows=3,
            cols=n_tracks,
            shared_yaxes=True,
            vertical_spacing=0.02,
            horizontal_spacing=0.05,
            row_heights=[
                row1_px / total,
                row2_px / total,
                row3_px / total
            ],
            specs=[
                [{"colspan": n_tracks, "type": "xy"}] + [None]*(n_tracks-1),
                [{"type":"xy"} for _ in range(n_tracks)],
                [{"type":"xy"} for _ in range(n_tracks)]
            ]
        )

        # ==========================
        # COPY TRACES
        # ==========================
        for trace in fig.data:
            export_fig.add_trace(trace)

        # ==========================
        # COPY LAYOUT (SAFE PARTS)
        # ==========================
        export_fig.update_layout(
            fig.layout,
            width=export_width,
            height=export_height
        )

        img_bytes = export_fig.to_image(
            format=export_format.lower(),
            width=export_width,
            height=export_height,
            scale=scale
        )

        mime = {
            "PNG": "image/png",
            "JPG": "image/jpeg",
            "SVG": "image/svg+xml",
            "PDF": "application/pdf"
        }

        st.download_button(
            f"⬇ Download {export_format}",
            img_bytes,
            f"log_display.{export_format.lower()}",
            mime[export_format],
            key="download_file_btn"
        )