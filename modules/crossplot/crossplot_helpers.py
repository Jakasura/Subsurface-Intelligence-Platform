from utils.state_manager import _get_state


def prepare_crossplot_df(
    df,
    x_col,
    y_col,
    color_by=None
):
    cols = [x_col, y_col]

    if color_by and color_by in df.columns:
        cols.append(color_by)

    if "DEPTH" in df.columns:
        cols.append("DEPTH")

    return df[cols].dropna().copy()

def _get_curve(df, col_name):
    """
    Safely get curve from dataframe.
    Returns None if curve not available.
    """
    if col_name is None:
        return None
        
    if col_name not in df.columns:
        return None
        
    return df[col_name]


def _get_curve_unit(curve_name):
    """
    Get curve unit safely from state manager.
    """

    state = _get_state()

    unit_map = state["meta"].get("curve_unit_map", {})

    return (
        unit_map.get(curve_name)
        or unit_map.get(curve_name.upper())
        or unit_map.get(curve_name.lower())
        or ""
    )

# utils/plotly_helpers.py

def apply_log_grid(fig, x_log=False, y_log=False):

    if x_log:
        fig.update_xaxes(
            type="log",
            showgrid=True,
            minor=dict(
                ticks="inside",
                showgrid=True
            )
        )

    if y_log:
        fig.update_yaxes(
            type="log",
            showgrid=True,
            minor=dict(
                ticks="inside",
                showgrid=True
            )
        )

    return fig


def build_colorbar(color_by):
    """
    Standard colorbar for all crossplots.
    """

    if not color_by:
        return None

    unit = _get_curve_unit(color_by)

    title = (
        f"{color_by} [{unit}]"
        if unit
        else color_by
    )

    return dict(
        title=dict(
            text=title,
            side="top"
        ),
        thickness=18,
        len=0.85
    )