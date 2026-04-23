from utils.state_manager import _get_state
import numpy as np
import pandas as pd

def build_crossplot_hover(df_plot, config):
    hover_cols = [c for c in df_plot.columns if c not in ["__X__", "__Y__"]]

    state = _get_state()
    unit_map = state["meta"].get("curve_unit_map", {})

    precision = getattr(config, "hover_precision", 2)
    depth_precision = 2

    depth_unit_raw = getattr(config, "depth_unit", "")
    depth_unit = f" {depth_unit_raw}" if depth_unit_raw else ""

    def get_unit_safe(col):
        return (
            unit_map.get(col)
            or unit_map.get(col.upper())
            or unit_map.get(col.replace("DEPTH", "DEPT"))
            or ""
        )

    # ===============================
    # CUSTOMDATA
    # ===============================
    clean_arrays = []

    for c in hover_cols:
        col_data = df_plot[c]

        # kalau dataframe → ambil kolom pertama
        if isinstance(col_data, pd.DataFrame):
            col_data = col_data.iloc[:, 0]

        arr = col_data.values

        # flatten kalau masih (N,1)
        if arr.ndim > 1:
            arr = arr.reshape(-1)

        clean_arrays.append(arr)

    # pastikan semua panjang sama
    min_len = min(len(a) for a in clean_arrays)
    clean_arrays = [a[:min_len] for a in clean_arrays]

    customdata = np.stack(clean_arrays, axis=-1)

    # ===============================
    # ALIGNMENT (MONOSPACE)
    # ===============================
    labels = []
    for col in hover_cols:
        if col.upper() in ["DEPTH", "DEPT"]:
            labels.append("Depth")
        else:
            labels.append(col)

    max_len = max(len(l) for l in labels)

    # ===============================
    # BUILD HOVER LINES
    # ===============================
    hover_lines = []
    depth_line = None

    for i, col in enumerate(hover_cols):

        if col.upper() in ["DEPTH", "DEPT"]:
            label = "Depth".ljust(max_len)
            depth_line = (
                f"<b><span style='font-family:monospace'>{label}</span></b>"
                f" : %{{customdata[{i}]:.{depth_precision}f}}{depth_unit}"
            )
        else:
            label = col.ljust(max_len)

            unit_val = get_unit_safe(col)
            unit = f" {unit_val}" if unit_val else ""

            hover_lines.append(
                f"<b><span style='font-family:monospace'>{label}</span></b>"
                f" : %{{customdata[{i}]:.{precision}f}}{unit}"
            )

    # kasih 1 spasi antara depth & curve
    if depth_line:
        hover_lines = [depth_line, ""] + hover_lines

    hovertemplate = "<br>".join(hover_lines) + "<extra></extra>"

    return customdata, hovertemplate, hover_cols