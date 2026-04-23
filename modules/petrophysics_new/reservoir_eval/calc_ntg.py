import pandas as pd
from typing import List, Dict, Optional

# =========================
# 3️⃣ NTG calculation
# =========================
def calc_ntg(
    df: pd.DataFrame,
    depth_col: str,
    flag_col: str = "NET_PAY_FLAG",
    sort_depth: bool = True
) -> Dict[str, float]:
    """
    Calculate Net-to-Gross ratio (NTG)
    Returns dict with gross_thickness, net_thickness, ntg
    """
    if flag_col not in df.columns:
        raise ValueError(f"{flag_col} not found")
    if sort_depth:
        df = df.sort_values(depth_col)

    gross = df[depth_col].max() - df[depth_col].min()
    net_thickness = df[df[flag_col] == 1][depth_col].diff().abs().sum()

    ntg = net_thickness / gross if gross > 0 else 0

    return {
        "gross_thickness": gross,
        "net_thickness": net_thickness,
        "ntg": ntg
    }