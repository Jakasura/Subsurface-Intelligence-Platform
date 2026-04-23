import plotly.graph_objects as go
import pandas as pd
import numpy as np
from modules.log_display.core.config_models import TrackConfig
import streamlit as st

def render_lithology_track_calc(fig, df, track: TrackConfig, row, config, col, show_legend=True):
    depth_series = (
        pd.to_numeric(df["DEPTH_PLOT"], errors="coerce")
        if "DEPTH_PLOT" in df.columns
        else pd.to_numeric(df.index, errors="coerce")
    )

    plot_df = pd.DataFrame({
        "depth": depth_series,
        "illite": pd.to_numeric(df["VOL_ILLITE"], errors="coerce") if "VOL_ILLITE" in df.columns else np.nan,
        "quartz": pd.to_numeric(df["VOL_QUARTZ"], errors="coerce") if "VOL_QUARTZ" in df.columns else np.nan,
        "calcite": pd.to_numeric(df["VOL_CALCITE"], errors="coerce") if "VOL_CALCITE" in df.columns else np.nan,
        "dolo": pd.to_numeric(df["VOL_DOLO"], errors="coerce") if "VOL_DOLO" in df.columns else np.nan,
        "phit": pd.to_numeric(df["PHIT"], errors="coerce") if "PHIT" in df.columns else np.nan,
    })

    plot_df = plot_df.dropna(subset=["depth"])
    plot_df = plot_df.sort_values("depth")

    valid_mask = plot_df[["illite", "quartz", "calcite", "dolo", "phit"]].notna().any(axis=1)
    plot_df = plot_df[valid_mask].copy()

    if track.window_enabled and track.window_top is not None and track.window_size is not None:
        depth_mask = (
            (plot_df["depth"] >= track.window_top) &
            (plot_df["depth"] <= track.window_top + track.window_size)
        )
        plot_df = plot_df[depth_mask].copy()

    if plot_df.empty:
        st.warning("Lithology calc result is empty. Check selected curves and computed outputs.")
        return fig

    depth = plot_df["depth"].to_numpy()
    illite = plot_df["illite"].fillna(0.0).to_numpy()
    quartz = plot_df["quartz"].fillna(0.0).to_numpy()
    calcite = plot_df["calcite"].fillna(0.0).to_numpy()
    dolo = plot_df["dolo"].fillna(0.0).to_numpy()
    phit = plot_df["phit"].fillna(0.0).to_numpy()

    x0 = np.zeros(len(depth))
    x1 = illite
    x2 = illite + quartz
    x3 = illite + quartz + calcite
    x4 = illite + quartz + calcite + dolo
    x5 = np.minimum(x4 + phit, 1.0)

    def add_fill_trace(x_lower, x_upper, name, color, pattern_shape=None, line_width=1):
        fig.add_trace(go.Scatter(
            x=x_lower, y=depth, mode="lines",
            line=dict(color="rgba(0,0,0,0)", width=0),
            hoverinfo="skip", showlegend=False
        ), row=row, col=col)

        trace_kwargs = dict(
            x=x_upper,
            y=depth,
            mode="lines",
            line=dict(color="black", width=line_width),
            fill="tonextx",
            fillcolor=color,
            name=name,
            customdata=np.stack([depth, x_upper], axis=-1),
            hovertemplate=f"<b>{name}</b><br>Fraction: %{{customdata[1]:.3f}}<extra></extra>",
            showlegend=show_legend
        )
        if pattern_shape:
            trace_kwargs["fillpattern"] = dict(shape=pattern_shape)

        fig.add_trace(go.Scatter(**trace_kwargs), row=row, col=col)

    add_fill_trace(x0, x1, "Shale", "#a9a9a9", "\\")
    add_fill_trace(x1, x2, "Sandstone", "#f4d03f", ".")
    add_fill_trace(x2, x3, "Limestone", "#5dade2", "+")
    add_fill_trace(x3, x4, "Dolomite", "#27ae60", "/")
    add_fill_trace(x4, x5, "PHIT", "#000000")

    depth_min = track.window_top if track.window_enabled and track.window_top is not None else config.view_depth_min
    depth_max = (
        (track.window_top + track.window_size)
        if track.window_enabled and track.window_size is not None and track.window_top is not None
        else config.view_depth_max
    )

    fig.update_xaxes(
        range=[0, 1],
        row=row,
        col=col,
        showgrid=True,
        zeroline=False,
    )

    fig.update_yaxes(
        range=[depth_max, depth_min],
        row=row,
        col=col,
        title="DEPTH",
        title_font=dict(color="black"),
        tickfont=dict(color="black"),
        showgrid=True
    )

    return fig