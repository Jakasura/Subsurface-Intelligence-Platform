import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from modules.log_display.ui.depth_window_ui import render_depth_window_ui


def add_flag_shading(fig, df, depth_col, flag_col, color, row, col, x0=0, x1=1):
    if flag_col not in df.columns:
        return
    mask = df[flag_col] == 1
    if not mask.any():
        return
    x_all, y_all = [], []
    current = []
    for d, m in zip(df[depth_col], mask):
        if m:
            current.append(d)
        else:
            if current:
                x_all.extend([x0, x1, x1, x0, None])
                y_all.extend([current[0], current[0], current[-1], current[-1], None])
                current = []
    if current:
        x_all.extend([x0, x1, x1, x0])
        y_all.extend([current[0], current[0], current[-1], current[-1]])
    fig.add_trace(
        go.Scatter(
            x=x_all, y=y_all, mode='none', fill='toself', fillcolor=color,
            name=flag_col, showlegend=True
        ),
        row=row, col=col
    )


def display_plot_res_eval(df: pd.DataFrame, track_map: dict, title: str):
    if df is None or df.empty:
        st.info("No data available for plotting.")
        return

    clean_track_map = {t: [c for c in cols if c in df.columns] for t, cols in track_map.items()}
    clean_track_map = {k: v for k, v in clean_track_map.items() if v}

    flag_tracks = ["NET_SAND_FLAG", "NET_RES_FLAG", "NET_PAY_FLAG"]
    all_track_options = list(clean_track_map.keys()) + flag_tracks

    # Multiselect track
    selected_tracks = st.multiselect(
        "Select tracks to display",
        options=all_track_options,
        default=st.session_state.get("res_eval_tracks", list(clean_track_map.keys())),
        key="res_eval_tracks"
    )
    if not selected_tracks:
        st.info("Please select at least one track.")
        return

    # Build selected_curve_tracks termasuk flag tracks
    selected_curve_tracks = {}
    for t in selected_tracks:
        if t in clean_track_map:
            selected_curve_tracks[t] = clean_track_map[t]
        elif t in flag_tracks:
            selected_curve_tracks[t] = [t]

    # --- EXPANDER UNTUK PILIH FLAG YANG DI SHADING ---
    flag_colors = {
        "NET_SAND_FLAG": "rgba(255, 255, 153, 0.4)",
        "NET_RES_FLAG": "rgba(0, 255, 0, 0.3)",
        "NET_PAY_FLAG": "rgba(255, 0, 0, 0.3)"
    }
    shading_track_flags = {}
    with st.expander("Select Flags per Track for Shading"):
        for track in selected_curve_tracks:
            if track not in flag_tracks:
                flags_for_track = st.multiselect(
                    f"Flags for {track}",
                    options=list(flag_colors.keys()),
                    default=[],
                    key=f"shading_flags_{track}"
                )
                shading_track_flags[track] = flags_for_track

    depth_col = "DEPT" if "DEPT" in df.columns else df.columns[0]
    df[depth_col] = pd.to_numeric(df[depth_col], errors='coerce')
    df = df.dropna(subset=[depth_col])
    depth_window_cfg = render_depth_window_ui(df[depth_col].values, prefix="res_eval")
    st.session_state["res_eval_depth_window_cfg"] = depth_window_cfg

    # Hitung jumlah track
    num_tracks = len(selected_curve_tracks)
    fig = make_subplots(
        rows=1, cols=num_tracks,
        shared_yaxes=True, horizontal_spacing=0.03
    )

    # Plot tiap track
    for i, (track, cols) in enumerate(selected_curve_tracks.items(), start=1):
        for col in cols:
            if col in flag_colors:  # flag track sendiri
                add_flag_shading(fig, df, depth_col, col, flag_colors[col], row=1, col=i, x0=0, x1=1)
                fig.update_xaxes(showticklabels=False, row=1, col=i)
            else:  # track curve biasa
                curve_data = pd.to_numeric(df[col], errors="coerce")
                fig.add_trace(
                    go.Scatter(
                        x=curve_data, y=df[depth_col], mode="lines",
                        name=col,
                        hovertemplate="<b>%{fullData.name}</b><br>Depth: %{y}<br>Value: %{x}<extra></extra>"
                    ),
                    row=1, col=i
                )
        # Tambahkan shading flags sesuai pilihan user
        if track in shading_track_flags:
            for flag_col in shading_track_flags[track]:
                add_flag_shading(fig, df, depth_col, flag_col, flag_colors[flag_col], row=1, col=i, x0=df[cols].min().min(), x1=df[cols].max().max())

    # Depth window
    if depth_window_cfg["enabled"]:
        start, end = float(depth_window_cfg["top"]), float(depth_window_cfg["bottom"])
        fig.update_yaxes(range=[end, start], title_text=depth_col, showgrid=True)
    else:
        fig.update_yaxes(autorange="reversed", title_text=depth_col, showgrid=True)

    # Tambahkan judul track
    for i, track in enumerate(list(selected_curve_tracks.keys()), start=1):
        fig.update_xaxes(title_text=track, row=1, col=i)

    fig.update_layout(
        title=dict(text=title, x=0.5, xanchor="center"),
        paper_bgcolor="#0e1117",
        plot_bgcolor="#393E46",
        font=dict(color="white"),
        height=900,
        margin=dict(l=20, r=20, t=60, b=120),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        dragmode="pan"
    )

    st.plotly_chart(fig, use_container_width=True)


# =========================
# TABLE PREVIEW
# =========================
def display_reservoir_eval_table(
    df: pd.DataFrame,
    display_cols: list,
    depth_col: str,
    depth_window_cfg: dict,
    table_height: int = 500,
    key_prefix: str = "res_eval_table"
):
    """
    Display reservoir evaluation table with 2 modes:
    - Full Scroll Table
    - Follow Window Start (table starts from depth window top)
    
    df: dataframe
    display_cols: columns to display
    depth_col: name of depth column
    depth_window_cfg: dict, e.g., {"enabled": True, "top": 1000, "bottom": 1500}
    table_height: height of the table in px
    key_prefix: unique key for Streamlit widgets
    """

    st.markdown("### Reservoir Evaluation Table Preview")

    table_mode = st.radio(
        "Table Mode",
        ["Follow Window Start", "Full Scroll Table"],
        horizontal=True,
        key=f"{key_prefix}_mode"
    )

    preview_df = df[display_cols].copy()

    # Follow window start logic
    if table_mode == "Follow Window Start" and depth_window_cfg.get("enabled", False):
        start_depth = float(depth_window_cfg["top"])
        depth_numeric = pd.to_numeric(preview_df[depth_col], errors="coerce")

        if depth_numeric.notna().any():
            nearest_idx = (depth_numeric - start_depth).abs().idxmin()
            try:
                start_pos = preview_df.index.get_loc(nearest_idx)
                if isinstance(start_pos, slice):
                    start_pos = start_pos.start
                elif not isinstance(start_pos, int):
                    start_pos = 0
            except Exception:
                start_pos = 0

            preview_df = preview_df.iloc[start_pos:].copy()
            st.caption(f"Table starts near depth {depth_window_cfg['top']:.2f}")
        else:
            st.caption("Depth column contains no numeric values, showing full table.")
    else:
        st.caption("Showing full table. Scroll freely to inspect all rows.")

    st.dataframe(preview_df, use_container_width=True, height=table_height)