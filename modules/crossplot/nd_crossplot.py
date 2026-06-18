from modules.crossplot.crossplot_helpers import _get_curve_unit
import numpy as np
import plotly.graph_objects as go



# =========================================================
# UNIT HELPERS
# =========================================================
def _is_neutron_percent_unit(unit):
    """
    Detect neutron porosity unit requiring normalization.

    Supported:
    - %
    - pu
    - p.u
    - porosity unit

    Returns True if conversion to v/v needed.
    """

    if not unit:
        return False

    unit = str(unit).strip().lower()

    percent_aliases = [
        "%",
        "percent",
        "percentage",
        "pu",
        "p.u",
        "porosity unit"
    ]

    return any(alias in unit for alias in percent_aliases)


def normalize_neutron_values(values, neutron_unit=None):
    """
    Normalize neutron porosity to v/v.

    Logic:
    1. If unit explicitly says % / PU → normalize
    2. Else auto-detect using value range
    3. If already v/v → keep unchanged

    Returns
    -------
    normalized_values : ndarray
    was_normalized : bool
    normalization_reason : str
    """

    values = np.asarray(values, dtype=float)

    # -----------------------------------------
    # UNIT-BASED DETECTION
    # -----------------------------------------
    if _is_neutron_percent_unit(neutron_unit):

        return (
            values / 100.0,
            True,
            f"Unit '{neutron_unit}' detected as PU/%"
        )

    # -----------------------------------------
    # RANGE-BASED AUTO DETECTION
    # fallback if unit missing/unknown
    # -----------------------------------------
    max_val = np.nanmax(values)

    # typical neutron in PU/% range
    if max_val > 1.5:

        return (
            values / 100.0,
            True,
            "Auto-detected PU/% from value range"
        )

    # already v/v
    return (
        values,
        False,
        "Already in v/v"
    )


# =========================================================
# ND TEMPLATE
# =========================================================
def add_nd_template_backup_vv(
    fig,
    denfl=1.0,
    neutron_curve=None,
    neutron_data=None,
    show_warning=True
):
    """
    Add classic Neutron–Density template.

    Features
    --------
    - automatic neutron normalization
    - unit detection from state manager
    - safe fallback using value range
    - optional UI warning annotation

    Parameters
    ----------
    fig : plotly figure

    denfl : float
        Fluid density

    neutron_curve : str
        Curve name (ex: NPHI)

    neutron_data : array-like
        Optional neutron values for unit detection

    show_warning : bool
        Show normalization annotation
    """

    # =====================================================
    # DETECT UNIT
    # =====================================================
    neutron_unit = None

    if neutron_curve:
        neutron_unit = _get_curve_unit(neutron_curve)

    was_normalized = False
    reason = "Template uses v/v"

    # =====================================================
    # OPTIONAL AUTO NORMALIZATION CHECK
    # =====================================================
    if neutron_data is not None:

        _, was_normalized, reason = normalize_neutron_values(
            neutron_data,
            neutron_unit
        )

    # =====================================================
    # TEMPLATE ALWAYS BUILT IN v/v
    # =====================================================
    lsX = np.arange(0, 0.55, 0.05)

    ssCnlX = [
        np.roots([0.222, 1.021, 0.039 - p])[1]
        for p in lsX
    ]

    dolCnlX = [
        np.roots([1.40, 0.389, -0.01259 - p])[1]
        for p in lsX
    ]

    densma_Ls = 2.71
    densma_Ss = 2.65
    densma_Dol = 2.87

    denLs = (
        (denfl - densma_Ls) * lsX
        + densma_Ls
    )

    denSs = (
        (denfl - densma_Ss) * lsX
        + densma_Ss
    )

    denDol = (
        (denfl - densma_Dol) * lsX
        + densma_Dol
    )

    # =====================================================
    # SANDSTONE
    # =====================================================
    fig.add_trace(
        go.Scatter(
            x=ssCnlX,
            y=denSs,
            mode="lines+markers",
            name="Sandstone",
            line=dict(
                color="blue",
                width=2
            )
        )
    )

    # =====================================================
    # LIMESTONE
    # =====================================================
    fig.add_trace(
        go.Scatter(
            x=lsX,
            y=denLs,
            mode="lines+markers",
            name="Limestone",
            line=dict(
                color="green",
                width=2
            )
        )
    )

    # =====================================================
    # DOLOMITE
    # =====================================================
    fig.add_trace(
        go.Scatter(
            x=dolCnlX,
            y=denDol,
            mode="lines+markers",
            name="Dolomite",
            line=dict(
                color="red",
                width=2
            )
        )
    )

    # =====================================================
    # OPTIONAL WARNING / INFO
    # =====================================================
    if show_warning:

        if was_normalized:

            warning_text = (
                "⚠️ Neutron porosity detected as "
                "PU/% and normalized to v/v"
            )

            warning_color = "#f59e0b"

        else:

            warning_text = (
                "ℹ️ Neutron porosity already in v/v "
                "(no normalization applied)"
            )

            warning_color = "#22c55e"

        fig.add_annotation(
            text=warning_text,
            xref="paper",
            yref="paper",
            x=0.01,
            y=1.08,
            showarrow=False,
            font=dict(
                size=11,
                color=warning_color
            ),
            bgcolor="rgba(15,23,42,0.85)",
            bordercolor=warning_color,
            borderwidth=1,
            borderpad=4
        )

    return fig


