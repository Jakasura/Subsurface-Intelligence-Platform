def triple_combo(
    fig,
    plot_df,
    depth_col,
    gr_col,
    res_col,
    nphi_col,
    rhob_col,
    min_depth,
    max_depth,
    sand_GR_line=60,
    row=3,
    col_offset=0
):
    import numpy as np
    import plotly.graph_objects as go

    depth = plot_df[depth_col]

    # =====================================================
    # TRACK 1 — GR with Sand Baseline
    # =====================================================

    gr_vals = plot_df[gr_col]

    # GR curve
    fig.add_trace(
        go.Scatter(
            x=gr_vals,
            y=depth,
            mode="lines",
            line=dict(color="black", width=2),
            name="GR",
            showlegend=False
        ),
        row=row,
        col=1 + col_offset
    )

    # Sand fill (gold)
    fig.add_trace(
        go.Scatter(
            x=np.where(gr_vals <= sand_GR_line, gr_vals, sand_GR_line),
            y=depth,
            fill="tozerox",
            fillcolor="gold",
            line=dict(width=0),
            showlegend=False
        ),
        row=row,
        col=1 + col_offset
    )

    # Shale fill (lime)
    fig.add_trace(
        go.Scatter(
            x=np.where(gr_vals > sand_GR_line, gr_vals, sand_GR_line),
            y=depth,
            fill="tozerox",
            fillcolor="lime",
            line=dict(width=0),
            showlegend=False
        ),
        row=row,
        col=1 + col_offset
    )

    fig.update_yaxes(autorange="reversed", row=row, col=1 + col_offset)

    # =====================================================
    # TRACK 2 — Resistivity (Log Scale)
    # =====================================================

    fig.add_trace(
        go.Scatter(
            x=plot_df[res_col],
            y=depth,
            mode="lines",
            line=dict(color="green", width=2),
            name="Resistivity",
            showlegend=False
        ),
        row=row,
        col=2 + col_offset
    )

    fig.update_xaxes(type="log", row=row, col=2 + col_offset)
    fig.update_yaxes(autorange="reversed", row=row, col=2 + col_offset)

    # =====================================================
    # TRACK 3 — NPHI + RHOB Separation Fill
    # =====================================================

    nphi_vals = plot_df[nphi_col]
    rhob_vals = plot_df[rhob_col]

    # NPHI (reverse axis)
    fig.add_trace(
        go.Scatter(
            x=nphi_vals,
            y=depth,
            mode="lines",
            line=dict(color="blue", width=2),
            name="NPHI",
            showlegend=False
        ),
        row=row,
        col=3 + col_offset
    )

    fig.update_xaxes(autorange="reversed", row=row, col=3 + col_offset)

    # RHOB overlay
    fig.add_trace(
        go.Scatter(
            x=rhob_vals,
            y=depth,
            mode="lines",
            line=dict(color="red", width=2),
            name="RHOB",
            showlegend=False
        ),
        row=row,
        col=3 + col_offset
    )

    # =====================================================
    # Hydrocarbon vs Water Separation
    # =====================================================

    mask_hc = rhob_vals > nphi_vals

    # Hydrocarbon (orange)
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([nphi_vals, rhob_vals[::-1]]),
            y=np.concatenate([depth, depth[::-1]]),
            fill="toself",
            fillcolor="rgba(255,165,0,0.4)",
            line=dict(width=0),
            showlegend=False
        ),
        row=row,
        col=3 + col_offset
    )

    # Water (blue)
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([nphi_vals, rhob_vals[::-1]]),
            y=np.concatenate([depth, depth[::-1]]),
            fill="toself",
            fillcolor="rgba(0,0,255,0.3)",
            line=dict(width=0),
            showlegend=False
        ),
        row=row,
        col=3 + col_offset
    )