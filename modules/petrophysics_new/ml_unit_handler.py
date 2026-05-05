# ml_unit_handler.py

import numpy as np
import pandas as pd

# =========================================================
# STANDARD ML UNITS
# =========================================================

ML_STANDARD_UNITS = {

    # Gamma Ray
    "GR": "gAPI",

    # Porosity
    "NPHI": "v/v",
    "PHIE": "v/v",
    "PHIT": "v/v",
    "PHID": "v/v",
    "PHIS": "v/v",

    # Density
    "RHOB": "g/cc",
    "DRHO": "g/cc",

    # Sonic
    "DT": "us/ft",
    "DTC": "us/ft",
    "DTS": "us/ft",

    # Resistivity
    "RT": "ohm.m",
    "ILD": "ohm.m",
    "LLD": "ohm.m",
    "LLS": "ohm.m",
    "MSFL": "ohm.m",

    # Others
    "PEF": "barns/e",
    "CALI": "inch",
    "SP": "mV",
}

# =========================================================
# UNIT ALIASES
# =========================================================

UNIT_ALIASES = {

    # =====================================================
    # Gamma Ray
    # =====================================================
    "api": "gAPI",
    "gapi": "gAPI",
    "g_api": "gAPI",

    # =====================================================
    # Porosity
    # =====================================================
    "pu": "pu",
    "%": "pu",
    "percent": "pu",
    "v/v": "v/v",
    "fraction": "v/v",
    "frac": "v/v",

    # =====================================================
    # Density
    # =====================================================
    "g/cc": "g/cc",
    "g/cm3": "g/cc",
    "g/cm^3": "g/cc",

    "kg/m3": "kg/m3",
    "kg/m^3": "kg/m3",

    # =====================================================
    # Sonic
    # =====================================================
    "us/ft": "us/ft",
    "us/m": "us/m",

    # =====================================================
    # Resistivity
    # =====================================================
    "ohm.m": "ohm.m",
    "ohmm": "ohm.m",
    "ohm-m": "ohm.m",

    # =====================================================
    # Caliper
    # =====================================================
    "in": "inch",
    "inch": "inch",
    "mm": "mm",

    # =====================================================
    # SP
    # =====================================================
    "mv": "mV",
}

# =========================================================
# CURVE TYPE DETECTION
# =========================================================

def detect_curve_family(curve_name):

    if curve_name is None:
        return "UNKNOWN"

    c = str(curve_name).upper()

    # =====================================================
    # GR
    # =====================================================
    if any(x in c for x in [
        "GR",
        "GAMMA",
        "SGR",
        "CGR",
        "ICGR"
    ]):
        return "GR"

    # =====================================================
    # NPHI
    # =====================================================
    if any(x in c for x in [
        "NPHI",
        "NPH",
        "NEU",
        "PHI"
    ]):
        return "NPHI"

    # =====================================================
    # RHOB
    # =====================================================
    if any(x in c for x in [
        "RHOB",
        "RHOZ",
        "DEN",
        "DENS"
    ]):
        return "RHOB"

    # =====================================================
    # DT
    # =====================================================
    if any(x in c for x in [
        "DT",
        "DTC",
        "DTS",
        "SONIC",
        "DTCO",
        "DTSM"
    ]):
        return "DT"

    # =====================================================
    # Resistivity
    # =====================================================
    if any(x in c for x in [
        "RT",
        "RES",
        "ILD",
        "LLD",
        "LLS",
        "MSFL"
    ]):
        return "RT"

    # =====================================================
    # PEF
    # =====================================================
    if "PEF" in c:
        return "PEF"

    # =====================================================
    # CALI
    # =====================================================
    if any(x in c for x in [
        "CALI",
        "CAL",
        "HCAL"
    ]):
        return "CALI"

    # =====================================================
    # SP
    # =====================================================
    if c == "SP":
        return "SP"

    return "UNKNOWN"

# =========================================================
# NORMALIZE UNIT NAME
# =========================================================

def normalize_unit_name(unit):

    if unit is None:
        return None

    u = str(unit).strip().lower()

    return UNIT_ALIASES.get(u, unit)

# =========================================================
# AUTO DETECT UNIT FROM VALUES
# =========================================================

def detect_curve_unit(curve_name, series):

    family = detect_curve_family(curve_name)

    if series is None or len(series) == 0:
        return None

    s = pd.Series(series).dropna()

    if s.empty:
        return None

    smin = float(s.min())
    smax = float(s.max())

    # =====================================================
    # NPHI
    # =====================================================
    if family == "NPHI":

        if smax > 1.5:
            return "pu"

        return "v/v"

    # =====================================================
    # RHOB
    # =====================================================
    if family == "RHOB":

        if smax > 100:
            return "kg/m3"

        return "g/cc"

    # =====================================================
    # DT
    # =====================================================
    if family == "DT":

        if smax > 300:
            return "us/m"

        return "us/ft"

    # =====================================================
    # CALI
    # =====================================================
    if family == "CALI":

        if smax > 30:
            return "mm"

        return "inch"

    # =====================================================
    # GR
    # =====================================================
    if family == "GR":
        return "gAPI"

    # =====================================================
    # RT
    # =====================================================
    if family == "RT":
        return "ohm.m"

    return None