def build_axis_label(curve_name):
    unit = _get_curve_unit(curve_name)

    if unit:
        return f"{curve_name} ({unit})"

    return curve_name

# =========================================================
# ND TEMPLATE
# =========================================================
def add_nd_template(
    fig,
    denfl=1.0,
    neutron_curve=None,
    neutron_data=None,
    show_warning=True,
    color_by=None,
    colormap="Viridis"
):
    """
    Add classic Neutron–Density template.

    Standard:
    ----------
    - Display neutron porosity in PU (%)
    - No conversion to v/v
    - Compatible with LAS data stored in PU
    - Keeps existing API and warning support
    """

    # =====================================================
    # DETECT UNIT
    # =====================================================
    neutron_unit = None

    if neutron_curve:
        neutron_unit = _get_curve_unit(neutron_curve)

    # =====================================================
    # INFO MESSAGE
    # =====================================================
    info_text = "Using Neutron Porosity in PU (%)"

    if neutron_unit:
        info_text += f" | Unit: {neutron_unit}"

    # =====================================================
    # TEMPLATE CALCULATION DOMAIN
    # INTERNAL EQUATIONS STILL USE FRACTIONAL POROSITY
    # =====================================================
    lsX_vv = np.arange(0.0, 0.55, 0.05)

    ssCnlX_vv = [
        np.roots([0.222, 1.021, 0.039 - p])[1]
        for p in lsX_vv
    ]

    dolCnlX_vv = [
        np.roots([1.40, 0.389, -0.01259 - p])[1]
        for p in lsX_vv
    ]

    # =====================================================
    # CONVERT TEMPLATE X AXIS TO PU (%)
    # =====================================================
    lsX = lsX_vv * 100.0

    ssCnlX = np.asarray(ssCnlX_vv) * 100.0

    dolCnlX = np.asarray(dolCnlX_vv) * 100.0

    # =====================================================
    # MATRIX DENSITIES
    # =====================================================
    densma_Ls = 2.71
    densma_Ss = 2.65
    densma_Dol = 2.87

    # =====================================================
    # DENSITY CALCULATIONS
    # IMPORTANT:
    # MUST USE FRACTIONAL POROSITY
    # =====================================================
    denLs = (
        (denfl - densma_Ls) * lsX_vv
        + densma_Ls
    )

    denSs = (
        (denfl - densma_Ss) * lsX_vv
        + densma_Ss
    )

    denDol = (
        (denfl - densma_Dol) * lsX_vv
        + densma_Dol
    )

    # =====================================================
    # SANDSTONE
    # =====================================================
    fig.add_trace(
        go.Scatter(
            x=ssCnlX,
            y=denSs,
            mode="lines+markers",
            name="Sandstone",
            line=dict(
                color="blue",
                width=2
            )
        )
    )

    # =====================================================
    # LIMESTONE
    # =====================================================
    fig.add_trace(
        go.Scatter(
            x=lsX,
            y=denLs,
            mode="lines+markers",
            name="Limestone",
            line=dict(
                color="green",
                width=2
            )
        )
    )

    # =====================================================
    # DOLOMITE
    # =====================================================
    fig.add_trace(
        go.Scatter(
            x=dolCnlX,
            y=denDol,
            mode="lines+markers",
            name="Dolomite",
            line=dict(
                color="red",
                width=2
            )
        )
    )

    # =====================================================
    # ND AXIS TITLE
    # =====================================================
    # fig.update_xaxes(
    #     title="Neutron Porosity (PU)"
    # )

    # =====================================================
    # OPTIONAL INFO ANNOTATION
    # =====================================================
    # if show_warning:

    #     fig.add_annotation(
    #         text=f"ℹ️ {info_text}",
    #         xref="paper",
    #         yref="paper",
    #         x=0.01,
    #         y=1.08,
    #         showarrow=False,
    #         font=dict(
    #             size=11,
    #             color="#22c55e"
    #         ),
    #         bgcolor="rgba(15,23,42,0.85)",
    #         bordercolor="#22c55e",
    #         borderwidth=1,
    #         borderpad=4
    #     )

    return fig