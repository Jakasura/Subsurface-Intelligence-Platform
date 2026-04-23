def safe_curve(df, col):
    if col is None:
        return None
    if col not in df.columns:
        return None
    return col


def safe_curves(df, cols):
    return [c for c in cols if c in df.columns]