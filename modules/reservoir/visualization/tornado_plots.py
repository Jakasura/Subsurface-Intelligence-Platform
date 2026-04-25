import plotly.graph_objects as go

def plot_tornado(df, scenario_name, column="oil"):

    corr_df = df.corr(method="spearman", numeric_only=True)

    if column not in corr_df.columns:
        return None  # or empty fig safely

    corr = corr_df[column].drop(labels=[column], errors="ignore")

    corr = corr.reindex(corr.abs().sort_values().index)

    colors = ["#ef4444" if v < 0 else "#22c55e" for v in corr]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=corr.values,
        y=corr.index,
        orientation="h",
        marker=dict(color=colors),
        text=[f"{v:.2f}" for v in corr.values],
        textposition="outside"
    ))

    # 🔥 zero line
    fig.add_vline(x=0, line_color="white", opacity=0.3)

    # 🔥 TITLE DINAMIS
    title = f"Sensitivity (Correlation with {column.upper()}) - {scenario_name}"

    fig.update_layout(
        title=dict(
            # text="Sensitivity (Correlation with OIIP)",
            text=title,
            x=0.5,
            xanchor="center",
            font=dict(size=16, color="#ef4444")
        ),

        xaxis=dict(
            title=dict(
                text="Correlation",
                font=dict(size=14, color="white")
            ),
            tickfont=dict(size=14, color="white")
        ),

        yaxis=dict(
            title=dict(
                text="Parameter",
                font=dict(size=14, color="white")
            ),
            tickfont=dict(size=14, color="white")
        ),

        height=500,
        width=750,

        margin=dict(l=40, r=20, t=50, b=40),

        template="plotly_dark",
        showlegend=False
    )

    return fig