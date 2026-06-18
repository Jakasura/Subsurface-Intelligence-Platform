import numpy as np
import pandas as pd
import streamlit as st

# =========================================================
# STANDARD INTERNAL UNITS
# =========================================================
STANDARD_UNITS = {
    "GR": "API",
    "RHOB": "g/cc",

    "NPHI": "v/v",
    "PHI": "v/v",
    "PHIT": "v/v",
    "PHIE": "v/v",
    "SW": "v/v",
    "BVW": "v/v",
    "VSH": "v/v",

    "DT": "us/ft",

    "RT": "ohm.m",
    "RSH": "ohm.m",
    "RW": "ohm.m",

    "T2": "ms",

    "PERM": "mD",

    "DEPTH": "m",
}

# =========================================================
# UNIT ALIASES
# =========================================================

UNIT_ALIASES = {

    # ---------------- Density ----------------
    "g/cc": [
        "g/cc",
        "g/cm3",
        "g/cm^3",
        "g/cm³",
        "gcc",
        "gm/cc",
    ],

    "kg/m3": [
        "kg/m3",
        "kg/m^3",
        "kg/m³",
    ],

    # ---------------- Sonic ----------------
    "us/ft": [
        "us/ft",
        "µs/ft",
    ],

    "ft/us": [
        "ft/us",
    ],

    "us/m": [
        "us/m",
        "µs/m",
    ],

    "ms/m": [
        "ms/m",
    ],

    "s/m": [
        "s/m",
    ],

    # ---------------- Porosity ----------------
    "v/v": [
        "v/v",
        "fraction",
        "unitless",
        "decimal",
        "frac",
        "vfrac",
    ],

    "%": [
        "%",
        "percent",
        "porosity unit",
        "pct",
    ],

    "pu": [
        "pu",
        "p.u.",
    ],

    # ---------------- Resistivity ----------------
    "ohm.m": [
        "ohm.m",
        "ohm-m",
        "ohmm",
        "ohm meter",
        "ohm-meter",
        "ohm metre",
        "ohm_m",
        "ohmmetre",
    ],

    "ohm.ft": [
        "ohm.ft",
        "ohm-ft",
        "ohmft",
        "ohm_ft",
    ],

    # ---------------- GR ----------------
    "API": [
        "API",
        "gAPI",
    ],

    # ---------------- T2 ----------------
    "ms": [
        "ms",
        "msec",
        "millisecond",
    ],

    "s": [
        "s",
        "sec",
        "second",
        "seconds",
    ],

    # ---------------- Grain ----------------
    "mm": [
        "mm",
    ],

    "micron": [
        "micron",
        "um",
        "µm",
        "µmeter",
        "micrometer",
    ],
}

ALIAS_LOOKUP = {
    alias.lower(): std
    for std, aliases in UNIT_ALIASES.items()
    for alias in aliases
}

def infer_unit_from_data(values, curve_type):
    arr = np.asarray(values, dtype=float)
    finite = arr[np.isfinite(arr)]

    if len(finite) == 0:
        return None, 0.0

    vmin, vmax = np.nanmin(finite), np.nanmax(finite)

    # POROSITY / VSH / SW
    if curve_type in ["PHI", "NPHI", "VSH", "SW"]:

        if vmax <= 1.2:
            return "v/v", 0.9  # confidence
        elif vmax <= 100:
            return "%", 0.8

    # RESISTIVITY
    if curve_type == "RT":
        if vmax < 100:
            return "ohm.m", 0.6
        else:
            return "unknown", 0.2

    return "unknown", 0.0

# =========================================================
# NORMALIZE UNIT NAME
# =========================================================
def normalize_unit(unit):

    if unit is None:
        return None

    unit = str(unit).strip().lower()

    return ALIAS_LOOKUP.get(unit, unit)

# =========================================================
# GENERIC SAFE ARRAY
# =========================================================

def _safe(values):
    return np.asarray(values, dtype=float)

# =========================================================
# UNIT VALIDATION
# =========================================================

def validate_units(from_unit, to_unit, allowed):

    if from_unit not in allowed:
        raise ValueError(
            f"Unsupported unit: {from_unit}"
        )

    if to_unit not in allowed:
        raise ValueError(
            f"Unsupported target unit: {to_unit}"
        )


# =========================================================
# GR
# STANDARD → API
# =========================================================

def convert_gr(values, from_unit, to_unit="API"):

    values = _safe(values)

    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    validate_units(
        from_unit,
        to_unit,
        ["API"]
    )

    return values

# =========================================================
# GR QC
# =========================================================

