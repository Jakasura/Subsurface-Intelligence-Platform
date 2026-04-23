import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ======================================================
# CREATE MULTI-TRACK LOG PLOT (FOR PETROPHYSICS)
# ======================================================
def create_log_plot(df, tracks_dict, title="Log Plot", x_ranges=None, spacing=0.1,
                    plot_bgcolor="rgba(30,41,59,0.6)",   # warna area plot
                    paper_bgcolor="rgba(33, 60, 81, 1)",  # warna luar plot
                    font_color="#f8fafc",                 # warna font / label
                    grid_color="rgba(255,255,255,0.2)"    # warna grid x & y
                   ):
    """
    Create multi-track log plot (horizontal tracks) using Plotly.
    Each track is plotted side-by-side.
    x_ranges: dict {track_name: (xmin, xmax)}
    spacing: space between tracks (0-1)
    
    Additional optional params:
    - plot_bgcolor: color of plot area
    - paper_bgcolor: color of outside plot
    - font_color: color of text / labels
    - grid_color: color of grid lines
    """

    fig = go.Figure()
    n_tracks = len(tracks_dict)
    total_width = 1 - spacing * (n_tracks - 1)
    track_width = total_width / n_tracks

    # Global color palette for curves
    colors = ["#f97316", "#22d3ee", "#10b981", "#eab308",
              "#f43f5e", "#8b5cf6", "#ec4899", "#14b8a6"]
    color_idx = 0  # global index

    for i, (track_name, curves) in enumerate(tracks_dict.items()):
        x0 = i * (track_width + spacing)
        x1 = x0 + track_width

        for curve in curves:
            if curve not in df.columns:
                continue

            fig.add_trace(go.Scatter(
                x=df[curve],
                y=df.index,
                mode='lines',
                name=f"{track_name}: {curve}",
                line=dict(color=colors[color_idx % len(colors)], width=2),
                xaxis=f"x{i+1}",
                yaxis=f"y{i+1}"
            ))
            color_idx += 1  # next curve gets next color

        # Set x-axis and y-axis for each track
        xmin, xmax = (None, None)
        if x_ranges and track_name in x_ranges:
            xmin, xmax = x_ranges[track_name]

        fig.update_layout(**{
            f"xaxis{i+1}": dict(
                domain=[x0, x1],
                title=track_name,
                range=[xmin, xmax] if xmin is not None and xmax is not None else None,
                showgrid=True,         # <-- grid X axis
                gridcolor=grid_color
            ),
            f"yaxis{i+1}": dict(
                autorange='reversed',
                title='Depth',
                showgrid=True,         # <-- grid Y axis
                gridcolor=grid_color
            )
        })

    # Global layout
    fig.update_layout(
        title=title,
        height=400 + n_tracks*150,
        paper_bgcolor=paper_bgcolor,   # <-- ganti warna background luar di sini
        plot_bgcolor=plot_bgcolor,     # <-- ganti warna background area plot di sini
        font=dict(family='Outfit', color=font_color),  # <-- ganti warna font/label
        showlegend=True
    )

    return fig
