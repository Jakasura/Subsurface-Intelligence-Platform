import numpy as np

def ensure_depth_m(df, depth, unit):
    if "Depth_m" not in df.columns:
        df["Depth_m"] = depth_to_meter(depth, unit)
    return df
    
def detect_depth_column(df):

    candidates = [
        "DEPTH",
        "DEPT",
        "MD",
        "TVD",
        "TVDSS"
    ]

    # check columns
    for c in df.columns:
        if str(c).upper() in candidates:
            return c

    # check index
    if df.index.name:
        if str(df.index.name).upper() in candidates:
            return df.index.name

    return None
    
def normalize_depth(depth, unit):
    if unit.lower() == "ft":
        return depth_to_meter(depth, "ft")
    elif unit.lower() == "m":
        return depth
    else:
        raise ValueError("Unknown depth unit")

def detect_las_depth_unit(depth):
    dmax = np.nanmax(depth)

    # heuristic industry standard
    if dmax > 5000:
        return "ft"
    else:
        return "m"