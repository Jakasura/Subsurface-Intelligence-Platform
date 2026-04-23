import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

from modules.log_display.ui.depth_window_ui import render_depth_window_ui
ROCK_PHYSICS_ATTRS = [
    "AI",
    "SI",
    "VPVS",
    "PR",
    "MU_RHO",
    "LAMBDA_RHO",
    "YOUNG_MOD",
    "BULK_MOD",
    "SHEAR_MOD",
]

# ==============================
# HELPER
# ==============================
def _get_master_df(fallback_df=None):
    rp_df = st.session_state.get("rock_physics_result_df", None)
    if rp_df is not None and not rp_df.empty:
        return rp_df.loc[:, ~rp_df.columns.duplicated()].copy()

    df_master = st.session_state.get("df_full", None)
    if df_master is not None and not df_master.empty:
        return df_master.loc[:, ~df_master.columns.duplicated()].copy()

    if fallback_df is not None and not fallback_df.empty:
        return fallback_df.loc[:, ~fallback_df.columns.duplicated()].copy()

    return pd.DataFrame()

def _numeric_columns(df):
    return df.select_dtypes(include="number").columns.tolist()


def _generated_rp_cols(df):
    generated_cols = st.session_state.get("rock_physics_generated_cols", [])
    return [c for c in generated_cols if c in df.columns]


# def _get_latest_rp_df(df):
    # latest_df = st.session_state.get("df_full", df)

    # if latest_df is None or latest_df.empty:
        # return pd.DataFrame()

    # latest_df = latest_df.loc[:, ~latest_df.columns.duplicated()].copy()
    # return latest_df

def _get_latest_rp_inputs():
    last_inputs = st.session_state.get("rock_physics_last_inputs", {})
    return {
        "vp_col": last_inputs.get("vp_col"),
        "vs_col": last_inputs.get("vs_col"),
        "rho_col": last_inputs.get("rho_col"),
        "depth_col": last_inputs.get("depth_col"),
    }

def _get_depth_series(df, selected_depth_col=None):
    if selected_depth_col and selected_depth_col in df.columns:
        return selected_depth_col

    last_inputs = st.session_state.get("rock_physics_last_inputs", {})
    depth_from_state = last_inputs.get("depth_col")
    if depth_from_state and depth_from_state in df.columns:
        return depth_from_state

    depth_candidates = ["DEPT", "DEPTH", "Depth", "depth", "MD", "TVD", "TVDSS"]
    for col in depth_candidates:
        if col in df.columns:
            return col

    return None

def normalize_to_track(x, xmin, xmax, track_min=0.0, track_max=1.0, reverse=False):
    x = np.clip(x, xmin, xmax)
    if xmax == xmin:
        return np.full_like(x, track_min, dtype=float)

    x_norm = (x - xmin) / (xmax - xmin)

    if reverse:
        x_norm = 1.0 - x_norm

    return track_min + x_norm * (track_max - track_min)

# ==============================
# QC
# ==============================
def render_rock_physics_qc(df, vp_col=None, vs_col=None, rho_col=None):
    st.markdown("### QC Summary")

    if df is None or df.empty:
        st.info("No data available for QC.")
        return

    qc_rows = []
    for label, col in {
        "VP": vp_col,
        "VS": vs_col,
        "RHO": rho_col,
    }.items():
        if col and col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            qc_rows.append({
                "Curve": label,
                "Column": col,
                "Valid Samples": int(s.notna().sum()),
                "Null Samples": int(s.isna().sum()),
                "Min": float(s.min()) if s.notna().any() else None,
                "Max": float(s.max()) if s.notna().any() else None,
                "Mean": float(s.mean()) if s.notna().any() else None,
            })

    if qc_rows:
        st.dataframe(pd.DataFrame(qc_rows), use_container_width=True)
    else:
        st.info("Please select VP, VS, and Density curves to see QC summary.")

    warnings = []

    if vp_col and vs_col and vp_col in df.columns and vs_col in df.columns:
        vp = pd.to_numeric(df[vp_col], errors="coerce")
        vs = pd.to_numeric(df[vs_col], errors="coerce")

        invalid_vp_vs = int(((vs > vp) & vp.notna() & vs.notna()).sum())
        if invalid_vp_vs > 0:
            warnings.append(f"{invalid_vp_vs} rows have VS > VP")

        invalid_vp = int(((vp <= 0) & vp.notna()).sum())
        if invalid_vp > 0:
            warnings.append(f"{invalid_vp} rows have VP <= 0")

        invalid_vs = int(((vs <= 0) & vs.notna()).sum())
        if invalid_vs > 0:
            warnings.append(f"{invalid_vs} rows have VS <= 0")

    if rho_col and rho_col in df.columns:
        rho = pd.to_numeric(df[rho_col], errors="coerce")
        invalid_rho = int(((rho <= 0) & rho.notna()).sum())
        if invalid_rho > 0:
            warnings.append(f"{invalid_rho} rows have Density <= 0")

    if warnings:
        for w in warnings:
            st.warning(w)
    else:
        st.success("No major QC issues detected for selected input curves.")
        
