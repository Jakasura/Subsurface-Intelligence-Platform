import streamlit as st
import numpy as np
from plotly.subplots import make_subplots
import plotly.graph_objects as go

from modules.log_display.renderers.curve_renderer import render_curves
from modules.log_display.renderers.render_lithology_calc import render_lithology_track_calc
from modules.log_display.renderers.render_lithology_manual import (
    render_lithology_manual, 
    render_lithology_manual_plotly, 
    render_lithology_manual_new
)
from modules.log_display.renderers.header_renderer import (
    render_curve_header,
    render_lithology_manual_header,
    render_global_header_for_triple_combo,
    render_triple_combo_header,
    render_lithology_calc_header,
    render_image_header
)

from modules.log_display.renderers.axis_engine import (
    configure_depth_axis,
    configure_curve_xaxis,
    configure_lithology_xaxis
)
from modules.log_display.renderers.header_renderer import render_global_header
from modules.log_display.utils.compute_lithology_volumes import compute_lithology_volumes
from modules.log_display.renderers.render_nmr_track import render_nmr_track
from modules.log_display.renderers.render_image_track import render_image_track

def configure_depth_axis(fig, total_tracks, depth_min, depth_max, reverse, theme_cfg, data_row=3):
    for col in range(1, total_tracks + 1):
        fig.update_yaxes(
            range=[depth_max, depth_min] if reverse else [depth_min, depth_max],
            showgrid=True,
            gridcolor=theme_cfg["grid_color"],
            gridwidth=1,
            tickfont=dict(color=theme_cfg["font_color"]),
            fixedrange=False,
            row=data_row,
            col=col
        )
