import pandas as pd
import numpy as np
from typing import List, Dict, Optional

# =========================
# 1️⃣ Bulk Volume Water (BVW)
# =========================
def calc_bvw(
    df: pd.DataFrame,
    phie_col: str,
    sw_col: str,
    new_col: str = "BVW",
    validate: bool = True
) -> pd.Series:
    """
    Calculate Bulk Volume Water (BVW)
    BVW = PHIE * SW

    Parameters
    ----------
    df : pd.DataFrame
    phie_col : str
    sw_col : str
    new_col : str
    validate : bool, if True, mask invalid values outside 0-1

    Returns
    -------
    pd.Series
    """
    if phie_col not in df.columns:
        raise ValueError(f"{phie_col} not found")
    if sw_col not in df.columns:
        raise ValueError(f"{sw_col} not found")
    
    bvw = df[phie_col] * df[sw_col]
    
    if validate:
        bvw = bvw.mask((bvw < 0) | (bvw > 1), np.nan)
    
    df[new_col] = bvw
    return df[new_col]