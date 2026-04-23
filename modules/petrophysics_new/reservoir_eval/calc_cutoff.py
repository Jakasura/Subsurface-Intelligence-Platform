import pandas as pd


# =========================
# 2️⃣ Net flags (Sand, Reservoir, Pay)
# =========================
def calc_net_flags(
    df: pd.DataFrame,
    vsh_col: str,
    phie_col: str,
    sw_col: str,
    bvw_col: str,
    vsh_cutoff: float = 0.35,
    phie_cutoff: float = 0.1,
    sw_cutoff: float = 0.6,
    bvw_cutoff: float = 0.07
) -> pd.DataFrame:
    """
    Calculate NET_SAND_FLAG, NET_RES_FLAG, NET_PAY_FLAG
    Returns DataFrame of 0/1 flags
    """
    for col in [vsh_col, phie_col, sw_col, bvw_col]:
        if col not in df.columns:
            raise ValueError(f"{col} not found")

    net_sand = (df[vsh_col] < vsh_cutoff)
    net_res = net_sand & (df[phie_col] > phie_cutoff)
    net_pay = net_res & (df[sw_col] < sw_cutoff) & (df[bvw_col] < bvw_cutoff)

    return pd.DataFrame({
        "NET_SAND_FLAG": net_sand.astype(int),
        "NET_RES_FLAG": net_res.astype(int),
        "NET_PAY_FLAG": net_pay.astype(int)
    })