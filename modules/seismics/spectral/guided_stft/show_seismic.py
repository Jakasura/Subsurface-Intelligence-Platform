def show_seismic(cube, il, xl, t, header):

    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    n_il, n_xl, n_t = cube.shape

    inlines = np.asarray(header.get("inlines", np.arange(n_il)))
    xlines  = np.asarray(header.get("crosslines", np.arange(n_xl)))

    dt = header.get("sample_interval_ms", 1)
    times = np.arange(n_t) * dt

    view_type = st.radio(
        "View",
        ["Inline", "Crossline"],
        horizontal=True,
        key="wiggle_view"
    )

    # ======================================
    # SELECT SECTION
    # ======================================
    if view_type == "Inline":

        data = cube[il, :, :]  # (XL, T)
        x_vals = xlines
        event_x = xlines[xl]

        title = f"Inline {inlines[il]}"
        x_label = "Crossline"

    else:

        data = cube[:, xl, :]  # (IL, T)
        x_vals = inlines
        event_x = inlines[il]

        title = f"Crossline {xlines[xl]}"
        x_label = "Inline"

    y_vals = times
    event_y = times[t]

    # ======================================
    # BASE IMAGE
    # ======================================
    vm = np.percentile(data, 99)

    fig = go.Figure(go.Heatmap(
        z=data.T,
        x=x_vals,
        y=y_vals,
        colorscale="RdBu",
        reversescale=True,
        zmin=-vm,
        zmax=vm
    ))

    # ======================================
    # 🔥 WIGGLE TRACE (KEY FEATURE)
    # ======================================
    trace = cube[il, xl, :]  # selected trace

    # normalize wiggle
    wiggle = trace / (np.max(np.abs(trace)) + 1e-8)

    # scale supaya tidak terlalu besar
    wiggle_scale = (x_vals.max() - x_vals.min()) * 0.02

    wiggle_x = event_x + wiggle * wiggle_scale
    wiggle_y = y_vals

    fig.add_trace(go.Scatter(
        x=wiggle_x,
        y=wiggle_y,
        mode="lines",
        line=dict(color="black", width=2),
        name="Wiggle"
    ))

    # ======================================
    # EVENT MARKER
    # ======================================
    fig.add_trace(go.Scatter(
        x=[event_x],
        y=[event_y],
        mode="markers",
        marker=dict(
            color="yellow",
            size=12,
            symbol="x",
            line=dict(color="black", width=1)
        ),
        name="Event"
    ))

    # crosshair
    fig.add_vline(x=event_x, line_dash="dot", line_color="yellow")
    fig.add_hline(y=event_y, line_dash="dot", line_color="yellow")

    # ======================================
    # LAYOUT
    # ======================================
    fig.update_layout(
        title=title,
        xaxis_title=x_label,
        yaxis_title="Time (ms)",
        height=600
    )

    fig.update_yaxes(autorange="reversed")
    aspect_ratio = len(x_vals) / len(y_vals)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/2)
    st.plotly_chart(fig, use_container_width=True)