# =========================================================
# MASTER ORCHESTRATOR
# =========================================================
def render_export_single_pdf(config, df, force_full_depth=False):
    tracks = config.tracks
    depth = config.depth
    depth_label = config.depth_label
    theme = config.theme

    from modules.log_display.core.theme_engine import get_theme
    theme_cfg = get_theme(theme)

    depth_range = getattr(config, "depth_range", None)
    reverse_depth = getattr(config, "reverse_depth", True)

    full_depth = np.asarray(df.index.values, dtype=float)
    df_plot = df.copy()
    depth = full_depth

    row_heights = getattr(config, "row_heights", None)

    # auto-fix jika masih format lama (2 rows)
    if row_heights and len(row_heights) == 2:
        row_heights = [0.06, 0.12, 0.82]

    # fallback default
    if not row_heights:
        row_heights = [0.06, 0.12, 0.82]

    layout_cfg = {
        "row_heights": row_heights,
        "horizontal_spacing": config.horizontal_spacing,
        "vertical_spacing": config.vertical_spacing
    }

    if not tracks:
        raise ValueError("No tracks provided in config")

    if depth is None:
        raise ValueError("Depth array missing in config")

    def count_total_tracks(tracks):
        total = 0
        for t in tracks:
            if t.type == "triple_combo":
                total += 3
            else:
                total += 1
        return total

    n_tracks = count_total_tracks(tracks)

    # =====================================================
    # 🔥 DYNAMIC HEADER HEIGHT
    # =====================================================
    def get_max_curves(tracks):
        max_curves = 1
        for t in tracks:
            if t.type.lower() == "curve" or t.type.lower() == "triple_combo":
                curves_count = 0
                if t.type.lower() == "curve":
                    curves_count = len(t.curves)
                elif t.type.lower() == "triple_combo":
                    curves_count = max(len(t.track1_curves), len(t.track2_curves), len(t.track3_curves))
                max_curves = max(max_curves, curves_count)
        return max_curves

    # setelah
    def compute_header_ratio(n_curves, base=0.05, per_curve=0.05, max_ratio=0.35):
        """
        Hitung tinggi header area per jumlah curve
        """
        return min(base + n_curves * per_curve, max_ratio)

    n_curves_max = get_max_curves(tracks)
    header_ratio = compute_header_ratio(n_curves_max, base=0.08, per_curve=0.04, max_ratio=0.28) # tinggi header adaptif
    global_ratio = 0.005
    plot_ratio = 1 - (global_ratio + header_ratio)
    row_heights = [global_ratio, header_ratio, plot_ratio]

    # =====================================================
    # 1️⃣ CREATE FIGURE
    # =====================================================
    def compute_spacing(n_tracks, base=0.02, scale=0.002, max_spacing=0.08):
        return min(base + n_tracks * scale, max_spacing)

    horizontal_spacing = compute_spacing(n_tracks)

    fig = make_subplots(
        rows=3,
        cols=n_tracks,
        shared_yaxes=True,
        row_heights=row_heights,
        horizontal_spacing=horizontal_spacing,
        vertical_spacing=layout_cfg.get("vertical_spacing", 0.001)
    )

    # =====================================================
    # 2️⃣ LOOP THROUGH TRACKS
    # =====================================================
    col_pointer = 1
    for track in tracks:
        if track.type == "triple_combo":
            from modules.log_display.renderers.triple_combo_renderer import render_triple_combo_track
            render_triple_combo_track(
                fig=fig,
                df=df_plot,
                depth=depth,
                track_config={
                    "track1": track.track1_curves,
                    "track2": track.track2_curves,
                    "track3": track.track3_curves
                },
                row=3,
                start_col=col_pointer   # 🔥 penting
            )

            # 🔹 Render global header (row 1)
            render_global_header_for_triple_combo(
                fig=fig,
                track_name=track.name,
                col_start=col_pointer,
                col_span=3,
                theme=config.theme,
                track_name_color=(
                    track.header_color
                    if track.header_color not in ["#000000", None]
                    else theme_cfg["header_font"]
                ),
                track_name_size=track.header_size,
            )

            # 🔹 Render triple combo header
            render_triple_combo_header(
                fig=fig,
                track_name=track.name,
                track1=track.track1_curves,
                track2=track.track2_curves,
                track3=track.track3_curves,
                row=2,              # row header
                col=col_pointer,    # kolom awal track triple combo
                theme=config.theme,
                track_name_color=(
                    track.header_color
                    if track.header_color not in ["#000000", None]
                    else theme_cfg["header_font"]
                ),
                track_name_size=track.header_size
            )


            col_pointer += 3  # 🔥 lompat 3 kolom

        else:
            col = col_pointer

            # -----------------------------------------
            # CURVE TRACK
            # -----------------------------------------
            if track.type.lower() == "curve":
                render_curves(
                    fig=fig,
                    track=track,
                    df=df_plot,
                    depth=depth,
                    row=3,
                    col=col,
                    config=config,
                    window_enabled=config.window_enabled,
                    window_size=config.window_size,
                    axis_color=theme_cfg["font_color"],
                    grid_color_major=theme_cfg["grid_color"]
                )

                render_curve_header(
                    fig=fig,
                    track_name=track.name,
                    curves=track.curves,
                    row=2,
                    col=col_pointer,
                    theme=config.theme,
                    track_name_color=(
                        track.header_color
                        if track.header_color not in ["#000000", None]
                        else theme_cfg["header_font"]
                    ),
                    track_name_size=track.header_size
                )

            # -----------------------------------------
            # LITHOLOGY TRACK
            # -----------------------------------------
            elif track.type.lower() == "lithology":

                if getattr(track, "lithology_mode", "calculated") == "manual":
                    df_manual = st.session_state.get("lith_table")

                    if df_manual is not None and not df_manual.empty:
                        render_lithology_manual_plotly(
                            fig=fig,
                            df=df_manual,
                            row=3,
                            col=col,
                            depth_window={
                                "top": track.window_top,
                                "size": track.window_size
                            } if track.window_enabled else None
                        )

                        render_lithology_manual_header(
                            fig=fig,
                            track_name=track.name,
                            lith_config=track,
                            row=2,
                            col=col_pointer,
                            theme=theme
                        )
                    else:
                        st.warning("No manual lithology table loaded.")

                else:
                    # Mode calculated
                    df_lith_input = df_plot.copy()

                    if track.depth_col == "__DEPTH_INDEX__":
                        depth_col_used = "__DEPTH_INDEX__"
                    elif track.depth_col and track.depth_col in df_lith_input.columns:
                        depth_col_used = track.depth_col
                    elif "DEPTH" in df_lith_input.columns:
                        depth_col_used = "DEPTH"
                    else:
                        depth_col_used = "__DEPTH_INDEX__"

                    df_lith = compute_lithology_volumes(
                        df=df_lith_input,
                        depth_col=depth_col_used,
                        rhob_col=track.rhob_col,
                        nphi_col=track.nphi_col,
                        gr_col=track.gr_col,
                        dt_col=track.dt_col,
                        rt_col=track.rt_col,
                        fluid_density=track.fluid_density,
                        gr_clean=track.gr_clean,
                        gr_shale=track.gr_shale,
                        smoothing_window=track.smoothing_window,
                        classification_mode=track.classification_mode,
                    )
                    st.session_state["df_lith"] = df_lith
                    render_lithology_track_calc(
                        fig=fig,
                        df=df_lith,
                        track=track,
                        row=3,
                        col=col,
                        config=config,
                        show_legend=True
                    )

                    render_lithology_calc_header(
                        fig=fig,
                        track_name=track.name,
                        lith_config=track,
                        row=2,
                        col=col_pointer,
                        theme=theme
                    )
                configure_lithology_xaxis(
                    fig=fig,
                    track_row=3,
                    track_col=col,
                    theme_cfg=theme_cfg
                )

            # -----------------------------------------
            # IMAGE TRACK
            # -----------------------------------------
            elif track.type.lower() == "image":

                if track.image_config and len(track.image_config.matrix) > 0:

                    render_image_track(
                        fig=fig,
                        track=track,
                        depth=depth,
                        row=3,
                        col=col
                    )

                    render_image_header(
                        fig=fig,
                        track=track,
                        row=2,
                        col=col_pointer,
                        theme=config.theme,
                        track_name_color=track.header_color,
                        track_name_size=track.header_size
                    )

            # -----------------------------------------
            # NMR TRACK
            # -----------------------------------------
            elif track.type.lower() == "nmr":

                render_nmr_track(
                    fig=fig,
                    df=df_plot,
                    track=track,
                    depth=depth,
                    row=3,
                    col=col
                )

                render_curve_header(
                    fig=fig,
                    track_name=track.name,
                    curves=[],
                    row=2,
                    col=col_pointer,
                    theme=config.theme,
                    track_name_color=track.header_color,
                    track_name_size=track.header_size
                )
            else:
                raise ValueError(f"Unknown track type: {track.type}")

            col_pointer += 1

    # =====================================================
    # 3️⃣ GLOBAL DEPTH AXIS (VISUAL WINDOW ONLY)
    # =====================================================
    full_min = float(config.full_depth_min if config.full_depth_min is not None else np.min(depth))
    full_max = float(config.full_depth_max if config.full_depth_max is not None else np.max(depth))

    if not force_full_depth and config.window_enabled and config.window_size is not None:
        visible_min = float(config.window_top if config.window_top is not None else full_min)
        visible_max = visible_min + float(config.window_size)

        # clamp ke batas full data
        visible_min = max(full_min, visible_min)
        visible_max = min(full_max, visible_max)

        if visible_min >= visible_max:
            visible_min = full_min
            visible_max = min(full_min + float(config.window_size), full_max)
    else:
        visible_min = full_min
        visible_max = full_max

    configure_depth_axis(
        fig=fig,
        total_tracks=n_tracks,
        depth_min=visible_min,
        depth_max=visible_max,
        reverse=reverse_depth,
        theme_cfg=theme_cfg,
        data_row=3,
    )

    # hide depth ticks in other tracks
    for c in range(2, n_tracks + 1):
        fig.update_yaxes(showticklabels=False, row=3, col=c)

    # 🔥 matikan grid khusus lithology track
    col_pointer_check = 1
    for track in tracks:
        if track.type == "triple_combo":
            col_pointer_check += 3
        else:
            if track.type.lower() == "lithology":
                fig.update_yaxes(
                    showgrid=False,
                    zeroline=False,
                    row=3,
                    col=col_pointer_check
                )
            col_pointer_check += 1

    # =====================================================
    # 4️⃣ HEADER CLEANUP
    # =====================================================

    for c in range(1, n_tracks + 1):
        fig.update_xaxes(visible=False, row=1, col=c)
        fig.update_yaxes(visible=False, row=1, col=c)

    # =====================================================
    # 5️⃣ THEME
    # =====================================================
    if config.hover_sync:
        fig.update_layout(
            hovermode="y unified",
            hoversubplots="axis"
        )
    else:
        fig.update_layout(
            hovermode="closest"
        )

    fig.update_layout(
        paper_bgcolor="#0e1117",   # canvas utama (dark)
        plot_bgcolor="#000000",    # dalam track
        font=dict(color="#ffffff"),
    )
    fig.update_yaxes(
        title_text=None,
        title_font=dict(color="white"),
        tickfont=dict(color="white"),
        showgrid=True,
        gridcolor="rgba(255,255,255,0.2)",
        gridwidth=1,
    )

    # 🔥 hanya kolom pertama yang punya label
    fig.update_yaxes(
        title_text="Depth",
        row=3,
        col=1
    )

    fig.update_xaxes(
        showspikes=True,
        spikemode="across",
        spikesnap="cursor"
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="rgba(255,255,255,0.1)",
        gridwidth=0.5
    )
    # =====================================================
    # 6️⃣ FINAL LAYOUT
    # =====================================================
    fig.update_layout(
        height=1000,
        margin=dict(l=20, r=20, t=30, b=20),
        showlegend=False,
        dragmode="pan",
        uirevision="depth-window"
    )

    fig.update_layout(
        hoverdistance=100,
        spikedistance=1000
    )

    fig.update_xaxes(showspikes=True, spikemode="across", spikesnap="cursor")
    fig.update_yaxes(showspikes=True, spikemode="across", spikesnap="cursor")

    st.set_page_config(layout="wide")

    fig.update_layout(
        autosize=True 
    )

    return fig