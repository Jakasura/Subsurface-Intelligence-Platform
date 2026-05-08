import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from io import BytesIO
import re
from .generate_reports import generate_trajectory_report
from pyproj import Transformer

# ======================================================
# AUTO COLUMN DETECTION
# ======================================================
DEFAULT_COLUMN_PATTERNS = {
    "md": ["md","measureddepth"],
    "tvd": ["tvd","trueverticaldepth"],
    "x": ["x","easting","east","dispew"],
    "y": ["y","northing","north","dispns"],
    "inclination": ["inc","inclination"],
    "azimuth": ["azi","azimuth"],
    "dls": ["dls", "dogleg", "doglegseverity"]
}

PRIORITY_X = ["dispew", "x", "easting", "east"]
PRIORITY_Y = ["dispns", "y", "northing", "north"]

UI_PRIORITY_X = {
    "Local (NEU)": ["dispew", "dispns", "x", "east"],
    "UTM (Global)": ["easting", "northing", "x", "y"],
    "Lat/Lon": ["lon", "x"]
}

UI_PRIORITY_Y = {
    "Local (NEU)": ["dispns", "dispew", "y", "north"],
    "UTM (Global)": ["northing", "easting", "y", "x"],
    "Lat/Lon": ["lat", "y"]
}

UNIT_ALIASES = {
    "m": ["m", "meter", "meters"],
    "ft": ["ft", "feet"],
    "deg": ["deg", "degree", "degrees"],
}

def has_valid_utm(wellhead):
    return (wellhead.get("utm_x") not in [None, 0] and wellhead.get("utm_y") not in [None, 0])

def has_valid_latlon(wellhead):
    return (wellhead.get("lat") is not None and wellhead.get("lon") is not None)

# ======================================================
# UNIT
# ======================================================
def get_unit_type_from_logical(logical):
    if logical in ["md","tvd","x","y","tvdss","vs","hd","dispns","dispew","vertsect"]:
        return "length"
    elif logical in ["inclination","azimuth","mtf","gtf"]:
        return "angle"
    elif logical in ["lat","lon"]:
        return "coordinate"
    elif logical == "dls":
        return "dls"
    else:
        return "unknown"
    
def detect_unit_from_column(col_name):
    if col_name is None:
        return None
    col = str(col_name).lower()

    if "deg/30m" in col:
        return "deg/30m"

    if "deg/100ft" in col:
        return "deg/100ft"

    matches = re.findall(r"\((.*?)\)", col)
    for raw in matches:
        raw = normalize_unit(raw)
        if raw in [
            "m",
            "ft",
            "deg",
            "deg/30m",
            "deg/100ft"
        ]:
            return raw
        
    tokens = re.split(r"[_\s\-]", col)
    for t in tokens:
        t = normalize_unit(t)
        if t in ["m", "ft", "deg"]:
            return t
    return None

# ======================================================
# GLOBAL UNIT METADATA RESOLVER
# ======================================================
def normalize_unit(unit):
    if unit is None:
        return None

    unit = str(unit).strip().lower()
    aliases = {
        "meter": "m",
        "meters": "m",
        "metre": "m",
        "metres": "m",

        "feet": "ft",
        "foot": "ft",

        "degree": "deg",
        "degrees": "deg",

        "deg/30meters": "deg/30m",
        "deg/30meter": "deg/30m",

        "deg/100feet": "deg/100ft",
        "deg/100foot": "deg/100ft",
        "dega/100feet": "deg/100ft",
        "dega/100foot": "deg/100ft",
        "dega/100ft": "deg/100ft",
    }

    return aliases.get(unit, unit)

def get_metadata_unit(df, logical=None, column=None):
    col_units = df.attrs.get("column_units", {})

    if column and column in col_units:
        return normalize_unit(col_units[column])

    units = df.attrs.get("units", {})
    if column and column in units:
        return normalize_unit(units[column])

    unit_map = df.attrs.get("unit_map", {})
    if logical and logical in unit_map:
        meta = unit_map[logical]
        if isinstance(meta, dict):
            return normalize_unit(meta.get("unit"))
        return normalize_unit(meta)

    return None

def build_column_label(col, unit=None):
    if col is None:
        return "-"
    if unit:
        return f"{col} ({unit})"
    return col

def detect_unit(df, logical, real_col):
    meta_unit = get_metadata_unit(df, logical, real_col)
    if meta_unit:
        return meta_unit
    header_unit = detect_unit_from_column(real_col)

    if header_unit:
        return header_unit

    utype = get_unit_type_from_logical(logical)
    if utype == "length":
        return "m"
    if utype == "angle":
        return "deg"
    if utype == "dls":
        return "deg/30m"
    return None

def build_unit_map(df, mapped_cols, key_prefix, calc_mode):
    unit_map = {}

    grouped = {"length": [], "angle": [], "coordinate": [], "dls": []}

    for logical, real_col in mapped_cols.items():
        if real_col is None:
            continue

        if logical == "dls" and calc_mode == "Use Survey (Recalculate)":
            continue

        utype = get_unit_type_from_logical(logical)
        grouped.setdefault(utype, []).append((logical, real_col))


    colA, colB = st.columns([1, 1])
    if calc_mode == "Use Survey (Recalculate)":
        with colA:
            if st.button("Apply ALL Length → meters", key=f"{key_prefix}_apply_len_m", use_container_width=True):
                for logical, _ in grouped["length"]:
                    st.session_state[f"{key_prefix}_unit_{logical}"] = "m"

        with colB:
            if st.button("Apply ALL Length → feet", key=f"{key_prefix}_apply_len_ft", use_container_width=True):
                for logical, _ in grouped["length"]:
                    st.session_state[f"{key_prefix}_unit_{logical}"] = "ft"

    else:
        with colA:
            if st.button("Apply ALL Length → meters", key=f"{key_prefix}_apply_len_m", use_container_width=True):
                for logical, _ in grouped["length"]:
                    st.session_state[f"{key_prefix}_unit_{logical}"] = "m"

            if st.button("Apply ALL Length → feet", key=f"{key_prefix}_apply_len_ft", use_container_width=True):
                for logical, _ in grouped["length"]:
                    st.session_state[f"{key_prefix}_unit_{logical}"] = "ft"
        with colB:
            if calc_mode != "Use Survey (Recalculate)":

                if st.button("Apply ALL DLS → deg/30m", key=f"{key_prefix}_apply_dls_m", use_container_width=True):
                    for logical, _ in grouped["dls"]:
                        st.session_state[f"{key_prefix}_unit_{logical}"] = "deg/30m"

                if st.button("Apply ALL DLS → deg/100ft", key=f"{key_prefix}_apply_dls_ft", use_container_width=True):
                    for logical, _ in grouped["dls"]:
                        st.session_state[f"{key_prefix}_unit_{logical}"] = "deg/100ft"

    for group, items in grouped.items():
        if len(items) == 0:
            continue
        with st.expander(f"📦 {group.capitalize()} ({len(items)})", expanded=(group=="length")):

            cols = st.columns(3)

            for i, (logical, real_col) in enumerate(items):
                col = cols[i % 3]

                with col:

                    st.caption(logical.upper())
                    preview_unit = detect_unit(df, logical, real_col)
                    st.text(build_column_label(real_col, preview_unit))

                    key = f"{key_prefix}_unit_{logical}"
                    if group in ["angle", "coordinate"]:
                        unit = "deg"
                        st.caption("deg")

                    elif group == "length":
                        detected = detect_unit(df, logical, real_col)
                        prev_detected_key = f"{key}_detected"
                        if (key not in st.session_state or st.session_state.get(prev_detected_key) != detected):
                            st.session_state[key] = detected
                            st.session_state[prev_detected_key] = detected

                        unit = st.selectbox("", ["m", "ft"], key=key)

                    elif group == "dls":
                        if calc_mode == "Use Survey (Recalculate)":
                            continue

                        detected = detect_unit(df, logical, real_col)
                        prev_detected_key = f"{key}_detected"

                        if (key not in st.session_state or st.session_state.get(prev_detected_key) != detected):
                            st.session_state[key] = detected
                            st.session_state[prev_detected_key] = detected
                        unit = st.selectbox("",["deg/30m", "deg/100ft"], key=key)
                    else:
                        unit = "m"
                    unit_map[logical] = {"column": real_col, "unit": unit}

    md_unit = unit_map.get("md", {}).get("unit", "m")
    if md_unit == "ft":
        df.attrs["dls_ref_unit"] = "deg/100ft"
    else:
        df.attrs["dls_ref_unit"] = "deg/30m"

    return unit_map

def convert_to_metric(df, unit_map):
    df = df.copy()

    for logical, meta in unit_map.items():
        col = meta["column"]
        unit = meta["unit"]

        if col not in df.columns:
            continue

        df[col] = pd.to_numeric(df[col], errors="coerce")
        utype = get_unit_type_from_logical(logical)

        if utype == "length":
            if unit == "ft":
                df[col] *= 0.3048
        elif utype == "dls":
            if unit == "deg/100ft":
                df[col] = df[col] / 30.48
            elif unit == "deg/30m":
                df[col] = df[col] / 30

    df.attrs["engine_unit"] = "metric"
    return df