# ==============================
# SUMMARY
# ==============================
def render_rock_physics_summary(active_df):
    generated_cols = st.session_state.get("rock_physics_generated_cols", [])

    if generated_cols:
        st.markdown("### Generated Curves Summary")
        preview_cols = [c for c in generated_cols if c in active_df.columns]

        if preview_cols:
            summary_df = active_df[preview_cols].describe().T
            st.dataframe(summary_df, use_container_width=True)
        else:
            st.info("Generated columns are not available in the current dataframe.")
    else:
        st.info("No rock physics curves have been generated yet.")

# ==============================
# DISPLAY
# ==============================
def render_rock_physics_display(df):
    st.markdown("### Log Display")

    latest_df = _get_master_df(df)
    if latest_df.empty:
        st.info("No data available for log display.")
        return

    latest_df = latest_df.loc[:, ~latest_df.columns.duplicated()].copy()

    numeric_cols = _numeric_columns(latest_df)
    if not numeric_cols:
        st.warning("No numeric columns available for display.")
        return

    rp_inputs = _get_latest_rp_inputs()

    depth_col = _get_depth_series(latest_df, rp_inputs.get("depth_col"))
    if depth_col is None or depth_col not in latest_df.columns:
        st.warning("Depth column not found.")
        return

    plot_df = latest_df.copy()
    plot_df[depth_col] = pd.to_numeric(plot_df[depth_col], errors="coerce")

    numeric_plot_cols = [c for c in numeric_cols if c in plot_df.columns]
    for col in numeric_plot_cols:
        plot_df[col] = pd.to_numeric(plot_df[col], errors="coerce")

    plot_df = plot_df.dropna(subset=[depth_col]).copy()
    if plot_df.empty:
        st.warning("Depth column has no valid numeric data.")
        return

    depth_values = plot_df[depth_col].values
    depth_window_cfg = render_depth_window_ui(depth_values, prefix="rp")

    # =========================
    # input logs dari user UI
    # =========================
    input_candidates = []
    for c in [rp_inputs.get("vp_col"), rp_inputs.get("vs_col"), rp_inputs.get("rho_col")]:
        if c and c in plot_df.columns and c != depth_col and c not in input_candidates:
            input_candidates.append(c)

    impedance_candidates = [
        c for c in plot_df.columns
        if c.upper() in ["AI", "SI"] and c != depth_col
    ]

    ratio_candidates = [
        c for c in plot_df.columns
        if c.upper() in ["VPVS", "PR"] and c != depth_col
    ]

    moduli_candidates = [
        c for c in plot_df.columns
        if c.upper() in ["MU_RHO", "LAMBDA_RHO", "YOUNG_MOD", "BULK_MOD", "SHEAR_MOD"] and c != depth_col
    ]

    generated_candidates = [c for c in _generated_rp_cols(plot_df) if c != depth_col]

    track_map = {
        "Input Logs": input_candidates,
        "Impedance": impedance_candidates,
        "Ratio / Elastic": ratio_candidates,
        "Moduli": moduli_candidates,
        "Generated RP": generated_candidates,
    }

    active_tracks = {k: v for k, v in track_map.items() if len(v) > 0}

    if not active_tracks:
        st.info("No rock physics curves available to display yet.")
        return

    track_options = list(active_tracks.keys())

    prev_selected_tracks = st.session_state.get("rp_display_tracks", track_options)
    valid_selected_tracks = [t for t in prev_selected_tracks if t in track_options]
    if not valid_selected_tracks:
        valid_selected_tracks = track_options

    selected_tracks = st.multiselect(
        "Select tracks to display",
        options=track_options,
        default=valid_selected_tracks,
        key="rp_display_tracks"
    )

    if not selected_tracks:
        st.info("Please select at least one track.")
        return

    selected_curve_tracks = {}

    with st.expander("Track Curve Settings", expanded=False):
        for track_name in selected_tracks:
            available_curve_options = [c for c in active_tracks[track_name] if c in plot_df.columns]

            prev_curves = st.session_state.get(f"rp_track_{track_name}", available_curve_options)
            valid_prev_curves = [c for c in prev_curves if c in available_curve_options]

            if not valid_prev_curves:
                valid_prev_curves = available_curve_options

            selected_curve_tracks[track_name] = st.multiselect(
                f"{track_name} Curves",
                options=available_curve_options,
                default=valid_prev_curves,
                key=f"rp_track_{track_name}"
            )

    selected_curve_tracks = {
        k: v for k, v in selected_curve_tracks.items() if len(v) > 0
    }

    if not selected_curve_tracks:
        st.warning("No curves selected for display.")
        return

    fig = make_subplots(
        rows=1,
        cols=len(selected_curve_tracks),
        shared_yaxes=True,
        horizontal_spacing=0.03,
        subplot_titles=list(selected_curve_tracks.keys())
    )

    input_log_axis_labels = {}

    for i, (track_name, curves) in enumerate(selected_curve_tracks.items(), start=1):
        if track_name == "Input Logs":
            label_rows = []

            for curve in curves:
                if curve not in plot_df.columns:
                    continue

                curve_data = pd.to_numeric(plot_df[curve], errors="coerce")
                valid = curve_data.dropna()

                if valid.empty:
                    continue

                xmin = float(valid.min())
                xmax = float(valid.max())

                reverse = False
                if curve.upper() in ["DT", "DTC", "DTCO", "DTS", "DTSM"]:
                    reverse = True

                x_norm = normalize_to_track(
                    curve_data.to_numpy(dtype=float),
                    xmin=xmin,
                    xmax=xmax,
                    track_min=0.0,
                    track_max=1.0,
                    reverse=reverse
                )

                fig.add_trace(
                    go.Scatter(
                        x=x_norm,
                        y=plot_df[depth_col],
                        mode="lines",
                        name=curve,
                        hovertemplate=(
                            "<b>%{fullData.name}</b><br>"
                            "Depth: %{y}<br>"
                            "Value: %{customdata:.4f}<extra></extra>"
                        ),
                        customdata=curve_data
                    ),
                    row=1,
                    col=i
                )

                label_rows.append({
                    "curve": curve,
                    "xmin": xmin,
                    "xmax": xmax,
                    "reverse": reverse
                })

            fig.update_xaxes(
                row=1,
                col=i,
                range=[0, 1],
                tickmode="array",
                tickvals=[0.0, 1.0],
                ticktext=["", ""],       # kosongkan label
                showticklabels=False,    # atau pakai ini juga
                showgrid=True,
                title_text="Input Logs"
            )

            input_log_axis_labels[i] = label_rows

        else:
            for curve in curves:
                if curve not in plot_df.columns:
                    continue

                curve_data = pd.to_numeric(plot_df[curve], errors="coerce")

                fig.add_trace(
                    go.Scatter(
                        x=curve_data,
                        y=plot_df[depth_col],
                        mode="lines",
                        name=curve,
                        hovertemplate=(
                            "<b>%{fullData.name}</b><br>"
                            "Depth: %{y}<br>"
                            "Value: %{x}<extra></extra>"
                        ),
                    ),
                    row=1,
                    col=i
                )

            fig.update_xaxes(
                title_text=track_name,
                row=1,
                col=i,
                showgrid=True
            )

    if depth_window_cfg["enabled"]:
        top = float(depth_window_cfg["top"])
        bottom = float(depth_window_cfg["bottom"])
        fig.update_yaxes(
            range=[bottom, top],
            title_text=depth_col,
            showgrid=True
        )
    else:
        fig.update_yaxes(
            autorange="reversed",
            title_text=depth_col,
            showgrid=True
        )

    fig.update_layout(
        height=900,
        margin=dict(l=20, r=20, t=60, b=120),
        # showlegend=False,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),
        dragmode="pan"
    )

    st.plotly_chart(fig, use_container_width=True)

    preview_cols = [depth_col]
    for curves in selected_curve_tracks.values():
        preview_cols.extend(curves)

    preview_cols = list(dict.fromkeys([c for c in preview_cols if c in plot_df.columns]))

    # ==========================================
    # Table Preview
    # ==========================================
    st.markdown("### Display Data Preview")

    table_mode = st.radio(
        "Table Mode",
        ["Follow Window Start", "Full Scroll Table"],
        horizontal=True,
        key="rp_table_mode"
    )

    preview_df = plot_df[preview_cols].copy()

    if table_mode == "Follow Window Start" and depth_window_cfg["enabled"]:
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

    if table_mode == "Follow Window Start" and depth_window_cfg["enabled"]:
        st.caption(f"Table starts near depth {depth_window_cfg['top']:.2f}")
    else:
        st.caption("Showing full table. Scroll freely to inspect all rows.")

    st.dataframe(preview_df, use_container_width=True, height=500)

    # st.caption(f"Generated RP cols in session: {st.session_state.get('rock_physics_generated_cols', [])}")
    # st.caption(f"Available df cols: {list(latest_df.columns)}")