def validate_gr_range(values, unit="API", curve_name="GR"):

    import streamlit as st

    arr = np.asarray(values, dtype=float)

    finite = arr[np.isfinite(arr)]

    if len(finite) == 0:
        return

    vmin = np.nanmin(finite)
    vmax = np.nanmax(finite)

    if unit in ["API"]:

        if vmax > 400:
            st.warning(
                f"⚠️ {curve_name} contains unusually high GR values."
            )

        if vmin < -20:
            st.warning(
                f"⚠️ {curve_name} contains negative GR values."
            )

# =========================================================
# VSHALE QC
# =========================================================

def validate_vsh_range(values, unit, curve_name="VSH"):

    import streamlit as st

    arr = np.asarray(values, dtype=float)

    finite = arr[np.isfinite(arr)]

    if len(finite) == 0:
        return

    vmin = np.nanmin(finite)
    vmax = np.nanmax(finite)

    # =====================================================
    # v/v expected ~0-1
    # =====================================================

    if unit == "v/v":

        if vmax > 1.2:
            st.warning(
                f"⚠️ {curve_name} looks percentage-like "
                f"but selected unit is v/v."
            )

        if vmin < -0.05:
            st.warning(
                f"⚠️ {curve_name} contains negative VShale values."
            )

    # =====================================================
    # % expected ~0-100
    # =====================================================

    elif unit == "%":

        if vmax <= 1.2:
            st.warning(
                f"⚠️ {curve_name} looks fractional "
                f"but selected unit is %."
            )

        if vmax > 120:
            st.warning(
                f"⚠️ {curve_name} exceeds realistic percentage range."
            )

        if vmin < -5:
            st.warning(
                f"⚠️ {curve_name} contains negative percentage values."
            )

# =========================================================
# WATER SATURATION QC
# =========================================================
def validate_sw_range(values, unit="v/v", curve_name="SW", auto_hint=True):

    import streamlit as st

    arr = np.asarray(values, dtype=float)
    finite = arr[np.isfinite(arr)]

    if finite.size == 0:
        return

    vmin = np.nanmin(finite)
    vmax = np.nanmax(finite)

    # normalize unit using your system
    unit = normalize_unit(unit)

    # =====================================================
    # FRACTION / VOLUME FRACTION
    # =====================================================
    if unit in ["v/v", "fraction", "unitless"]:

        if vmax > 1.2:
            st.warning(
                f"⚠️ {curve_name}: Sw exceeds 1.0 (max={vmax:.3f}). "
                f"Possible unit mismatch or invalid saturation."
            )

        if vmin < -0.05:
            st.warning(
                f"⚠️ {curve_name}: negative Sw detected (min={vmin:.3f})."
            )

        if vmax > 1.5:
            st.error(
                f"🚨 {curve_name}: strongly invalid Sw (>1.5). Check input or scaling."
            )

        if auto_hint and vmax > 5:
            st.warning(
                f"⚠️ {curve_name}: values look like percentage but unit is v/v."
            )

    # =====================================================
    # PERCENTAGE
    # =====================================================
    elif unit in ["%", "percent", "pu"]:

        if vmax > 100:
            st.warning(
                f"⚠️ {curve_name}: Sw exceeds 100% (max={vmax:.2f})."
            )

        if vmin < -1:
            st.warning(
                f"⚠️ {curve_name}: negative Sw detected."
            )

        if vmax <= 1.2:
            st.warning(
                f"⚠️ {curve_name}: values look fractional but unit is %."
            )

        if auto_hint and vmax <= 1.2:
            st.info(
                f"💡 {curve_name}: likely stored as v/v but displayed as %."
            )

    # =====================================================
    # UNKNOWN
    # =====================================================
    else:
        st.warning(
            f"⚠️ {curve_name}: unknown unit '{unit}'. QC skipped."
        )

# =========================================================
# RESISTIVITY QC
# =========================================================

def validate_resistivity_range(values, unit, curve_name="RT"):

    import streamlit as st

    arr = np.asarray(values, dtype=float)

    finite = arr[np.isfinite(arr)]

    if len(finite) == 0:
        return

    vmin = np.nanmin(finite)
    vmax = np.nanmax(finite)

    # =====================================================
    # ohm.m
    # =====================================================

    if unit == "ohm.m":

        if vmax > 100000:
            st.warning(
                f"⚠️ {curve_name} contains unusually high resistivity."
            )

        if vmin <= 0:
            st.warning(
                f"⚠️ {curve_name} contains zero/negative resistivity values."
            )

    # =====================================================
    # ohm.ft
    # =====================================================

    elif unit == "ohm.ft":

        if vmax > 300000:
            st.warning(
                f"⚠️ {curve_name} contains unusually high resistivity."
            )

        if vmin <= 0:
            st.warning(
                f"⚠️ {curve_name} contains zero/negative resistivity values."
            )

# =========================================================
# DT QC
# =========================================================

