# utils/header_html_builder.py

from typing import List
from core.config_models import CurveConfig, LithologyEntry
from utils.color_utils import get_contrast_color


# -----------------------------------------------------
# CURVE HEADER HTML
# -----------------------------------------------------

def build_curve_header_html(curves: List[CurveConfig]) -> str:

    html_parts = []

    for curve in curves:
        text_color = get_contrast_color(curve.color)

        html_parts.append(
            f"""
            <div style="
                background:{curve.color};
                color:{text_color};
                padding:2px;
                font-size:11px;
                text-align:center;
            ">
                {curve.name} ({curve.unit})
            </div>
            """
        )

    return "".join(html_parts)


# -----------------------------------------------------
# LITHOLOGY HEADER HTML
# -----------------------------------------------------

def build_lithology_header_html(
    lithologies: List[LithologyEntry]
) -> str:

    html_parts = []

    for lith in lithologies:
        text_color = get_contrast_color(lith.color)

        html_parts.append(
            f"""
            <div style="
                background:{lith.color};
                color:{text_color};
                padding:2px;
                font-size:11px;
                text-align:center;
            ">
                {lith.name}
            </div>
            """
        )

    return "".join(html_parts)