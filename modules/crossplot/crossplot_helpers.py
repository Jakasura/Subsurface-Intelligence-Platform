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