from modules.crossplot.crossplot_helpers import build_colorbar, prepare_crossplot_df
import numpy as np
import plotly.graph_objects as go
from utils.state_manager import _get_state
from .hover_function import build_crossplot_hover
from modules.crossplot.crossplot_helpers import _get_curve_unit, _get_curve

def ai_vpvs_crossplot(
    df,
    config,
    ai_col="AI",
    vpvs_col="VPVS",
    color_by=None,
    colormap="Viridis",
    title="AI vs Vp/Vs Crossplot",
    x_range=None,
    y_range=None,
    show_grid=True,
    regression=False,
    regression_type="Linear",
    poly_order=2,
):
    """
    Crossplot AI vs VPVS

    Requires curves already available in dataframe:
        AI
        VPVS
    """

    df = df.copy()

    x = _get_curve(df, vpvs_col)
    y = _get_curve(df, ai_col)

    if x is None or y is None:
        raise ValueError(
            f"Missing curves. Required: {ai_col}, {vpvs_col}"
        )

    fig = go.Figure()

    df_plot = df.copy()

    # tambahin DEPTH kalau ada
    df_plot = prepare_crossplot_df(
        df,
        vpvs_col,
        ai_col,
        color_by
    )

    df_plot["__X__"] = df_plot[vpvs_col]
    df_plot["__Y__"] = df_plot[ai_col]

    customdata, hovertemplate, hover_cols = build_crossplot_hover(df_plot, config)

    # color logic
    if color_by and color_by in df.columns:
        marker_dict = dict(
            color=df_plot[color_by],
            colorscale=colormap,
            showscale=True,
            size=6,
            opacity=0.7,
            colorbar=build_colorbar(color_by)
        )
    else:
        marker_dict = dict(
            size=6,
            opacity=0.7
        )

    fig.add_trace(
        go.Scatter(
            x=df_plot[vpvs_col],
            y=df_plot[ai_col],
            mode="markers",
            marker=marker_dict,
            name="Data",
            customdata=customdata,
            hovertemplate=hovertemplate
        )
    )

    if regression:

        reg_df = df_plot[[vpvs_col, ai_col]].dropna()

        if len(reg_df) > 2:

            x_reg = reg_df[vpvs_col].values
            y_reg = reg_df[ai_col].values

            if regression_type == "Linear":

                coeffs = np.polyfit(x_reg, y_reg, 1)

                x_fit = np.linspace(
                    x_reg.min(),
                    x_reg.max(),
                    200
                )

                y_fit = np.polyval(coeffs, x_fit)

                fig.add_trace(
                    go.Scatter(
                        x=x_fit,
                        y=y_fit,
                        mode="lines",
                        name="Linear Regression",
                        line=dict(width=3)
                    )
                )

    ai_unit = _get_curve_unit(ai_col)
    vpvs_unit = _get_curve_unit(vpvs_col)
    x_title = (
        f"Vp/Vs [{vpvs_unit}]"
        if vpvs_unit
        else vpvs_col
    )

    y_title = (
        f"AI [{ai_unit}]"
        if ai_unit
        else ai_col
    )

    fig.update_layout(meta=dict(hover_cols=hover_cols))
    fig.update_xaxes(
        title=x_title,
        showgrid=show_grid,
        range=x_range
    )

    fig.update_yaxes(
        title=y_title,
        showgrid=show_grid,
        range=y_range
    )

    fig.update_layout(
        template="plotly_white",
        title=title,
        height=650,
        margin=dict(l=40, r=40, t=60, b=40)
    )

    return fig