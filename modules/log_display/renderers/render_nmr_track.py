import numpy as np
import plotly.graph_objects as go

def render_nmr_track(
    fig,
    df,
    track,
    depth,
    row,
    col
):

    t2 = df[track.nmr_t2_col]

    # normalize
    t2 = np.log10(t2) if track.nmr_log_scale else t2

    # simple heat representation (basic version)
    fig.add_trace(
        go.Scatter(
            x=t2,
            y=depth,
            mode="markers",
            marker=dict(
                color=t2,
                colorscale=track.nmr_colormap,
                size=3,
                showscale=True,
                colorbar=dict(title="T2")
            ),
            name="NMR T2"
        ),
        row=row,
        col=col
    )

    # cutoff line visualization
    if track.nmr_t2_cutoff:

        fig.add_vline(
            x=np.log10(track.nmr_t2_cutoff) if track.nmr_log_scale else track.nmr_t2_cutoff,
            line_dash="dash",
            line_color="white",
            row=row,
            col=col
        )