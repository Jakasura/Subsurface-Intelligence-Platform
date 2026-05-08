import streamlit as st
import pandas as pd
import re

# ======================================================
# UNIT STANDARDIZATION
# ======================================================
UNIT_STANDARDIZATION = {

    # =========================================
    # LENGTH
    # =========================================
    "ft": "ft",
    "feet": "ft",
    "foot": "ft",

    "m": "m",
    "meter": "m",
    "meters": "m",

    # =========================================
    # ANGLE
    # =========================================
    "deg": "deg",
    "dega": "deg",
    "degree": "deg",
    "degrees": "deg",

    # =========================================
    # DLS
    # =========================================
    "deg/30m": "deg/30m",
    "deg/100ft": "deg/100ft",
    "dega/30m": "deg/30m",
    "dega/100ft": "deg/100ft",
}

# ======================================================
# EXPECTED DEFAULT UNITS
# ======================================================
DEFAULT_COLUMN_UNITS = {

    "md": ["m", "ft"],
    "tvd": ["m", "ft"],
    "tvdss": ["m", "ft"],

    "x": ["m", "ft"],
    "y": ["m", "ft"],

    "easting": ["m"],
    "northing": ["m"],

    "dispns": ["m", "ft"],
    "dispew": ["m", "ft"],
    "vertical_section": ["m", "ft"],

    "inclination": ["deg"],
    "azimuth": ["deg"],

    "dls": ["deg/30m", "deg/100ft"],
}

# ======================================================
# COLUMN ALIAS
# ======================================================
COLUMN_ALIASES = {

    # =====================================
    # DEPTH
    # =====================================
    "mdft": "md",
    "mdm": "md",
    "md": "md",
    "measureddepth": "md",

    "tvdft": "tvd",
    "tvdm": "tvd",
    "tvd": "tvd",
    "trueverticaldepth": "tvd",

    "tvdss": "tvdss",

    "dispnsft": "dispns",
    "dispns": "dispns",
    "ns": "dispns",
    "localnorthing": "dispns",
    "Local Northing": "dispns",
    "northing": "northing",
    "utmnorthing": "northing",
    "yoffset": "y",
    "vsec": "vsec",

    "dispewft": "dispew",
    "dispew": "dispew",
    "localeasting": "dispew",
    "Local Easting": "dispew",
    "ew": "dispew",
    "easting": "easting",
    "utmeasting": "easting",
    "xoffset": "x",

    "latitude": "lat",
    "longitude": "lon",
    "lat": "lat",
    "lon": "lon",
    "vsec": "vertical_section",

    "incldega": "inclination",
    "incdeg": "inclination",
    "inc": "inclination",
    "incl": "inclination",
    "inclination": "inclination",

    "azidega": "azimuth",
    "azideg": "azimuth",
    "azi": "azimuth",
    "azimgrid": "azimuth",
    "azimuth": "azimuth",

    "dogleg": "dls",
    "doglegseverity": "dls",
    "dls": "dls",
}

# ======================================================
# NORMALIZE UNIT
# ======================================================
def normalize_unit(unit):

    if unit is None:
        return None

    u = (
        str(unit)
        .strip()
        .lower()
        .replace(" ", "")
    )

    return UNIT_STANDARDIZATION.get(u, u)

# ======================================================
# NORMALIZE COLUMN NAME
# ======================================================
def normalize_column_name(col):

    return (
        str(col)
        .strip()
        .lower()
        .replace(" ", "")
        .replace("-", "")
    )

# ======================================================
# SMART SPLIT NAME + UNIT
# ======================================================
def _split_name_unit(col):

    raw = str(col).strip().lower()

    # =========================================
    # CASE:
    # md(ft)
    # inclination(deg)
    # =========================================
    m = re.match(r"(.+?)\((.+?)\)", raw)

    if m:

        name = normalize_column_name(
            m.group(1)
        )

        unit = normalize_unit(
            m.group(2)
        )

        return name, unit

    # =========================================
    # CASE:
    # md_ft
    # md-ft
    # =========================================
    m = re.match(
        r"(.+?)[_\-](ft|m|deg|deg/30m|deg/100ft)$",
        raw
    )

    if m:

        name = normalize_column_name(
            m.group(1)
        )

        unit = normalize_unit(
            m.group(2)
        )

        return name, unit

    return normalize_column_name(raw), None