# =========================================================
# CONVERT TO ML STANDARD UNIT
# =========================================================

def normalize_ml_curve(
    series,
    curve_name,
    from_unit=None,
    return_metadata=False
):

    metadata = {
        "curve_name": curve_name,
        "curve_family": None,
        "source_unit": from_unit,
        "target_unit": None,
        "conversion_applied": False,
        "success": True,
        "message": ""
    }

    # =====================================================
    # VALIDATION
    # =====================================================
    if series is None:

        metadata["success"] = False
        metadata["message"] = "Series is None"

        if return_metadata:
            return series, metadata

        return series

    s = pd.Series(series).copy()

    # =====================================================
    # DETECT FAMILY
    # =====================================================
    family = detect_curve_family(curve_name)

    metadata["curve_family"] = family

    # =====================================================
    # AUTO DETECT UNIT
    # =====================================================
    if from_unit is None or str(from_unit).strip() == "":

        from_unit = detect_curve_unit(curve_name, s)

        metadata["message"] += (
            f"Auto detected unit: {from_unit}. "
        )

    # =====================================================
    # NORMALIZE UNIT NAME
    # =====================================================
    from_unit = normalize_unit_name(from_unit)

    metadata["source_unit"] = from_unit

    # =====================================================
    # TARGET UNIT
    # =====================================================
    target_unit = ML_STANDARD_UNITS.get(family)

    metadata["target_unit"] = target_unit

    # =====================================================
    # UNKNOWN FAMILY
    # =====================================================
    if family == "UNKNOWN":

        metadata["message"] += "Unknown curve family."

        if return_metadata:
            return s, metadata

        return s

    # =====================================================
    # NO CONVERSION NEEDED
    # =====================================================
    if from_unit == target_unit:

        metadata["message"] += "No conversion needed."

        if return_metadata:
            return s, metadata

        return s

    # =====================================================
    # NPHI
    # =====================================================
    if family == "NPHI":

        if from_unit == "pu":

            metadata["conversion_applied"] = True

            result = s / 100.0

            if return_metadata:
                return result, metadata

            return result

    # =====================================================
    # RHOB
    # =====================================================
    if family == "RHOB":

        if from_unit == "kg/m3":

            metadata["conversion_applied"] = True

            result = s / 1000.0

            if return_metadata:
                return result, metadata

            return result

    # =====================================================
    # DT
    # =====================================================
    if family == "DT":

        if from_unit == "us/m":

            metadata["conversion_applied"] = True

            result = s / 3.28084

            if return_metadata:
                return result, metadata

            return result

    # =====================================================
    # CALI
    # =====================================================
    if family == "CALI":

        if from_unit == "mm":

            metadata["conversion_applied"] = True

            result = s / 25.4

            if return_metadata:
                return result, metadata

            return result

    # =====================================================
    # FALLBACK
    # =====================================================
    metadata["message"] += (
        f"No conversion rule for "
        f"{family} ({from_unit} → {target_unit})"
    )

    if return_metadata:
        return s, metadata

    return s

# =========================================================
# NORMALIZE MULTIPLE CURVES
# =========================================================

def normalize_ml_dataframe(
    df,
    unit_map=None,
    return_metadata=False
):

    if df is None or df.empty:

        if return_metadata:
            return df, pd.DataFrame()

        return df

    df_out = df.copy()

    metadata_rows = []

    if unit_map is None:
        unit_map = {}

    for col in df_out.columns:

        source_unit = unit_map.get(col)

        normalized, meta = normalize_ml_curve(
            series=df_out[col],
            curve_name=col,
            from_unit=source_unit,
            return_metadata=True
        )

        df_out[col] = normalized

        metadata_rows.append(meta)

    metadata_df = pd.DataFrame(metadata_rows)

    if return_metadata:
        return df_out, metadata_df

    return df_out

# =========================================================
# UNIT VALIDATION WARNING
# =========================================================

def validate_curve_units(curve_name, series, unit):

    warnings = []

    if series is None:
        return warnings

    s = pd.Series(series).dropna()

    if s.empty:
        return warnings

    family = detect_curve_family(curve_name)

    smin = float(s.min())
    smax = float(s.max())

    unit = normalize_unit_name(unit)

    # =====================================================
    # NPHI
    # =====================================================
    if family == "NPHI":

        if unit == "v/v" and smax > 1.5:
            warnings.append(
                f"{curve_name}: values look like PU but unit is v/v"
            )

        if unit == "pu" and smax <= 1.0:
            warnings.append(
                f"{curve_name}: values look like v/v but unit is PU"
            )

    # =====================================================
    # RHOB
    # =====================================================
    if family == "RHOB":

        if unit == "g/cc" and smax > 100:
            warnings.append(
                f"{curve_name}: values look like kg/m3"
            )

    # =====================================================
    # DT
    # =====================================================
    if family == "DT":

        if unit == "us/ft" and smax > 300:
            warnings.append(
                f"{curve_name}: values look like us/m"
            )

    return warnings