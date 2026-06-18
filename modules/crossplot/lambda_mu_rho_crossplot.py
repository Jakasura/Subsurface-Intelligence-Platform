from modules.crossplot.crossplot_helpers import build_colorbar, prepare_crossplot_df
from modules.crossplot.crossplot_helpers import _get_curve_unit, _get_curve
import numpy as np
import plotly.graph_objects as go

from modules.crossplot.hover_function import build_crossplot_hover

def lambda_mu_rho_crossplot(
    df,
    config,
    mu_rho_col="MU_RHO",
    lambda_rho_col="LAMBDA_RHO",
    color_by=None,
    colormap="Viridis",
    title="LambdaRho vs MuRho Crossplot",
    x_range=None,
    y_range=None,
    show_grid=True,
    regression=False,
    regression_type="Linear",
    poly_order=2,
):
    """
    Crossplot LambdaRho vs MuRho

    Requires curves already available in dataframe:
        MU_RHO
        LAMBDA_RHO
    """

    df = df.copy()

    x = _get_curve(df, mu_rho_col)
    y = _get_curve(df, lambda_rho_col)

    if x is None or y is None:
        raise ValueError(
            f"Missing curves. Required: {mu_rho_col}, {lambda_rho_col}"
        )

    fig = go.Figure()

    df_plot = df.copy()

    df_plot = prepare_crossplot_df(
        df,
        mu_rho_col,
        lambda_rho_col,
        color_by
    )

    df_plot["__X__"] = df_plot[mu_rho_col]
    df_plot["__Y__"] = df_plot[lambda_rho_col]

    customdata, hovertemplate, hover_cols = build_crossplot_hover(df_plot,config)

    # color logic
    if color_by and color_by in df.columns:
        marker_dict = dict(
            color=df_plot[color_by],
            colorscale=colormap,
            showscale=True,
            size=6,
            opacity=0.75,
            colorbar=build_colorbar(color_by)
        )
    else:
        marker_dict = dict(
            size=6,
            opacity=0.75
        )

    fig.add_trace(
        go.Scatter(
            x=df_plot[mu_rho_col],
            y=df_plot[lambda_rho_col],
            mode="markers",
            marker=marker_dict,
            name="Data",
            customdata=customdata,
            hovertemplate=hovertemplate
        )
    )

    if regression:

        reg_df = df_plot[[mu_rho_col, lambda_rho_col]].dropna()

        if len(reg_df) > 2:

            x_reg = reg_df[mu_rho_col].values
            y_reg = reg_df[lambda_rho_col].values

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
    fig.update_layout(meta=dict(hover_cols=hover_cols))
    lambda_unit = _get_curve_unit(lambda_rho_col)
    mu_unit = _get_curve_unit(mu_rho_col)
    x_title = (
        f"Lambda/Rho [{lambda_unit}]"
        if lambda_unit
        else lambda_rho_col
    )

    y_title = (
        f"Mu/Rho [{mu_unit}]"
        if mu_unit
        else mu_rho_col
    )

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