# ==============================
# CROSSPLOT
# ==============================
def render_rock_physics_crossplot(df):
    st.markdown("### Crossplot")

    latest_df = _get_master_df(df)
    if latest_df.empty:
        st.info("No data available for crossplot.")
        return

    numeric_cols = _numeric_columns(latest_df)

    if len(numeric_cols) < 2:
        st.info("Not enough numeric columns available for crossplot.")
        return

    x_default = "AI" if "AI" in numeric_cols else numeric_cols[0]
    y_default = "VPVS" if "VPVS" in numeric_cols else numeric_cols[min(1, len(numeric_cols) - 1)]

    c1, c2, c3 = st.columns(3)

    with c1:
        x_col = st.selectbox("X Axis", numeric_cols, index=numeric_cols.index(x_default), key="rp_cross_x")

    with c2:
        y_col = st.selectbox("Y Axis", numeric_cols, index=numeric_cols.index(y_default), key="rp_cross_y")

    with c3:
        color_col = st.selectbox("Color By", ["None"] + numeric_cols, index=0, key="rp_cross_color")

    c4, c5, c6, c7 = st.columns(4)

    colorscale_options = [
        "Viridis", "Plasma", "Inferno", "Magma", "Cividis",
        "Turbo", "Jet", "Rainbow", "RdYlBu", "Spectral",
        "Bluered", "Portland"
    ]

    with c4:
        colorscale = st.selectbox("Colorscale", colorscale_options, index=0, key="rp_cross_colorscale")

    with c5:
        marker_size = st.slider("Marker Size", 4, 20, 8, key="rp_cross_marker_size")

    with c6:
        opacity = st.slider("Opacity", 0.1, 1.0, 0.7, 0.1, key="rp_cross_opacity")

    with c7:
        reverse_scale = st.checkbox("Reverse Scale", value=False, key="rp_cross_reverse_scale")

    plot_cols = [x_col, y_col] + ([] if color_col == "None" else [color_col])
    plot_df = latest_df[plot_cols].apply(pd.to_numeric, errors="coerce").dropna().copy()

    if plot_df.empty:
        st.warning("No valid data available for selected crossplot.")
        return

    if color_col == "None":
        fig = px.scatter(plot_df, x=x_col, y=y_col, opacity=opacity)
        fig.update_traces(marker=dict(size=marker_size))
    else:
        fig = px.scatter(
            plot_df,
            x=x_col,
            y=y_col,
            color=color_col,
            color_continuous_scale=colorscale,
            opacity=opacity
        )
        fig.update_traces(marker=dict(size=marker_size))
        if reverse_scale:
            fig.update_coloraxes(reversescale=True)

    fig.update_layout(height=650, margin=dict(l=40, r=40, t=40, b=40))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Crossplot Data Preview")
    st.dataframe(plot_df, use_container_width=True, height=450)