def convert_to_output(df, output_unit, unit_map):
    df = df.copy()
    column_units = {}

    for logical, meta in unit_map.items():
        col = meta["column"]

        if col not in df.columns:
            continue

        utype = get_unit_type_from_logical(logical)

        if utype == "length":
            if output_unit == "Imperial (ft)":
                df[col] /= 0.3048
                column_units[col] = "ft"
            else:
                column_units[col] = "m"

        elif utype == "angle":
            column_units[col] = "deg"

    if "dls" in df.columns:
        source = df.attrs.get("dls_source", "computed")
        if source == "computed":
            column_units["dls"] = "deg/100ft" if output_unit == "Imperial (ft)" else "deg/30m"
        else:
            column_units["dls"] = "deg/100ft" if output_unit == "Imperial (ft)" else "deg/30m"

    if "dls" in df.columns:
        if output_unit == "Imperial (ft)":
            df["dls"] = df["dls"] * 30.48
            column_units["dls"] = "deg/100ft"
        else:
            df["dls"] = df["dls"] * 30
            column_units["dls"] = "deg/30m"

    if "x" in df.columns:
        column_units["x"] = "ft" if output_unit == "Imperial (ft)" else "m"

    if "y" in df.columns:
        column_units["y"] = "ft" if output_unit == "Imperial (ft)" else "m"

    if "tvd" in df.columns:
        column_units["tvd"] = "ft" if output_unit == "Imperial (ft)" else "m"

    if "lat" in df.columns:
        column_units["lat"] = "deg"
    if "lon" in df.columns:
        column_units["lon"] = "deg"

    if "x_utm" in df.columns:
        column_units["x_utm"] = "m"
    if "y_utm" in df.columns:
        column_units["y_utm"] = "m"

    if "x_local" in df.columns:
        column_units["x_local"] = column_units.get("x", "m")
    if "y_local" in df.columns:
        column_units["y_local"] = column_units.get("y", "m")

    df.attrs["units"] = column_units
    return df

def auto_detect_column(cols, patterns):
    for p in patterns:
        for c in cols:
            if p in c:
                return c
    return None

def clean_number(v):
    if v is None:
        return None
    if isinstance(v, (int, float)) and v == 0:
        return None
    return v

# ======================================================
# MODE CONFIG
# ======================================================
MODE_CONFIG = {
    "Auto Mapping": {
        "show_xy": False,
        "show_coord_type": False,
        "show_survey": True,
        "force_survey": False
    },
    "Use Survey (Recalculate)": {
        "show_xy": False,
        "show_coord_type": False,
        "show_survey": True,
        "force_survey": True
    },
    "Use X/Y (Raw Mapping)": {
        "show_xy": True,
        "show_coord_type": True,
        "show_survey": False,
        "force_survey": False
    }
}

# ======================================================
# COLUMN MAPPER
# ======================================================
def trajectory_column_mapper(df, key_prefix="0", calc_mode="Auto"):
    cfg = MODE_CONFIG[calc_mode]
    cols = df.columns.tolist()

    # =========================
    # AUTO DETECTION
    # =========================
    md_default = auto_detect_column(cols, DEFAULT_COLUMN_PATTERNS["md"])
    tvd_default = auto_detect_column(cols, DEFAULT_COLUMN_PATTERNS["tvd"])
    coord_type = "Local (NEU)"
    def resolve_xy_defaults(cols, coord_type, calc_mode):
        cols_lower = {c.lower(): c for c in cols}

        def match(priority_list):
            for p in priority_list:
                for c_lower, c_real in cols_lower.items():
                    if p == c_lower or p in c_lower:
                        return c_real
            return None

        if calc_mode == "Auto Mapping":
            return match(PRIORITY_X), match(PRIORITY_Y)

        if calc_mode == "Use X/Y (Raw Mapping)":
            x = match(UI_PRIORITY_X.get(coord_type, []))
            y = match(UI_PRIORITY_Y.get(coord_type, []))

            if x is None:
                x = match(DEFAULT_COLUMN_PATTERNS["x"])
            if y is None:
                y = match(DEFAULT_COLUMN_PATTERNS["y"])

            return x, y

        return match(DEFAULT_COLUMN_PATTERNS["x"]), match(DEFAULT_COLUMN_PATTERNS["y"])

    x_default, y_default = resolve_xy_defaults(cols, coord_type, calc_mode)
    inc_default = auto_detect_column(cols, DEFAULT_COLUMN_PATTERNS["inclination"])
    azi_default = auto_detect_column(cols, DEFAULT_COLUMN_PATTERNS["azimuth"])
    coord_type = "Local (NEU)"
    utm_zone = None
    hemisphere = None

    # =========================
    # COORD TYPE (ONLY IF RAW)
    # =========================
    if cfg["show_coord_type"]:
        with st.container():
            coord_type = st.selectbox(
                "Coordinate Type",
                ["Local (NEU)", "UTM (Global)", "Lat/Lon"],
                key=f"{key_prefix}_coord_type"
            )

    use_xy = cfg["show_xy"]
    use_survey = cfg["show_survey"]

    # =====================================
    # AUTO MAPPING = NO UI COLUMN MAPPING
    # =====================================
    if calc_mode == "Auto Mapping":

        mapped_cols = {
            "md": md_default,
            "tvd": tvd_default,
            "x": x_default,
            "y": y_default,
            "inclination": inc_default,
            "azimuth": azi_default,
            "dls": auto_detect_column(cols, ["dls", "dogleg"])
        }

        # =============================
        # BUILD UNIT MAP ONLY
        # =============================
        with st.expander("📏 Unit Mapping", expanded=False):
            unit_map = build_unit_map(df, mapped_cols, key_prefix, calc_mode)

        # =============================
        # BUILD OUTPUT DF
        # =============================
        mapped = pd.DataFrame()

        for logical, col in mapped_cols.items():

            if col is None:
                continue

            if col in df.columns:
                mapped[logical] = df[col]

        # metadata
        mapped.attrs["coord_type"] = "Local (NEU)"
        mapped.attrs["is_global"] = False
        mapped.attrs["utm_zone"] = None
        mapped.attrs["hemisphere"] = None
        mapped.attrs["survey_method"] = "Minimum Curvature"
        mapped.attrs["unit_map"] = unit_map

        return mapped

    # =========================
    # ROW 1: MD + TVD (ALWAYS FULL WIDTH CLEAN)
    # =========================
    with st.container():
        cfg = MODE_CONFIG[calc_mode]
        if cfg["show_xy"]:
            col_md, col_tvd = st.columns(2)
        else:
            col_md, col_tvd = st.columns([1, 1])
        with col_md:
            md = st.selectbox(
                "Measured Depth (MD)",
                cols,
                index=cols.index(md_default) if md_default in cols else 0,
                key=f"{key_prefix}_md"
            )
        with col_tvd:
            if cfg["show_xy"]:
                tvd = st.selectbox(
                    "True Vertical Depth (TVD)",
                    cols,
                    index=cols.index(tvd_default) if tvd_default in cols else 0,
                    key=f"{key_prefix}_tvd"
                )
            else:
                tvd = st.selectbox(
                    "True Vertical Depth (TVD)",
                    cols,
                    index=cols.index(tvd_default) if tvd_default in cols else 0,
                    key=f"{key_prefix}_tvd",
                    disabled=True
                )

    # =========================
    # ROW 2: XY (ONLY IF RAW MODE)
    # =========================
    if calc_mode == "Use X/Y (Raw Mapping)":
        with st.container():
            if coord_type == "Lat/Lon":
                x_label, y_label = "Longitude", "Latitude"
            elif coord_type == "UTM (Global)":
                x_label, y_label = "Easting", "Northing"
            else:
                x_label, y_label = "X (Local East)", "Y (Local North)"

            col1, col2 = st.columns(2)
            with col1:
                x = st.selectbox(
                    x_label,
                    cols,
                    index=cols.index(x_default) if x_default in cols else 0,
                    key=f"{key_prefix}_x"
                )

            with col2:
                y = st.selectbox(
                    y_label,
                    cols,
                    index=cols.index(y_default) if y_default in cols else 0,
                    key=f"{key_prefix}_y"
                )

            if coord_type == "UTM (Global)":
                col3, col4 = st.columns(2)
                with col3:
                    utm_zone = st.number_input("UTM Zone (1-60)", 1, 60, 48, key=f"{key_prefix}_utm_zone")

                with col4:
                    hemisphere = st.selectbox("Hemisphere", ["North", "South"], key=f"{key_prefix}_utm_hemi")

    # =========================
    # ROW 3: SURVEY (ONLY IF ENABLED)
    # =========================
    survey_method = None
    if use_survey:
        with st.container():
            col_inc, col_azi = st.columns(2)

            with col_inc:
                inc = st.selectbox(
                    "Inclination",
                    [None] + cols,
                    index=(cols.index(inc_default) + 1) if inc_default in cols else 0,
                    key=f"{key_prefix}_inc"
                )

            with col_azi:
                azi = st.selectbox(
                    "Azimuth",
                    [None] + cols,
                    index=(cols.index(azi_default) + 1) if azi_default in cols else 0,
                    key=f"{key_prefix}_azi"
                )
        if calc_mode == "Use Survey (Recalculate)":
            survey_method = st.selectbox(
                "Survey Calculation Method",
                [
                    "Minimum Curvature",
                    "Balanced Tangential",
                    "Radius of Curvature",
                    "Tangential"
                ],
                key=f"{key_prefix}_survey_method"
            )
        else:
            survey_method = "Minimum Curvature"  # default tanpa UI
    else:
        inc = None
        azi = None

    dls_default = auto_detect_column(cols, ["dls", "dogleg"])

    dls = None
    if calc_mode != "Use Survey (Recalculate)" and "dls" in cols:
        dls = st.selectbox(
            "Dogleg Severity (DLS)",
            [None] + cols,
            index=(cols.index(dls_default) + 1) if dls_default in cols else 0,
            key=f"{key_prefix}_dls"
        )

    mapped_cols = {
        "md": md,
        "tvd": tvd,
        "x": (
            x if "x" in locals()
            else x_default if calc_mode == "Auto Mapping"
            else None
        ),
        "y": (
            y if "y" in locals()
            else y_default if calc_mode == "Auto Mapping"
            else None
        ),
        "inclination": inc,
        "azimuth": azi,
        "dls": dls   # 🔥 TAMBAHKAN INI
    }
    with st.expander("📏 Unit Mapping", expanded=False):
        unit_map = build_unit_map(df, mapped_cols, key_prefix, calc_mode)
    # =========================
    # OUTPUT (UNCHANGED)
    # =========================
    mapped = pd.DataFrame({
        "md": df[md],
        "tvd": df[tvd]
    })

    if calc_mode == "Auto Mapping":

        if x_default and x_default in df.columns:
            mapped["x"] = df[x_default]

        if y_default and y_default in df.columns:
            mapped["y"] = df[y_default]

    # =====================================
    # RAW XY MODE
    # =====================================
    elif cfg["show_xy"]:
        mapped["x"] = df[x]
        mapped["y"] = df[y]

    if inc:
        mapped["inclination"] = df[inc]
    if azi:
        mapped["azimuth"] = df[azi]

    if dls:
        mapped["dls"] = df[dls]

    mapped.attrs["coord_type"] = coord_type
    mapped.attrs["is_global"] = coord_type in ["UTM (Global)", "Lat/Lon"]
    mapped.attrs["utm_zone"] = utm_zone
    mapped.attrs["hemisphere"] = hemisphere
    mapped.attrs["survey_method"] = survey_method
    mapped.attrs["unit_map"] = unit_map
    
    return mapped