# ======================================================
# DETECT UNIT SYSTEM
# ======================================================
def detect_unit_system(unit_map):

    length_units = set()

    dls_units = set()

    for unit in unit_map.values():

        # =========================================
        # PURE LENGTH
        # =========================================
        if unit in ["m", "ft"]:

            length_units.add(unit)

        # =========================================
        # DLS REFERENCE
        # =========================================
        elif unit == "deg/30m":

            dls_units.add("m")

        elif unit == "deg/100ft":

            dls_units.add("ft")

    # =============================================
    # COMBINE LENGTH + DLS BASE
    # =============================================
    combined = length_units | dls_units

    # =============================================
    # UNKNOWN
    # =============================================
    if len(combined) == 0:

        return "unknown"

    # =============================================
    # MIXED
    # =============================================
    if len(combined) > 1:

        if combined == {"m", "ft"}:

            return "mixed (ft + m)"

        return "mixed"

    # =============================================
    # SINGLE SYSTEM
    # =============================================
    system = list(combined)[0]

    if system == "m":

        return "metric"

    return "imperial"

# ======================================================
# BUILD SHORT UNIT SUMMARY
# ======================================================
def build_unit_summary(df):

    units = df.attrs.get("column_units", {})

    parts = []

    important_cols = [
        "md",
        "tvd",
        "northing",
        "easting",
        "inclination",
        "azimuth",
        "dls",
    ]

    for col in important_cols:

        if col in units:

            parts.append(
                f"{col}: {units[col]}"
            )

    return " | ".join(parts)

# ======================================================
# INFER MISSING UNITS
# ======================================================
def infer_missing_units(unit_map, unit_system):

    inferred = dict(unit_map)

    # =========================================
    # DEFAULT BASE LENGTH
    # =========================================
    if unit_system == "imperial":
        default_length = "ft"
        default_dls = "deg/100ft"

    else:
        default_length = "m"
        default_dls = "deg/30m"

    for col, allowed_units in DEFAULT_COLUMN_UNITS.items():

        if col in inferred:
            continue

        # =====================================
        # LENGTH TYPE
        # =====================================
        if default_length in allowed_units:

            inferred[col] = default_length

        # =====================================
        # DLS
        # =====================================
        elif col == "dls":

            inferred[col] = default_dls

        # =====================================
        # ANGLE
        # =====================================
        elif "deg" in allowed_units:

            inferred[col] = "deg"

    return inferred

# ======================================================
# VALIDATE UNIT CONSISTENCY
# ======================================================
def validate_units(unit_map):

    warnings = []

    length_units = []

    for col, unit in unit_map.items():

        if unit in ["m", "ft"]:
            length_units.append(unit)

    # =========================================
    # MIXED LENGTH
    # =========================================
    if len(set(length_units)) > 1:

        warnings.append(
            "Mixed length units detected"
        )

    return warnings

# ======================================================
# BUILD METADATA SUMMARY
# ======================================================
def build_metadata_summary(df):

    units = df.attrs.get("column_units", {})

    return {

        "rows": len(df),

        "columns": list(df.columns),

        "md_unit": units.get("md"),

        "tvd_unit": units.get("tvd"),

        "coord_unit": (
            units.get("easting")
            or units.get("northing")
            or units.get("x")
            or units.get("y")
        ),

        "angle_unit": units.get("inclination"),

        "dls_unit": units.get("dls"),

        "unit_system": df.attrs.get(
            "original_unit_system"
        ),
    }

# ======================================================
# CLEAN COLUMNS
# ======================================================
def _clean_columns(df):

    # ==================================================
    # 1. FLATTEN MULTIINDEX
    # ==================================================
    if isinstance(df.columns, pd.MultiIndex):

        df.columns = [
            "_".join(map(str, c))
            for c in df.columns
        ]

    else:

        df.columns = df.columns.astype(str)

    # ==================================================
    # 2. STORE RAW HEADER
    # ==================================================
    raw_headers = list(df.columns)

    # ==================================================
    # 3. PARSE NAME + UNIT
    # ==================================================
    rename_map = {}

    source_units = {}
    raw_units = {}
    raw_name_map = {}

    for raw_col in raw_headers:

        normalized = normalize_column_name(raw_col)

        logical_name, unit = _split_name_unit(
            normalized
        )

        # =========================================
        # APPLY ALIAS
        # =========================================
        logical_name = COLUMN_ALIASES.get(
            logical_name,
            logical_name
        )

        rename_map[raw_col] = logical_name

        raw_name_map[logical_name] = raw_col

        # =========================================
        # SAVE UNIT
        # =========================================
        if unit is not None:
            unit = normalize_unit(unit)
            source_units[logical_name] = unit
            raw_units[raw_col] = unit

    df = df.rename(columns=rename_map)
    df = df.loc[:, ~df.columns.duplicated()]
    detected_system = detect_unit_system(source_units)
    column_units = infer_missing_units(source_units, detected_system)
    validation_warnings = validate_units(column_units)

    df.attrs["source_units"] = source_units
    df.attrs["column_units"] = column_units
    df.attrs["raw_units"] = raw_units
    df.attrs["raw_headers"] = raw_name_map
    df.attrs["original_unit_system"] = (detected_system)
    df.attrs["engine_unit_system"] = "metric"

    if detected_system == "imperial":
        display_unit = "Imperial (ft)"
    elif detected_system == "metric":
        display_unit = "Metric (m)"
    elif "mixed" in detected_system:
        display_unit = "Mixed"
    else:
        display_unit = "Unknown"
    df.attrs["display_unit_system"] = (display_unit)
    df.attrs["validation_warnings"] = (validation_warnings)
    df.attrs["trajectory_metadata"] = (build_metadata_summary(df))
    return df