def validate_dt_range(values, unit, curve_name="DT"):

    import streamlit as st

    arr = np.asarray(values, dtype=float)

    finite = arr[np.isfinite(arr)]

    if len(finite) == 0:
        return

    vmin = np.nanmin(finite)
    vmax = np.nanmax(finite)

    # =====================================================
    # us/ft expected ~40-250
    # =====================================================

    if unit == "us/ft":

        if vmax > 1000:
            st.warning(
                f"⚠️ {curve_name} looks too large for us/ft."
            )

        if vmin < 1:
            st.warning(
                f"⚠️ {curve_name} contains unrealistically small us/ft values."
            )

    # =====================================================
    # us/m expected ~130-800
    # =====================================================

    elif unit == "us/m":

        if vmax < 20:
            st.warning(
                f"⚠️ {curve_name} may actually be us/ft instead of us/m."
            )

    # =====================================================
    # ft/us expected ~0.003 - 0.03
    # =====================================================

    elif unit == "ft/us":

        if vmax > 1:
            st.warning(
                f"⚠️ {curve_name} looks invalid for ft/us."
            )

    # =====================================================
    # ms/m expected ~0.1 - 1
    # =====================================================

    elif unit == "ms/m":

        if vmax > 10:
            st.warning(
                f"⚠️ {curve_name} may not be ms/m."
            )

    # =====================================================
    # s/m expected tiny values
    # =====================================================

    elif unit == "s/m":

        if vmax > 0.01:
            st.warning(
                f"⚠️ {curve_name} looks too large for s/m."
            )

# =========================================================
# PERMEABILITY QC
# =========================================================
def validate_permeability_range(values, unit="mD", curve_name="PERM"):

    import streamlit as st

    arr = np.asarray(values, dtype=float)

    finite = arr[np.isfinite(arr)]

    if len(finite) == 0:
        return

    vmin = np.nanmin(finite)
    vmax = np.nanmax(finite)

    if unit == "mD":

        if vmin < 0:
            st.warning(
                f"⚠️ {curve_name} contains negative permeability."
            )

        if vmax > 100000:
            st.warning(
                f"⚠️ {curve_name} contains unusually high permeability."
            )

    elif unit == "D":

        if vmin < 0:
            st.warning(
                f"⚠️ {curve_name} contains negative permeability."
            )

        if vmax > 100:
            st.warning(
                f"⚠️ {curve_name} contains unusually high permeability."
            )

# =========================================================
# RHOB QC
# =========================================================

def validate_rhob_range(values, unit, curve_name="RHOB"):

    import streamlit as st

    arr = np.asarray(values, dtype=float)

    finite = arr[np.isfinite(arr)]

    if len(finite) == 0:
        return

    vmin = np.nanmin(finite)
    vmax = np.nanmax(finite)

    # g/cc expected ~1-4
    if unit == "g/cc":

        if vmax > 10:
            st.warning(
                f"⚠️ {curve_name} looks too large for g/cc."
            )

        if vmin < 0.5:
            st.warning(
                f"⚠️ {curve_name} contains unrealistically low density."
            )

    # kg/m3 expected ~1000-4000
    elif unit == "kg/m3":

        if vmax < 10:
            st.warning(
                f"⚠️ {curve_name} may actually be g/cc instead of kg/m3."
            )

        if vmax > 10000:
            st.warning(
                f"⚠️ {curve_name} looks too large for kg/m3."
            )

# =========================================================
# POROSITY QC
# =========================================================
def validate_porosity_range(values, unit, curve_name="PHI"):
    arr = np.asarray(values, dtype=float)

    finite = arr[np.isfinite(arr)]

    if len(finite) == 0:
        return

    vmin = np.nanmin(finite)
    vmax = np.nanmax(finite)

    # =========================
    # v/v
    # =========================
    if unit == "v/v":

        if vmax > 1.2:
            st.warning(
                f"⚠️ {curve_name} looks percentage-like "
                f"but selected unit is v/v."
            )

        if vmin < -0.05:
            st.warning(
                f"⚠️ {curve_name} contains negative porosity values."
            )

    # =========================
    # %
    # =========================
    elif unit in ["%", "pu"]:

        if vmax <= 1.2:
            st.warning(
                f"⚠️ {curve_name} looks fractional "
                f"but selected unit is %."
            )

        if vmin < -5:
            st.warning(
                f"⚠️ {curve_name} contains negative porosity values."
            )

# =========================================================
# RHOB
# STANDARD → g/cc
# =========================================================
def convert_rhob(values, from_unit, to_unit="g/cc"):

    values = _safe(values)

    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    validate_units(
        from_unit,
        to_unit,
        ["g/cc", "kg/m3"]
    )

    if from_unit == to_unit:
        return values

    if from_unit == "kg/m3" and to_unit == "g/cc":
        return values / 1000.0

    if from_unit == "g/cc" and to_unit == "kg/m3":
        return values * 1000.0

    return values