def latlon_to_utm(lat, lon, zone, hemisphere):
    epsg = 32600 + zone if hemisphere == "North" else 32700 + zone
    transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)

    lon = np.asarray(lon)
    lat = np.asarray(lat)

    x, y = transformer.transform(lon, lat)
    return x, y

def utm_to_latlon(x, y, zone, hemisphere="North"):
    epsg = 32600 + zone if hemisphere == "North" else 32700 + zone
    transformer = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lon, lat = transformer.transform(x, y)
    return lat, lon

def build_xy_from_survey(df, method="Minimum Curvature"):
    if not {"md","inclination","azimuth"} <= set(df.columns):
        return df

    md = df["md"].values
    inc = np.radians(df["inclination"].values)
    azi = np.radians(df["azimuth"].values)

    x = np.zeros(len(df))
    y = np.zeros(len(df))
    z = np.zeros(len(df))

    for i in range(1, len(df)):

        dmd = md[i] - md[i-1]
        if dmd <= 0:
            continue
        if method == "Tangential":
            dx = dmd * np.sin(inc[i]) * np.sin(azi[i])
            dy = dmd * np.sin(inc[i]) * np.cos(azi[i])
            dz = dmd * np.cos(inc[i])
        elif method == "Balanced Tangential":
            dx = dmd/2 * (np.sin(inc[i-1])*np.sin(azi[i-1]) + np.sin(inc[i])*np.sin(azi[i]))
            dy = dmd/2 * (np.sin(inc[i-1])*np.cos(azi[i-1]) + np.sin(inc[i])*np.cos(azi[i]))
            dz = dmd/2 * (np.cos(inc[i-1]) + np.cos(inc[i]))
        elif method == "Radius of Curvature":
            rf = 1
            dx = dmd * rf * np.sin((inc[i-1]+inc[i])/2) * np.sin((azi[i-1]+azi[i])/2)
            dy = dmd * rf * np.sin((inc[i-1]+inc[i])/2) * np.cos((azi[i-1]+azi[i])/2)
            dz = dmd * rf * np.cos((inc[i-1]+inc[i])/2)
        else:
            dogleg = np.arccos(
                np.sin(inc[i-1]) * np.sin(inc[i]) * np.cos(azi[i] - azi[i-1]) +
                np.cos(inc[i-1]) * np.cos(inc[i]))
            rf = 1 if dogleg == 0 else (2/dogleg) * np.tan(dogleg/2)
            dx = dmd * rf * np.sin(inc[i]) * np.sin(azi[i])
            dy = dmd * rf * np.sin(inc[i]) * np.cos(azi[i])
            dz = dmd * rf * np.cos(inc[i])

        x[i] = x[i-1] + dx
        y[i] = y[i-1] + dy
        z[i] = z[i-1] + dz

    df["x"] = x
    df["y"] = y
    if "tvd" not in df.columns or df["tvd"].isna().all():
        df["tvd"] = z

    df["x"] = x.astype(float)
    df["y"] = y.astype(float)
    df["tvd"] = z.astype(float)

    return df