# ======================================================
# SHOW TRAJECTORY INFO
# ======================================================
def render_trajectory_info(df):

    meta = df.attrs.get("trajectory_metadata", {})
    units = df.attrs.get("column_units",
        {}
    )

    warnings = df.attrs.get(
        "validation_warnings",
        []
    )

    # =========================================
    # HEADER
    # =========================================
    st.markdown("### Trajectory Metadata")

    # =========================================
    # SUMMARY
    # =========================================
    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Rows",
        meta.get("rows", 0)
    )

    c2.metric(
        "Unit System",
        meta.get("unit_system", "unknown")
    )

    c3.metric(
        "MD Unit",
        meta.get("md_unit", "?")
    )

    c4.metric(
        "Angle Unit",
        meta.get("angle_unit", "?")
    )

    # =========================================
    # UNIT TABLE
    # =========================================
    rows = []

    for col, unit in units.items():

        rows.append({
            "Column": col,
            "Unit": unit
        })

    if rows:

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True
        )

    # =========================================
    # WARNINGS
    # =========================================
    for w in warnings:

        st.warning(w)

# ======================================================
# READ FILE
# ======================================================
def read_trajectory_file(file):

    fname = file.name.lower()

    # =========================================
    # CSV
    # =========================================
    if fname.endswith(".csv"):

        return pd.read_csv(
            file,
            sep=None,
            engine="python"
        )

    # =========================================
    # EXCEL
    # =========================================
    elif fname.endswith(".xlsx"):

        return pd.read_excel(file)

    return None

# ======================================================
# LOAD TRAJECTORY
# ======================================================
def load_trajectory_data(files):

    if files is None:
        return None

    # =========================================
    # SINGLE FILE -> LIST
    # =========================================
    if not isinstance(files, list):

        files = [files]

    traj_dict = {}

    for i, f in enumerate(files):

        try:

            # =====================================
            # FILE NAME
            # =====================================
            well_name = f.name.rsplit(".", 1)[0]

            # =====================================
            # READ
            # =====================================
            df = read_trajectory_file(f)

            if df is None:

                st.warning(
                    f"{f.name} unsupported format"
                )

                continue

            # =====================================
            # CLEAN
            # =====================================
            df = _clean_columns(df)

            # =====================================
            # DUPLICATE NAME
            # =====================================
            if well_name in traj_dict:

                well_name = f"{well_name}_{i}"

            # =====================================
            # FILE METADATA
            # =====================================
            df.attrs["file_name"] = f.name

            df.attrs["well_name"] = well_name

            # =====================================
            # DISPLAY SUMMARY
            # =====================================
            meta = df.attrs.get(
                "trajectory_metadata",
                {}
            )

            unit_summary = build_unit_summary(df)

            st.caption(
                f"""
                📂 {well_name}
                | rows: {meta.get('rows')}
                | unit system: {meta.get('unit_system')}
                | {unit_summary}
                """
            )

            # =====================================
            # SAVE
            # =====================================
            traj_dict[well_name] = df

        except Exception as e:

            st.warning(
                f"{f.name} failed: {e}"
            )

    # =========================================
    # EMPTY
    # =========================================
    if len(traj_dict) == 0:

        return None

    # =========================================
    # SINGLE DF
    # =========================================
    if len(traj_dict) == 1:

        return list(traj_dict.values())[0]

    return traj_dict