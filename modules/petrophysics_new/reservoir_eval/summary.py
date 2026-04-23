import pandas as pd
from typing import List, Dict, Optional


# =========================
# 5️⃣ Summary (net pay, avg PHIE, avg SW, NTG)
# =========================
def calc_summary(
    df: pd.DataFrame,
    depth_col: str,
    phie_col: str,
    sw_col: str,
    flag_col: str = "NET_PAY_FLAG"
) -> pd.DataFrame:
    """
    Summarize key metrics for net pay
    """
    df_net = df[df[flag_col] == 1]
    
    gross_thick = df[depth_col].max() - df[depth_col].min() if not df.empty else 0
    net_thick = df_net[depth_col].diff().abs().sum() if not df_net.empty else 0
    avg_phie = df_net[phie_col].mean() if not df_net.empty else 0
    avg_sw = df_net[sw_col].mean() if not df_net.empty else 0
    count_samples = len(df_net)
    ntg = net_thick / gross_thick if gross_thick > 0 else 0

    result = {
        "gross_thickness": gross_thick,
        "net_thickness": net_thick,
        "ntg": ntg,
        "avg_phie": avg_phie,
        "avg_sw": avg_sw,
        "count_samples": count_samples
    }

    return pd.DataFrame(list(result.items()), columns=["metric", "value"])