def resolve_coordinates(df, wellhead, calc_mode):

    coord_type = df.attrs.get("coord_type", "Local (NEU)")
    is_global = df.attrs.get("is_global", False)

    df = df.copy()
    for c in ["x", "y", "md", "tvd"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    if calc_mode == "Use Survey (Recalculate)":

        required = {"md", "inclination", "azimuth"}

        if not required <= set(df.columns):
            st.error("❌ Survey recalculation requires MD, Inclination, and Azimuth columns")
            return df

        method = df.attrs.get("survey_method", "Minimum Curvature")
        df = build_xy_from_survey(df, method)

    # =====================================
    # 1. TRAJECTORY GENERATION
    # =====================================
    if calc_mode == "Use Survey (Recalculate)":
        method = df.attrs.get("survey_method", "Minimum Curvature")
        df = build_xy_from_survey(df, method)

    elif calc_mode == "Auto Mapping":
        if "tvd" not in df.columns or df["tvd"].isna().all():
            st.error("❌ TVD column not found or empty in Auto Mapping mode")
            st.info("👉 Please switch to 'Use Survey (Recalculate)' mode")
            return df

        if not {"x", "y"} <= set(df.columns):
            st.warning("⚠ X/Y not found → spatial analysis may be limited")

    # =====================================
    # APPLY WELLHEAD ONLY FOR LOCAL DATA
    # =====================================
    if {"x","y"} <= set(df.columns) and coord_type == "Local (NEU)":
        if wellhead.get("lat") is not None and calc_mode != "Use X/Y (Raw Mapping)":

            lat0 = wellhead["lat"]
            lon0 = wellhead["lon"]

            meters_to_deg_lat = 1 / 111320
            meters_to_deg_lon = 1 / (111320 * np.cos(np.radians(lat0)))

            df["lat"] = lat0 + df["y"] * meters_to_deg_lat
            df["lon"] = lon0 + df["x"] * meters_to_deg_lon
            df.attrs["is_global"] = True

        elif has_valid_utm(wellhead):
            df["x_utm"] = df["x"] + wellhead["utm_x"]
            df["y_utm"] = df["y"] + wellhead["utm_y"]

    # =====================================
    # HANDLE COORDINATES (FIXED)
    # =====================================
    if coord_type == "Lat/Lon" and calc_mode == "Use X/Y (Raw Mapping)":

        # ONLY valid kalau user upload lat/lon
        df["lat"] = pd.to_numeric(df["y"], errors="coerce")
        df["lon"] = pd.to_numeric(df["x"], errors="coerce")

    elif coord_type == "UTM (Global)":
        df["x_utm"] = pd.to_numeric(df["x"], errors="coerce")
        df["y_utm"] = pd.to_numeric(df["y"], errors="coerce")

    elif coord_type == "Local (NEU)":
        df["x_local"] = pd.to_numeric(df["x"], errors="coerce")
        df["y_local"] = pd.to_numeric(df["y"], errors="coerce")

        if has_valid_utm(wellhead):
            df["x_utm"] = df["x_local"] + wellhead["utm_x"]
            df["y_utm"] = df["y_local"] + wellhead["utm_y"]

        elif has_valid_latlon(wellhead):
            wh_x, wh_y = latlon_to_utm(
                wellhead["lat"],
                wellhead["lon"],
                wellhead.get("utm_zone"),
                wellhead.get("hemisphere")
            )

            df["x_utm"] = df["x_local"] + wh_x
            df["y_utm"] = df["y_local"] + wh_y

    else:
        df["lat"] = None
        df["lon"] = None
            
    # =====================================
    # 3. SAVE LOCAL (NEU)
    # =====================================
    df["x_local"] = df["x"].copy()
    df["y_local"] = df["y"].copy()

    # =====================================
    # 4. APPLY WELLHEAD → GLOBAL UTM
    # =====================================
    mode = wellhead.get("mode", "None")
    if coord_type == "Local (NEU)":
        if mode == "UTM":

            if wellhead.get("utm_x") is not None and wellhead.get("utm_y") is not None:
                df["x"] = df["x_local"] + wellhead["utm_x"]
                df["y"] = df["y_local"] + wellhead["utm_y"]

        elif mode == "Lat/Lon":
            if wellhead.get("lat") is not None and wellhead.get("lon") is not None:
                utm_x, utm_y = latlon_to_utm(
                    wellhead["lat"],
                    wellhead["lon"],
                    wellhead.get("utm_zone"),
                    wellhead.get("hemisphere", "North")
                )
                df["x"] = df["x_local"] + utm_x
                df["y"] = df["y_local"] + utm_y
                df.attrs["is_global"] = True

        elif mode == "Both (Auto Resolve)":
            if has_valid_utm(wellhead):

                df["x"] = df["x_local"] + wellhead["utm_x"]
                df["y"] = df["y_local"] + wellhead["utm_y"]

            elif has_valid_latlon(wellhead):
                utm_x, utm_y = latlon_to_utm(
                    wellhead["lat"],
                    wellhead["lon"],
                    wellhead.get("utm_zone"),
                    wellhead.get("hemisphere", "North")
                )
                df["x"] = df["x_local"] + utm_x
                df["y"] = df["y_local"] + utm_y

            else:
                df["x"] = df["x_local"]
                df["y"] = df["y_local"]

    df["x_view"] = df["x_local"]
    df["y_view"] = df["y_local"]

    if coord_type == "Lat/Lon":
        df["x_view"] = df["lon"]
        df["y_view"] = df["lat"]
        df.attrs["is_global"] = True

    elif coord_type == "UTM (Global)":
        df["x_view"] = df["x_utm"]
        df["y_view"] = df["y_utm"]
        df.attrs["is_global"] = True

    else:
        df["x_view"] = df["x_local"]
        df["y_view"] = df["y_local"]
        df.attrs["is_global"] = False

    # =====================================
    # 5. SAVE METADATA (CRITICAL FOR VIEW)
    # =====================================
    zone = wellhead.get("utm_zone") or df.attrs.get("utm_zone")
    hemi = wellhead.get("hemisphere") or df.attrs.get("hemisphere")

    # AUTO DETECT zone dari lon kalau tidak ada
    if zone is None and wellhead.get("lon") is not None:
        zone = int((wellhead["lon"] + 180) / 6) + 1

    # AUTO DETECT hemisphere dari lat
    if hemi not in ["North", "South"] and wellhead.get("lat") is not None:
        hemi = "North" if wellhead["lat"] >= 0 else "South"

    df.attrs["utm_zone"] = int(zone) if zone is not None else 48
    df.attrs["hemisphere"] = hemi if hemi in ["North", "South"] else "North"

    return df

@st.cache_data(show_spinner=False)
def cached_resolve(df, wellhead, calc_mode):
    return resolve_coordinates(df, wellhead, calc_mode)

# =====================================
# FORMAT VIEW (DISPLAY ONLY)
# =====================================
def format_coordinates(df):
    df = df.copy()

    if "x_view" in df and "y_view" in df:
        is_global = df.attrs.get("is_global", False)

        if is_global:
            if "lat" in df and df["lat"].notna().any():
                df["x_display"] = df["x_view"].round(6)
                df["y_display"] = df["y_view"].round(6)

            else:
                df["x_display"] = df["x_view"].round(2)
                df["y_display"] = df["y_view"].round(2)
        else:
            df["x_display"] = df["x_view"].round(2)
            df["y_display"] = df["y_view"].round(2)

    return df

# ======================================================
# RESAMPLE
# ======================================================
def resample_trajectory(df,step):
    new_md = np.arange(df.md.min(),df.md.max(),step)
    new_df = pd.DataFrame({"md":new_md})
    for c in df.columns:
        if c=="md":
            continue
        if np.issubdtype(df[c].dtype,np.number):
            new_df[c] = np.interp(new_md,df.md,df[c])
    return new_df

# ======================================================
# DLS
# ======================================================
def compute_dls(df):
    inc = np.radians(df.inclination)
    azi = np.radians(df.azimuth)

    dls = np.zeros(len(df))

    for i in range(1, len(df)):
        dmd = df.md.iloc[i] - df.md.iloc[i-1]
        if dmd <= 0:
            continue

        dogleg = np.arccos(
            np.sin(inc[i-1]) * np.sin(inc[i]) * np.cos(azi[i] - azi[i-1]) +
            np.cos(inc[i-1]) * np.cos(inc[i])
        )

        # 🔥 PURE BASE UNIT
        dls[i] = np.degrees(dogleg) / dmd   # deg per meter

    return dls

def convert_dls_values(df, from_unit, to_unit):
    if from_unit == to_unit:
        return df

    if from_unit == "deg/100ft" and to_unit == "deg/30m":
        df["dls"] = df["dls"] * (30 / 30.48)

    elif from_unit == "deg/30m" and to_unit == "deg/100ft":
        df["dls"] = df["dls"] * (30.48 / 30)

    return df

def compute_advanced_metrics(df, mode="Standard"):
    df = df.copy()

    df["displacement"] = np.sqrt(df["x_local"]**2 + df["y_local"]**2)

    if "azimuth" in df.columns:
        azi0 = np.radians(df["azimuth"].iloc[0])  # 🔥 azimuth awal (reference)
        df["vertical_section"] = (df["x_local"] * np.sin(azi0) + df["y_local"] * np.cos(azi0))

    # build & turn rate
    if {"inclination","azimuth","md"} <= set(df.columns):
        dmd = df["md"].diff()
        df["build_rate"] = df["inclination"].diff() / dmd
        df["turn_rate"] = df["azimuth"].diff() / dmd

    # cumulative DLS
    if "dls" in df.columns:
        df["cum_dls"] = df["dls"].fillna(0).cumsum()

    # quality flag
    df["quality_flag"] = "OK"
    if "dls" in df:
        df.loc[df["dls"] > 10, "quality_flag"] = "HIGH_DLS"
    if df["md"].diff().min() <= 0:
        df["quality_flag"] = "BAD_MD"

    if mode == "Oilfield projection":
        # VS pakai azimuth awal (industry standard)
        azi0 = np.radians(df["azimuth"].iloc[0])
        df["vertical_section"] = df["x"] * np.sin(azi0) + df["y"] * np.cos(azi0)

    elif mode == "High precision cumulative":
        if "dls" in df.columns:
            df["cum_dls"] = np.sqrt(np.cumsum(df["dls"]**2))

    return df

# ======================================================
# 2D VIEWER
# ======================================================
def plot_2d(df, x_col, y_col):
    units = df.attrs.get("units", {})

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df[x_col],
            y=df[y_col],
            mode="lines+markers"
        )
    )

    fig.update_layout(
        xaxis_title=f"{x_col} ({units.get(x_col,'')})",
        yaxis_title=f"{y_col} ({units.get(y_col,'')})",
        height=450
    )

    # =====================================
    # 🔥 SMART FORMAT (ENGINEERING STYLE)
    # =====================================
    def get_format(col):
        col_lower = col.lower()

        if "lat" in col_lower or "lon" in col_lower:
            return ".3f"

        return ".0f"

    fig.update_xaxes(tickformat=get_format(x_col))
    fig.update_yaxes(tickformat=get_format(y_col))

    if y_col.lower() == "tvd":
        fig.update_yaxes(autorange="reversed")

    return fig