# =========================================================
# DT
# STANDARD → us/ft
# =========================================================
def convert_dt(values, from_unit, to_unit="us/ft"):

    values = _safe(values)

    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    # =========================
    # VALIDATE
    # =========================
    validate_units(
        from_unit,
        to_unit,
        ["us/ft", "us/m", "ms/m", "ft/us", "s/m"]
    )

    # step 1 -> canonical us/ft
    if from_unit == "us/m":
        values = values / 3.28084

    elif from_unit == "ms/m":
        values = (values * 1000) / 3.28084

    elif from_unit == "ft/us":

        with np.errstate(divide="ignore", invalid="ignore"):
            values = 1.0 / values

    elif from_unit == "s/m":
        values = (values * 1e6) / 3.28084

    # step 2 -> target
    if to_unit == "us/ft":
        return values

    elif to_unit == "us/m":
        return values * 3.28084

    elif to_unit == "ms/m":
        return (values * 3.28084) / 1000

    elif to_unit == "ft/us":

        with np.errstate(divide="ignore", invalid="ignore"):
            return 1.0 / values

    elif to_unit == "s/m":
        return (values * 3.28084) / 1e6

    return values
# =========================================================
# POROSITY
# STANDARD → v/v
# =========================================================
def resolve_porosity_scale(values, unit):
    """
    Detect scaling convention safely.
    """

    arr = np.asarray(values, dtype=float)
    vmax = np.nanmax(arr)

    unit = normalize_unit(unit)

    # -------------------------
    # CASE: percent-like
    # -------------------------
    if unit in ["%", "percent"]:

        if vmax <= 1.2:
            return "fraction_as_percent"   # data mislabeled
        return "percent"

    # -------------------------
    # CASE: PU (ambiguous)
    # -------------------------
    if unit in ["pu", "p.u."]:

        if vmax <= 1.2:
            return "pu_as_fraction"

        return "pu_as_percent"

    # -------------------------
    # DEFAULT
    # -------------------------
    return "fraction"

def convert_porosity(values, from_unit, to_unit="v/v"):

    values = _safe(values)
    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    scale = resolve_porosity_scale(values, from_unit)

    if scale == "invalid":
        raise ValueError(
            f"Invalid porosity scaling. "
            f"Max PHI={np.nanmax(values):.2f}"
        )

    # -------------------------
    # normalize → fraction
    # -------------------------
    if scale in ["percent"]:
        values = values / 100.0

    elif scale in ["fraction", "pu_as_fraction"]:
        values = values

    elif scale == "pu_as_percent":
        values = values / 100.0

    # -------------------------
    # output conversion
    # -------------------------
    if to_unit in ["%", "percent"]:
        return values * 100.0

    return values

# =========================================================
# FRACTION
# =========================================================
def convert_fraction(values, from_unit, to_unit="v/v"):
    values = _safe(values)

    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    validate_units(from_unit, to_unit, ["v/v", "%"])

    if from_unit == to_unit:
        return values

    if from_unit == "%" and to_unit == "v/v":
        return values / 100.0

    if from_unit == "v/v" and to_unit == "%":
        return values * 100.0

    return values

# =========================================================
# RESISTIVITY
# STANDARD → ohm.m
# =========================================================

def convert_resistivity(values, from_unit, to_unit="ohm.m"):

    values = _safe(values)

    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    validate_units(
        from_unit,
        to_unit,
        ["ohm.m", "ohm.ft"]
    )

    if from_unit == to_unit:
        return values

    # ohm.ft → ohm.m
    if from_unit == "ohm.ft" and to_unit == "ohm.m":
        return values * 0.3048

    # ohm.m → ohm.ft
    if from_unit == "ohm.m" and to_unit == "ohm.ft":
        return values / 0.3048

    return values

# =========================================================
# T2
# STANDARD → ms
# =========================================================
def convert_t2(values, from_unit, to_unit="ms"):

    values = _safe(values)

    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    validate_units(
        from_unit,
        to_unit,
        ["ms", "s"]
    )

    if from_unit == to_unit:
        return values

    if from_unit == "s" and to_unit == "ms":
        return values * 1000.0

    if from_unit == "ms" and to_unit == "s":
        return values / 1000.0

    return values

# =========================================================
# GRAIN SIZE
# STANDARD → mm
# =========================================================
def convert_grain_size(values, from_unit, to_unit="mm"):

    values = _safe(values)

    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    validate_units(
        from_unit,
        to_unit,
        ["mm", "micron"]
    )

    if from_unit == to_unit:
        return values

    if from_unit == "micron" and to_unit == "mm":
        return values / 1000.0

    if from_unit == "mm" and to_unit == "micron":
        return values * 1000.0

    return values