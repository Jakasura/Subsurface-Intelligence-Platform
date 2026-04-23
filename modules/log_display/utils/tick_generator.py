# utils/tick_generator.py

import math
from typing import List


# -----------------------------------------------------
# LINEAR TICKS
# -----------------------------------------------------

def generate_linear_ticks(
    min_val: float,
    max_val: float,
    n_ticks: int = 5
) -> List[float]:

    if min_val == max_val:
        return [min_val]

    step = (max_val - min_val) / (n_ticks - 1)
    return [min_val + i * step for i in range(n_ticks)]


# -----------------------------------------------------
# LOG TICKS
# -----------------------------------------------------

def generate_log_ticks(
    min_val: float,
    max_val: float
) -> List[float]:

    if min_val <= 0:
        raise ValueError("Log scale requires positive values")

    min_exp = int(math.floor(math.log10(min_val)))
    max_exp = int(math.ceil(math.log10(max_val)))

    return [10 ** exp for exp in range(min_exp, max_exp + 1)]