# ======================================================
# METRICS
# ======================================================
def compute_metrics(df):
    df = df.copy()

    for c in ["x", "y", "md", "tvd", "inclination", "azimuth", "dls"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    m = {}

    m["Total MD"] = df["md"].max()
    m["Final TVD"] = df["tvd"].iloc[-1]

    # displacement SAFE
    x = df.get("x_local", df["x"])
    y = df.get("y_local", df["y"])

    disp = np.sqrt(x**2 + y**2)
    m["Max displacement"] = disp.max()

    if "inclination" in df.columns:
        m["Max inclination"] = df["inclination"].max()

    if "dls" in df.columns:
        m["Max DLS"] = df["dls"].max()

    # =============================
    # ADVANCED METRICS
    # =============================
    # total horizontal displacement (end point)
    if {"x","y"} <= set(df.columns):
        m["Total horizontal displacement"] = np.sqrt(
            x.iloc[-1]**2 + y.iloc[-1]**2
        )

    # vertical section (simple proxy)
    if "vertical_section" in df:
        m["Vertical section"] = df["vertical_section"].iloc[-1]

    # average DLS
    if "dls" in df:
        m["Avg DLS"] = df["dls"].mean()

    return m

# ======================================================
# STYLE CONTROLS
# ======================================================
def trajectory_style_controls(prefix="style"):
    c1,c2,c3 = st.columns(3)
    with c1:
        lw = st.slider("Line thickness",1,10,4, key=f"{prefix}_lw")
        markers = st.checkbox("Show markers", True, key=f"{prefix}_markers")

    with c2:
        arrows = st.checkbox("Show direction arrows", key=f"{prefix}_arrows")
        highlight_dls = st.checkbox("Highlight dogleg severity", key=f"{prefix}_dls")

    with c3:
        color = st.color_picker("Trajectory color", "#1f77b4", key=f"{prefix}_color")

    with st.expander("🎯 Marker Settings", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            wh_color = st.color_picker("Wellhead color", "#00FF00", key=f"{prefix}_wh_color")
        with col2:
            td_color = st.color_picker("TD color", "#FF0000", key=f"{prefix}_td_color")
        with col3:
            kop_color = st.color_picker("KOP color", "#FFA500", key=f"{prefix}_kop_color")

        marker_symbol = st.selectbox("Marker symbol", ["circle","diamond","square","cross","x"], key=f"{prefix}_marker_symbol")

    return dict(
        line_width=lw,
        markers=markers,
        color=color,
        arrows=arrows,
        highlight_dls=highlight_dls,
        wh_color=wh_color,
        td_color=td_color,
        kop_color=kop_color,
        marker_symbol=marker_symbol
    )

def transform_view(df, mode):

    z = df["tvd"].values
    utm_zone = df.attrs.get("utm_zone", 48)
    hemisphere = df.attrs.get("hemisphere", "North")

    # ===============================
    # LOCAL
    # ===============================
    if mode == "Survey Local (NEU)":
        return df["x_local"].values, df["y_local"].values, z

    # ===============================
    # UTM VIEW
    # ===============================
    elif mode == "UTM (Easting/Northing)":

        if "x_utm" in df and df["x_utm"].notna().any():
            return df["x_utm"].values, df["y_utm"].values, z

        # fallback dari latlon → convert ke UTM
        elif "lat" in df and df["lat"].notna().any():
            x, y = latlon_to_utm(
                df["lat"].values,
                df["lon"].values,
                utm_zone,
                hemisphere
            )
            return x, y, z

        else:
            return df["x"].values, df["y"].values, z

    # ===============================
    # LATLON VIEW
    # ===============================
    elif mode == "Lat / Long (WGS84)":

        if "lat" in df and df["lat"].notna().any():
            return df["lon"].values, df["lat"].values, z

        elif "x_utm" in df and df["x_utm"].notna().any():
            lat, lon = utm_to_latlon(
                df["x_utm"].values,
                df["y_utm"].values,
                utm_zone,
                hemisphere
            )
            return lon, lat, z

        else:
            return df["x"].values, df["y"].values, z

    return df["x"].values, df["y"].values, z

def create_wellhead(lat=None, lon=None, utm_x=None, utm_y=None, utm_zone=None, hemisphere="North"):
    return {
        "lat": lat,
        "lon": lon,
        "utm_x": utm_x,
        "utm_y": utm_y,
        "utm_zone": utm_zone,
        "hemisphere": hemisphere,
        "has_latlon": lat is not None and lon is not None,
        "has_utm": utm_x is not None and utm_y is not None
    }

def resolve_wellhead_mode(lat, lon, utm_x, utm_y):
    has_latlon = lat is not None and lon is not None
    has_utm = utm_x is not None and utm_y is not None

    if has_latlon and has_utm:
        return "Both (Auto Resolve)"
    elif has_utm:
        return "UTM"
    elif has_latlon:
        return "Lat/Lon"
    else:
        return "None"

def generate_wellhead_template():
    df = pd.DataFrame([
        {
            "well": "WELL_A",
            "lat": -6.200000,
            "lon": 106.816666,
            "utm_x": 699000,
            "utm_y": 9310000,
            "utm_zone": 48,
            "hemisphere": "North"
        },
        {
            "well": "WELL_B",
            "lat": None,
            "lon": None,
            "utm_x": 700000,
            "utm_y": 9310500,
            "utm_zone": 48,
            "hemisphere": "North"
        }
    ])
    return df


def get_wellhead_for_name(name, wh_df):

    if wh_df is None:
        return create_wellhead()

    row = wh_df[wh_df["well"] == name.lower()]

    if row.empty:
        return create_wellhead()

    row = row.iloc[0]

    def safe_val(v):
        if pd.isna(v):
            return None
        return v

    return {
        "lat": safe_val(row.get("lat")),
        "lon": safe_val(row.get("lon")),
        "utm_x": safe_val(row.get("utm_x")),
        "utm_y": safe_val(row.get("utm_y")),
        "utm_zone": safe_val(row.get("utm_zone", 48)),
        "hemisphere": row.get("hemisphere", "North"),
        "mode": resolve_wellhead_mode(
            safe_val(row.get("lat")),
            safe_val(row.get("lon")),
            safe_val(row.get("utm_x")),
            safe_val(row.get("utm_y"))
        )
    }

def normalize_wellhead_df(df):
    if df is None or df.empty:
        return None

    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    # =========================
    # FIX 1: normalize hemisphere
    # =========================
    if "hemisphere" not in df.columns:
        df["hemisphere"] = "North"

    df["hemisphere"] = (
        df["hemisphere"]
        .astype(str)
        .str.strip()
        .str.upper()
        .map({
            "N": "North",
            "NORTH": "North",
            "S": "South",
            "SOUTH": "South"
        })
    )

    # fallback kalau aneh
    df["hemisphere"] = df["hemisphere"].fillna("North")

    # =========================
    # FIX 2: ensure numeric zone
    # =========================
    if "utm_zone" not in df.columns:
        df["utm_zone"] = 48

    df["utm_zone"] = pd.to_numeric(df["utm_zone"], errors="coerce").fillna(48).astype(int)

    # =========================
    # FIX 3: normalize well name
    # =========================
    if "well" in df.columns:
        df["well"] = df["well"].astype(str).str.lower().str.strip()

    return df

def merge_wellhead(file_wh, ui_wh, prefix=None, index=None):
    merged = file_wh.copy()

    for k, v in ui_wh.items():

        # special handling untuk hemisphere & zone
        if k in ["hemisphere", "utm_zone"]:
            key = f"{k}_{index}"

            # hanya override kalau user benar-benar ubah dari session_state
            if key in st.session_state:
                if st.session_state[key] != file_wh.get(k):
                    merged[k] = st.session_state[key]
            continue

        # default behavior
        if v is not None:
            merged[k] = v

    merged["mode"] = resolve_wellhead_mode(
        merged.get("lat"),
        merged.get("lon"),
        merged.get("utm_x"),
        merged.get("utm_y")
    )

    return merged

def apply_reference(df, reference, wellhead):
    if reference == "True North":
        return df

    if reference == "Magnetic North":
        declination = wellhead.get("declination", -2)  # fallback
        angle = np.radians(declination)

    elif reference == "Local Grid":
        grid_rotation = wellhead.get("grid_rotation", 0)
        angle = np.radians(grid_rotation)

    else:
        return df

    x = df["x"].values
    y = df["y"].values

    df["x"] = x*np.cos(angle) - y*np.sin(angle)
    df["y"] = x*np.sin(angle) + y*np.cos(angle)

    return df

def add_units_to_header(df):
    df = df.copy()

    units = df.attrs.get("units", {})
    new_cols = []

    for col in df.columns:
        unit = units.get(col)

        # 🔥 RENAME X/Y → EASTING/NORTHING
        if col == "x":
            label = "Easting"
        elif col == "y":
            label = "Northing"
        elif col == "x_utm":
            label = "UTM Easting"
        elif col == "y_utm":
            label = "UTM Northing"
        elif col == "x_local":
            label = "Local Easting"
        elif col == "y_local":
            label = "Local Northing"
        elif col == "lat":
            label = "Latitude"
        elif col == "lon":
            label = "Longitude"
        else:
            label = col

        if unit:
            new_cols.append(f"{label} ({unit})")
        else:
            new_cols.append(label)

    df.columns = new_cols
    return df

def add_utm_zone_column(df):
    df = df.copy()

    zone = df.attrs.get("utm_zone")
    hemi = df.attrs.get("hemisphere")

    if zone is None or hemi is None:
        return df

    hemi_short = "N" if hemi == "North" else "S"

    df["Zone"] = f"{int(zone)}{hemi_short}"

    return df

def add_units_to_index(df):
    df = df.copy()
    units = df.attrs.get("units", {})
    new_index = []
    for idx in df.index:
        unit = units.get(idx)

        # label rename (reuse logic kamu)
        if idx == "x":
            label = "Easting"
        elif idx == "y":
            label = "Northing"
        elif idx == "x_utm":
            label = "UTM Easting"
        elif idx == "y_utm":
            label = "UTM Northing"
        elif idx == "x_local":
            label = "Local Easting"
        elif idx == "y_local":
            label = "Local Northing"
        elif idx == "lat":
            label = "Latitude"
        elif idx == "lon":
            label = "Longitude"
        else:
            label = idx

        if unit:
            new_index.append(f"{label} ({unit})")
        else:
            new_index.append(label)

    df.index = new_index
    return df

# ======================================================
# MAIN
# ======================================================
def render_trajectory_tab(df_trajectory):
    global_3d_mode = st.session_state.get("global_3d_mode", "Auto")
    # session state untuk delete
    if "deleted_wells" not in st.session_state:
        st.session_state.deleted_wells = set()

    if df_trajectory is None:
        st.info("Upload trajectory in Data Input tab")
        return

    st.header("🛰 Well Trajectory")

    if isinstance(df_trajectory,dict):
        traj_dict = df_trajectory
    else:
        traj_dict = {"Trajectory":df_trajectory}
    with st.expander("🛰 Global Trajectory Configuration", expanded=False):
        trajectories=[]
        with st.expander("📥 Wellhead Bulk Import", expanded=False):
            template_df = generate_wellhead_template()
            buf = BytesIO()
            with pd.ExcelWriter(buf, engine="xlsxwriter") as w:
                template_df.to_excel(w, sheet_name="wellhead_template", index=False)

            st.download_button(
                "⬇ Download Wellhead Template",
                buf.getvalue(),
                "wellhead_template.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            st.caption("Template columns must match manual input: " "lat, lon, utm_x, utm_y, utm_zone, hemisphere")

            wh_file = st.file_uploader("Upload Wellhead Excel", type=["xlsx"], key="wellhead_upload")

            if wh_file is not None:
                if ("wellhead_df_raw" not in st.session_state or st.session_state.get("wellhead_file_name") != wh_file.name):
                    st.session_state.wellhead_df_raw = pd.read_excel(wh_file)
                    st.session_state.wellhead_file_name = wh_file.name

            if "wellhead_df_raw" in st.session_state:
                st.subheader("📊 Preview Wellhead Data")
                edited_wh = st.data_editor(
                    st.session_state.wellhead_df_raw,
                    use_container_width=True,
                    height=250,
                    num_rows="dynamic",
                    key="wellhead_editor",
                    column_config={

                        "well": st.column_config.TextColumn("Well Name"),
                        "lat": st.column_config.NumberColumn("Latitude", format="%.8f"),
                        "lon": st.column_config.NumberColumn("Longitude", format="%.8f"),
                        "utm_x": st.column_config.NumberColumn("UTM Easting", format="%.2f"),
                        "utm_y": st.column_config.NumberColumn("UTM Northing", format="%.2f"),
                        "utm_zone": st.column_config.NumberColumn("UTM Zone"),
                        "hemisphere": st.column_config.SelectboxColumn("Hemisphere", options=["North", "South"]),
                    }
                )

                st.session_state.wellhead_df_raw = edited_wh.copy()
                wellhead_df = normalize_wellhead_df(edited_wh)
            else:
                wellhead_df = None

        # =============================
        # per well config
        # =============================
        for i,(name,df_raw) in enumerate(traj_dict.items()):

            # skip jika sudah di delete
            if name in st.session_state.deleted_wells:
                continue

            with st.expander(f"📍 {name}", expanded=(i==0)):
                head_l, head_r = st.columns([10,1])
                with head_l:
                    st.caption(f"Well: {name}")
                with head_r:
                    if st.button(
                        "🗑",
                        key=f"delete_{i}",
                        help="Delete trajectory"
                    ):
                        st.session_state.deleted_wells.add(name)
                        st.rerun()

                # divider optional biar clean
                st.divider()

                # =========================
                # AUTO-FILL FROM EXCEL
                # =========================
                file_wh = create_wellhead()
                if wellhead_df is not None:
                    file_wh = get_wellhead_for_name(name, wellhead_df)

                    def force_set(key, value):
                        if value is not None:
                            st.session_state[key] = value

                    force_set(f"lat_{i}", file_wh.get("lat"))
                    force_set(f"lon_{i}", file_wh.get("lon"))
                    force_set(f"utm_x_{i}", file_wh.get("utm_x"))
                    force_set(f"utm_y_{i}", file_wh.get("utm_y"))
                    force_set(f"utm_zone_{i}", file_wh.get("utm_zone"))
                    force_set(f"hemisphere_{i}", file_wh.get("hemisphere"))

                with st.expander("🌍 Wellhead Input", expanded=False):
                    c1, c2, c3= st.columns(3)
                    with c1:
                        well_lat = clean_number(st.number_input("Latitude", format="%.11f", key=f"lat_{i}"))
                        well_lon = clean_number(st.number_input("Longitude", format="%.11f", key=f"lon_{i}"))

                    with c2:
                        utm_x = clean_number(st.number_input("UTM Easting", format="%.11f", key=f"utm_x_{i}"))
                        utm_y = clean_number(st.number_input("UTM Northing", format="%.11f", key=f"utm_y_{i}"))
                    with c3:
                        utm_zone = st.number_input(
                            "UTM Zone (1-60)", min_value=1, max_value=60, value=48, key=f"utm_zone_{i}")
                        hemisphere = st.selectbox("Hemisphere", ["North", "South"], key=f"hemisphere_{i}")

                if wellhead_df is None:
                    well_lat = st.session_state.get(f"lat_{i}", well_lat)
                    well_lon = st.session_state.get(f"lon_{i}", well_lon)
                    utm_x = st.session_state.get(f"utm_x_{i}", utm_x)
                    utm_y = st.session_state.get(f"utm_y_{i}", utm_y)

                wellhead = {
                    "lat": well_lat,
                    "lon": well_lon,
                    "utm_x": utm_x,
                    "utm_y": utm_y,
                    "utm_zone": utm_zone,
                    "hemisphere": hemisphere,
                    "mode": resolve_wellhead_mode(well_lat, well_lon, utm_x, utm_y)
                }

                # main layout
                colA, colB = st.columns([1,1])

                with colA:
                    with st.expander("🧩 Column Mapping", expanded=True):
                        calc_mode = st.radio(
                            "Trajectory Mode",
                            [
                                "Auto Mapping",
                                "Use Survey (Recalculate)",
                                "Use X/Y (Raw Mapping)"
                            ],
                            key=f"traj_mode_{i}",
                            horizontal=True
                        )

                        # =============================
                        # CONDITIONAL MAPPER UI
                        # =============================
                        if calc_mode == "Use X/Y (Raw Mapping)":
                            st.warning("⚠️ Using RAW X/Y mapping — ensure columns are correct!")
                            df = trajectory_column_mapper(df_raw, str(i), calc_mode)

                        elif calc_mode == "Use Survey (Recalculate)":
                            df = trajectory_column_mapper(df_raw, str(i), calc_mode)

                            # 🔥 penting: buang x/y supaya tidak misleading
                            df = df.drop(columns=["x","y"], errors="ignore")
                        else:  # AUTO
                            df = trajectory_column_mapper(df_raw, str(i), calc_mode)

                            if calc_mode == "Auto Mapping":
                                st.info("📌 Auto Mapping: using trajectory as provided in file (no recalculation)")
                            else:
                                st.warning("⚠ Survey not found → fallback to X/Y mapping")

                        if wellhead["hemisphere"] not in ["North", "South"]:
                            st.warning(f"{name}: Invalid hemisphere, fallback to North")

                        unit_map = df.attrs.get("unit_map", {})

                        df = convert_to_metric(df, unit_map)
                        df = cached_resolve(df, wellhead, calc_mode)
                        if calc_mode == "Use Survey (Recalculate)":
                            df.attrs["tvd_source"] = "computed"

                        elif calc_mode == "Auto Mapping":
                            if "tvd" in df.columns and not df["tvd"].isna().all():
                                df.attrs["tvd_source"] = "original"
                            else:
                                df.attrs["tvd_source"] = "missing"

                        else:
                            df.attrs["tvd_source"] = "original"

                        # =====================================
                        # DLS SOURCE OF TRUTH (FIXED)
                        # =====================================
                        dls_col = unit_map.get("dls", {}).get("column")

                        has_survey = {"md", "inclination", "azimuth"} <= set(df.columns)

                        if dls_col and dls_col in df.columns:
                            df["dls"] = pd.to_numeric(df[dls_col], errors="coerce")
                            df.attrs["dls_source"] = "original"

                        elif has_survey:
                            df["dls"] = compute_dls(df)
                            df.attrs["dls_source"] = "computed"

                        else:
                            df["dls"] = np.nan
                            df.attrs["dls_source"] = "missing"

                        # ✅ VALIDASI TRAJECTORY (TAMBAHKAN DI SINI)
                        if df["x"].std() == 0 and df["y"].std() == 0:
                            st.warning("⚠️ Trajectory has no spatial variation")
                        if calc_mode == "Use X/Y (Raw Mapping)":
                            if df["x"].isna().all() or df["y"].isna().all():
                                st.error("❌ X/Y mapping invalid — all values are NaN")

                            if df["x"].std() == 0 and df["y"].std() == 0:
                                st.warning("⚠️ X/Y looks constant — possible wrong column mapping")
                with colB:
                    with st.expander("⚙️ Settings", expanded=True):

                        show = st.toggle(
                            "👁 Show trajectory",
                            value=True,
                            key=f"show_{i}"
                        )

                        output_unit = st.selectbox(
                            "Output Unit System",
                            ["Metric (m)", "Imperial (ft)"],
                            key=f"output_unit_{i}"
                        )

                        resample_step = st.number_input(
                            "Resample step",
                            min_value=0.0,
                            value=0.0,
                            step=1.0,
                            key=f"resample_{i}"
                        )

                        reference = st.selectbox(
                            "Reference",
                            ["Local Grid","True North","Magnetic North"],
                            key=f"ref_{i}"
                        )

                        is_plan = st.checkbox(
                            "Plot as PLAN trajectory",
                            key=f"plan_{i}"
                        )

                        style = trajectory_style_controls(f"style_{i}")
                        analytics_mode = st.selectbox(
                            "Analytics Mode",
                            ["Standard", "Oilfield projection", "High precision cumulative"],
                            key=f"analytics_{i}"
                        )

            # =============================
            # PROCESSING
            # =============================
            if resample_step > 0:
                attrs = df.attrs
                df = resample_trajectory(df, resample_step)
                df.attrs = attrs
            df = apply_reference(df, reference, wellhead)
            unit_map = df.attrs.get("unit_map", {})
            dls_col = unit_map.get("dls", {}).get("column")
            unit_map = df.attrs.get("unit_map", {})
            dls_col = unit_map.get("dls", {}).get("column")
            dls_col = unit_map.get("dls", {}).get("column")
            unit_map = df.attrs.get("unit_map", {})
            df = convert_to_output(df, output_unit, unit_map)
            df = format_coordinates(df)
            df = compute_advanced_metrics(df, analytics_mode)

            # =============================
            # QUALITY CHECK (ENGINEERING)
            # =============================
            # MD monotonic
            if not df["md"].is_monotonic_increasing:
                st.error(f"❌ {name}: MD must be increasing")
            # Dogleg spike
            dls_unit = df.attrs.get("units", {}).get("dls", "deg/30m")
            if "dls" in df:
                max_dls = df["dls"].max()
                if dls_unit == "deg/100ft":
                    threshold = 10.16   # equivalent dari 10 deg/30m
                else:
                    threshold = 10
                if max_dls > threshold:
                    st.warning(f"⚠ {name}: High DLS detected (>{threshold:.2f} {dls_unit})")
            # Trajectory jump
            if {"x","y"} <= set(df.columns):
                dist = np.sqrt(np.diff(df["x"])**2 + np.diff(df["y"])**2)
                if len(dist) > 0 and np.nanmax(dist) > 1000:
                    st.warning(f"⚠ {name}: Large spatial jump detected (>1000 units)")

            df.attrs["is_plan"]=is_plan
            df.attrs["style"]=style
            df.attrs["reference"]=reference
            df.attrs["visible"]=show

            trajectories.append((name,df))

    # =============================
    # 3D plot (V1 STYLE)
    # =============================
    st.subheader("🌐 3D Trajectory")
    view_mode = st.radio(
        "View Mode",
        [
            "Survey Local (NEU)",
            "UTM (Easting/Northing)",
            "Lat / Long (WGS84)"
        ],
        horizontal=True,
        key="view_mode_3d"
    )
    
    # =============================
    # ADVANCED TRAJECTORY CALC
    # =============================
    # cumulative DLS
    if "dls" in df.columns:
        df["cum_dls"] = df["dls"].fillna(0).cumsum()

    units = df.attrs.get("units", {})
    hovertemplate = (
        "<span style='font-family:monospace'>"
        "Well : %{customdata[0]}<br>"
        "MD   : %{customdata[1]:.1f} " + units.get('md','') + "<br>"
        "TVD  : %{customdata[2]:.1f} " + units.get('tvd','') + "<br>"
        "INC  : %{customdata[3]:.2f} deg<br>"
        "AZI  : %{customdata[4]:.2f} deg<br>"
        "DLS  : %{customdata[5]:.2f} " + units.get('dls','') + "<br>"
        "Disp : %{customdata[6]:.1f} " + units.get('x','') + "<br>"
        "VS   : %{customdata[7]:.1f} " + units.get('x','') +
        "</span><extra></extra>"
    )

    fig = go.Figure()
    for name, df in trajectories:
        n = len(df)
        def safe(col):
            if col in df and df[col] is not None:
                return pd.to_numeric(df[col], errors="coerce").to_numpy()
            return np.full(n, np.nan)

        customdata = np.column_stack([
            np.full(n, name),
            safe("md"),
            safe("tvd"),
            safe("inclination"),
            safe("azimuth"),
            safe("dls"),
            safe("displacement"),
            safe("vertical_section")
        ])

        if not df.attrs.get("visible", True):
            continue

        # =========================
        # BASE SURVEY LOCAL
        # =========================
        x, y, z = transform_view(df, view_mode)

        if df.attrs.get("reference") != "True North":
            if df.attrs["reference"] == "Magnetic North":
                angle = np.radians(wellhead.get("declination", -2))
            elif df.attrs["reference"] == "Local Grid":
                angle = np.radians(wellhead.get("grid_rotation", 0))
            else:
                angle = 0

            x_rot = x*np.cos(angle) - y*np.sin(angle)
            y_rot = x*np.sin(angle) + y*np.cos(angle)

            x, y = x_rot, y_rot

        style = df.attrs["style"]
        color_data = style["color"]
        showscale = False

        if style["highlight_dls"] and "dls" in df:
            color_data = df["dls"]
            showscale = True

        dash = "dash" if df.attrs["is_plan"] else None

        # =========================
        # PLOT
        # =========================
        fig.add_trace(
            go.Scatter3d(
                x=x,
                y=y,
                z=z,
                customdata=customdata,
                hovertemplate=hovertemplate,
                mode="lines+markers" if style["markers"] else "lines",
                line=dict(
                    width=style["line_width"],
                    color=color_data,
                    colorscale="Turbo" if showscale else None,
                    dash=dash
                ),
                marker=dict(size=4),
                name=name
            )
        )

        # WELLHEAD
        fig.add_trace(
            go.Scatter3d(
                x=[x[0]],
                y=[y[0]],
                z=[z[0]],
                mode="markers",
                marker=dict(
                    size=6,
                    color=style["wh_color"],
                    symbol=style["marker_symbol"]
                ),
                name=f"{name} WH"
            )
        )

        # TOTAL DEPTH
        fig.add_trace(
            go.Scatter3d(
                x=[x[-1]],
                y=[y[-1]],
                z=[z[-1]],
                mode="markers",
                marker=dict(
                    size=6,
                    color=style["td_color"],
                    symbol=style["marker_symbol"]
                ),
                name=f"{name} TD"
            )
        )

        # KOP (first deviation)
        if "inclination" in df:
            kop_idx = np.argmax(df["inclination"].values > 1)
            if kop_idx > 0:
                fig.add_trace(
                    go.Scatter3d(
                        x=[x[kop_idx]],
                        y=[y[kop_idx]],
                        z=[z[kop_idx]],
                        mode="markers",
                        marker=dict(
                            size=6,
                            color=style["kop_color"],
                            symbol=style["marker_symbol"]
                        ),
                        name=f"{name} KOP"
                    )
                )

        if style["arrows"]:
            if "x_utm" in df and df["x_utm"].notna().any():
                x_base = df["x_utm"].values
                y_base = df["y_utm"].values
            else:
                x_base = df["x_local"].values
                y_base = df["y_local"].values

            z_base = df["tvd"].values
            dx = np.diff(x_base, prepend=x_base[0])
            dy = np.diff(y_base, prepend=y_base[0])
            dz = np.diff(z_base, prepend=z_base[0])

            norm = np.sqrt(dx**2 + dy**2 + dz**2)
            norm[norm == 0] = 1

            u = dx / norm
            v = dy / norm
            w = dz / norm

            x_plot, y_plot, z_plot = x, y, z

            # =========================
            # SAMPLING
            # =========================
            step = max(len(df)//30, 1)
            fig.add_trace(
                go.Cone(
                    x=x_plot[::step],
                    y=y_plot[::step],
                    z=z_plot[::step],
                    u=u[::step],
                    v=v[::step],
                    w=w[::step],
                    sizemode="absolute",
                    sizeref=1,
                    anchor="tail",
                    showscale=False
                )
            )

    unit_map = df.attrs.get("units", {})
    u_x = unit_map.get("x", "")
    u_y = unit_map.get("y", "")
    u_z = unit_map.get("tvd", "")

    axis_titles = {
        "Survey Local (NEU)": {
            "x": f"Local X ({u_x})",
            "y": f"Local Y ({u_y})",
            "z": f"TVD ({u_z})"
        },
        "UTM (Easting/Northing)": {
            "x": f"UTM Easting (m)",   # always meter
            "y": f"UTM Northing (m)",
            "z": f"TVD ({u_z})"
        },
        "Lat / Long (WGS84)": {
            "x": "Longitude (deg)",
            "y": "Latitude (deg)",
            "z": f"TVD ({u_z})"
        }
    }

    titles = axis_titles[view_mode]
    fig.update_layout(
        scene=dict(
            xaxis_title=titles["x"],
            yaxis_title=titles["y"],
            zaxis_title=titles["z"],
            aspectmode="manual",
            aspectratio=dict(
                x=1,
                y=1,
                z=1
            ),
            zaxis=dict(autorange="reversed"),
            camera=dict(eye=dict(x=1.6, y=1.6, z=1.2))
        ),
        margin=dict(l=0, r=0, t=0, b=0),
        height=900
    )

    # =============================
    # GLOBAL AXIS RANGE + PADDING
    # =============================
    all_x = []
    all_y = []

    for _, df_traj in trajectories:

        if not df_traj.attrs.get("visible", True):
            continue

        x_tmp, y_tmp, _ = transform_view(df_traj, view_mode)

        # apply same rotation logic
        if df_traj.attrs.get("reference") != "True North":

            if df_traj.attrs["reference"] == "Magnetic North":
                angle = np.radians(wellhead.get("declination", -2))

            elif df_traj.attrs["reference"] == "Local Grid":
                angle = np.radians(wellhead.get("grid_rotation", 0))

            else:
                angle = 0

            x_rot = x_tmp*np.cos(angle) - y_tmp*np.sin(angle)
            y_rot = x_tmp*np.sin(angle) + y_tmp*np.cos(angle)

            x_tmp, y_tmp = x_rot, y_rot

        all_x.extend(x_tmp)
        all_y.extend(y_tmp)

    # remove nan
    all_x = np.array(all_x, dtype=float)
    all_y = np.array(all_y, dtype=float)

    all_x = all_x[np.isfinite(all_x)]
    all_y = all_y[np.isfinite(all_y)]

    # default fallback
    x_range = None
    y_range = None

    if len(all_x) > 0 and len(all_y) > 0:

        x_min, x_max = all_x.min(), all_x.max()
        y_min, y_max = all_y.min(), all_y.max()

        x_span = max(x_max - x_min, 1)
        y_span = max(y_max - y_min, 1)
        # =============================
        # SMART PADDING
        # =============================
        if view_mode == "UTM (Easting/Northing)":

            # bigger visual padding for UTM
            x_pad = max(x_span * 0.25, 200)
            y_pad = max(y_span * 0.25, 200)

        elif view_mode == "Lat / Long (WGS84)":

            x_pad = x_span * 0.10
            y_pad = y_span * 0.10

        else:

            x_pad = x_span * 0.15
            y_pad = y_span * 0.15

        x_range = [x_min - x_pad, x_max + x_pad]
        y_range = [y_min - y_pad, y_max + y_pad]

    fig.update_layout(
        scene=dict(
            xaxis=dict(
                title=titles["x"],
                tickformat=".3f" if "Longitude" in titles["x"] else ".0f",
                range=x_range
            ),
            yaxis=dict(
                title=titles["y"],
                tickformat=".3f" if "Latitude" in titles["y"] else ".0f",
                range=y_range
            ),
            zaxis=dict(
                title=titles["z"],
                tickformat=".0f",
                autorange="reversed"
            ),
            aspectmode="manual",
            aspectratio=dict(x=1, y=1, z=1),
            camera=dict(eye=dict(x=1.6, y=1.6, z=1.2))
        ),
        margin=dict(l=0, r=0, t=0, b=0),
        height=900
    )

    fig.update_layout(scene=dict(zaxis=dict(autorange="reversed")), height=900)
    st.plotly_chart(fig,use_container_width=True,key="plot3d")

    # =============================
    # 2D viewer
    # =============================
    with st.expander("🗺 2D Viewer", expanded=False):
        for i,(name,df) in enumerate(trajectories):

            if not df.attrs.get("visible",True):
                continue

            numeric_cols=[c for c in df.columns if np.issubdtype(df[c].dtype,np.number)]

            c1,c2=st.columns(2)
            with c1:
                x_col=st.selectbox(
                    f"{name} X",
                    numeric_cols,
                    index=numeric_cols.index("x") if "x" in numeric_cols else 0,
                    key=f"x_{i}"
                )
            with c2:
                y_col=st.selectbox(
                    f"{name} Y",
                    numeric_cols,
                    index=numeric_cols.index("tvd") if "tvd" in numeric_cols else 0,
                    key=f"y_{i}"
                )

            st.plotly_chart(
                plot_2d(df,x_col,y_col),
                use_container_width=True,
                key=f"plot2d_{i}"
            )

    # =============================
    # metrics
    # =============================
    visible_traj = [
        (name,df)
        for name,df in trajectories
        if df.attrs.get("visible",True)
    ]

    st.subheader("📏 Metrics")
    rows=[]
    for name,df in visible_traj:
        m=compute_metrics(df)
        for k,v in m.items():
            unit_map = df.attrs.get("units", {})
            units = df.attrs.get("units", {})

            metric_units = {
                "Total MD": unit_map.get("md"),
                "Final TVD": unit_map.get("tvd"),
                "Max displacement": unit_map.get("x"),
                "Total horizontal displacement": unit_map.get("x"),
                "Vertical section": unit_map.get("tvd"),
                "Max DLS": units.get("dls"),
                "Avg DLS": units.get("dls")
            }

            rows.append({
                "well": name,
                "metric": f"{k} ({metric_units.get(k,'')})",
                "value": round(v,2)
            })

    st.dataframe(pd.DataFrame(rows),use_container_width=True)

    # =============================
    # table
    # =============================
    with st.expander("📋 Table Preview", expanded=False):
        for name,df in trajectories:
            with st.expander(f"{name}"):
                df_clean = df.drop(columns=["x_view", "y_view"], errors="ignore")
                df_clean = df_clean.drop(columns=["x", "y", "x_display", "y_display"], errors="ignore")
                df_clean = add_utm_zone_column(df_clean)
                df_display = add_units_to_header(df_clean)
                st.dataframe(df_display, use_container_width=True)

                desc = df_clean.describe().T.round(3)
                desc.attrs["units"] = df_clean.attrs.get("units", {})
                desc = add_units_to_index(desc)  # ✅ FIX DI SINI
                st.dataframe(desc, use_container_width=True)
        st.session_state["trajectory_report"] = generate_trajectory_report(trajectories) if trajectories else {}

    # =============================
    # download
    # =============================
    st.subheader("💾 Download Trajectory")
    if len(trajectories) == 0:
        st.warning("No trajectory available to download")
    else:
        fmt = st.radio("Format", ["CSV","Excel (.xlsx)"], horizontal=True)

        # gabungkan semua well
        combined_df = pd.concat(
            [
                add_utm_zone_column(
                    df.drop(columns=["x_view", "y_view", "x", "y", "x_display", "y_display", "Easting", "Northing"], errors="ignore")
                ).assign(well_name=name)
                for name,df in visible_traj
            ], ignore_index=True
        )
        cols = ["well_name"] + [c for c in combined_df.columns if c != "well_name"]
        combined_df = combined_df[cols]
        if visible_traj:
            combined_df.attrs["units"] = visible_traj[0][1].attrs.get("units", {})
        if fmt=="CSV":
            df_download = add_units_to_header(combined_df)
            st.download_button(
                "Download combined CSV",
                df_download.to_csv(index=False).encode(),
                "trajectory_all.csv",
                "text/csv"
            )

        else:
            buf = BytesIO()
            with pd.ExcelWriter(buf,engine="xlsxwriter") as w:
                df_download = add_units_to_header(combined_df)
                df_download.to_excel(w, sheet_name="all_wells", index=False)
            st.download_button(
                "Download combined Excel",
                buf.getvalue(),
                "trajectory_all.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        # download per well
        for name,df in trajectories:
            if fmt=="CSV":
                df_download = df.drop(columns=["x_view", "y_view", "x", "y", "x_display", "y_display", "Easting", "Northing"], errors="ignore")
                df_download = add_utm_zone_column(df_download)
                df_download = add_units_to_header(df_download)
                st.download_button(
                    f"{name} CSV",
                    df_download.to_csv(index=False).encode(),
                    f"{name}.csv",
                    "text/csv",
                    key=f"dl_csv_{name}"
                )
            else:
                buf = BytesIO()
                with pd.ExcelWriter(buf,engine="xlsxwriter") as w:
                    df_download = df.drop(columns=["x_view", "y_view", "x", "y", "x_display", "y_display", "Easting", "Northing"], errors="ignore")
                    df_download = add_utm_zone_column(df_download)
                    df_download = add_units_to_header(df_download)
                    df_download.to_excel(w, sheet_name=name[:31], index=False)

                st.download_button(
                    f"{name} Excel",
                    buf.getvalue(),
                    f"{name}.xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"dl_xlsx_{name}"
                )
