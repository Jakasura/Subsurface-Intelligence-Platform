import numpy as np

def ensure_depth_m(df, depth, unit):
    if "Depth_m" not in df.columns:
        df["Depth_m"] = depth_to_meter(depth, unit)
    return df
    
def detect_depth_column(df):
    candidates = [
        "DEPT",
        "DEPTH",
        "Depth",
        "MD",
        "TVD",
        "DEPTT"
    ]

    # exact match dulu
    for c in candidates:
        if c in df.columns:
            return c

    # fallback: case-insensitive match
    lower_map = {col.lower(): col for col in df.columns}
    for c in candidates:
        if c.lower() in lower_map:
            return lower_map[c.lower()]

    raise ValueError("No depth column found in LAS file")
    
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