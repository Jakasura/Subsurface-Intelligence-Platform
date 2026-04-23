import pandas as pd
from typing import List, Dict, Optional

# =========================
# 4️⃣ Percentiles
# =========================
def calc_percentiles(
    df: pd.DataFrame,
    columns: List[str],
    percentiles: List[int] = [10, 30, 50, 70, 90],
    interpolation: str = "linear"
) -> pd.DataFrame:
    """
    Calculate percentiles for selected columns
    """
    result = {}
    pct_values = [p / 100 for p in percentiles]

    for col in columns:
        if col not in df.columns:
            continue
        result[col] = df[col].quantile(pct_values, interpolation=interpolation).values

    pct_df = pd.DataFrame(result, index=percentiles)
    pct_df.index.name = "Percentile"
    return pct_df.reset_index()
