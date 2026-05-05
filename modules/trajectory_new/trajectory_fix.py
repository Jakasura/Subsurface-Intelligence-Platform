import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from io import BytesIO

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
}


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
    "Auto (Survey Priority)": {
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
    x_default = auto_detect_column(cols, DEFAULT_COLUMN_PATTERNS["x"])
    y_default = auto_detect_column(cols, DEFAULT_COLUMN_PATTERNS["y"])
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

    # =========================
    # ROW 1: MD + TVD (ALWAYS FULL WIDTH CLEAN)
    # =========================
    with st.container():

        cfg = MODE_CONFIG[calc_mode]

        if cfg["show_xy"]:
            col_md, col_tvd = st.columns(2)

        else:
            # survey mode → TVD read-only UX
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
                # 🔥 SURVEY MODE = DISPLAY ONLY (NO INPUT CONFUSION)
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

            # UTM extra inputs (only if needed)
            if coord_type == "UTM (Global)":
                col3, col4 = st.columns(2)

                with col3:
                    utm_zone = st.number_input(
                        "UTM Zone (1-60)",
                        1, 60, 48,
                        key=f"{key_prefix}_utm_zone"
                    )

                with col4:
                    hemisphere = st.selectbox(
                        "Hemisphere",
                        ["North", "South"],
                        key=f"{key_prefix}_utm_hemi"
                    )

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
        if use_survey:
            with st.container():
                st.caption("📌 Survey-based trajectory (MD controls geometry, TVD is computed output)")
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
        inc = None
        azi = None

    # =========================
    # OUTPUT (UNCHANGED)
    # =========================
    mapped = pd.DataFrame({
        "md": df[md],
        "tvd": df[tvd]
    })

    if cfg["show_xy"]:
        mapped["x"] = df[x]
        mapped["y"] = df[y]

    if inc:
        mapped["inclination"] = df[inc]
    if azi:
        mapped["azimuth"] = df[azi]

    mapped.attrs["coord_type"] = coord_type
    mapped.attrs["is_global"] = coord_type in ["UTM (Global)", "Lat/Lon"]
    mapped.attrs["utm_zone"] = utm_zone if utm_zone is not None else 48
    mapped.attrs["hemisphere"] = hemisphere if hemisphere is not None else "North"
    mapped.attrs["survey_method"] = survey_method

    return mapped

def latlon_to_utm(lat, lon, zone, hemisphere):
    epsg = 32600 + zone if hemisphere == "North" else 32700 + zone

    transformer = Transformer.from_crs(
        "EPSG:4326",
        f"EPSG:{epsg}",
        always_xy=True
    )

    lon = np.asarray(lon)
    lat = np.asarray(lat)

    x, y = transformer.transform(lon, lat)
    return x, y

@st.cache_data(show_spinner=False)
def cached_latlon_to_utm(lat, lon, zone, hemisphere):
    return latlon_to_utm(lat, lon, zone, hemisphere)

def utm_to_latlon(x, y, zone, hemisphere="North"):
    epsg = 32600 + zone if hemisphere == "North" else 32700 + zone

    transformer = Transformer.from_crs(
        f"EPSG:{epsg}",
        "EPSG:4326",
        always_xy=True
    )

    lon, lat = transformer.transform(x, y)
    return lat, lon

@st.cache_data(show_spinner=False)
def cached_utm_to_latlon(x, y, zone, hemisphere):
    return utm_to_latlon(x, y, zone, hemisphere)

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
            dx = dmd/2 * (
                np.sin(inc[i-1])*np.sin(azi[i-1]) +
                np.sin(inc[i])*np.sin(azi[i])
            )
            dy = dmd/2 * (
                np.sin(inc[i-1])*np.cos(azi[i-1]) +
                np.sin(inc[i])*np.cos(azi[i])
            )
            dz = dmd/2 * (
                np.cos(inc[i-1]) + np.cos(inc[i])
            )

        elif method == "Radius of Curvature":
            rf = 1
            dx = dmd * rf * np.sin((inc[i-1]+inc[i])/2) * np.sin((azi[i-1]+azi[i])/2)
            dy = dmd * rf * np.sin((inc[i-1]+inc[i])/2) * np.cos((azi[i-1]+azi[i])/2)
            dz = dmd * rf * np.cos((inc[i-1]+inc[i])/2)

        else:
            # ✅ DEFAULT: Minimum Curvature (existing logic)
            dogleg = np.arccos(
                np.sin(inc[i-1]) * np.sin(inc[i]) * np.cos(azi[i] - azi[i-1]) +
                np.cos(inc[i-1]) * np.cos(inc[i])
            )

            rf = 1 if dogleg == 0 else (2/dogleg) * np.tan(dogleg/2)

            dx = dmd * rf * np.sin(inc[i]) * np.sin(azi[i])
            dy = dmd * rf * np.sin(inc[i]) * np.cos(azi[i])
            dz = dmd * rf * np.cos(inc[i])

        x[i] = x[i-1] + dx
        y[i] = y[i-1] + dy
        z[i] = z[i-1] + dz

    df["x"] = x
    df["y"] = y
    df["tvd"] = z

    df["x"] = x.astype(float)
    df["y"] = y.astype(float)
    df["tvd"] = z.astype(float)

    return df

def resolve_coordinates(df, wellhead, calc_mode):

    coord_type = df.attrs.get("coord_type", "Local (NEU)")
    is_global = df.attrs.get("is_global", False)

    df = df.copy()

    # =====================================
    # 1. TRAJECTORY GENERATION
    # =====================================
    if calc_mode == "Use Survey (Recalculate)":
        method = df.attrs.get("survey_method", "Minimum Curvature")
        df = build_xy_from_survey(df, method)

    elif calc_mode == "Auto (Survey Priority)":
        if {"inclination", "azimuth"} <= set(df.columns):
            method = df.attrs.get("survey_method", "Minimum Curvature")
            df = build_xy_from_survey(df, method)

    # =====================================
    # APPLY WELLHEAD ONLY FOR LOCAL DATA
    # =====================================
    if {"x","y"} <= set(df.columns) and coord_type == "Local (NEU)":
        if wellhead.get("lat") is not None and calc_mode != "Use X/Y (Raw Mapping)":

            # 🔥 DIRECT LAT/LON ANCHOR (NO UTM)
            lat0 = wellhead["lat"]
            lon0 = wellhead["lon"]

            # approx conversion meter → degree
            meters_to_deg_lat = 1 / 111320
            meters_to_deg_lon = 1 / (111320 * np.cos(np.radians(lat0)))

            df["lat"] = lat0 + df["y"] * meters_to_deg_lat
            df["lon"] = lon0 + df["x"] * meters_to_deg_lon

            df.attrs["is_global"] = True

        elif wellhead.get("utm_x") is not None:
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

        if wellhead.get("utm_x") is not None:

            df["x_utm"] = df["x_local"] + wellhead["utm_x"]
            df["y_utm"] = df["y_local"] + wellhead["utm_y"]

        elif wellhead.get("lat") is not None:

            wh_x, wh_y = latlon_to_utm(
                wellhead["lat"],
                wellhead["lon"],
                wellhead.get("utm_zone"),
                wellhead.get("hemisphere")
            )

            df["x_utm"] = df["x_local"] + wh_x
            df["y_utm"] = df["y_local"] + wh_y

    else:
        # fallback (VERY IMPORTANT)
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

            if wellhead.get("utm_x") is not None and wellhead.get("utm_y") is not None:

                df["x"] = df["x_local"] + wellhead["utm_x"]
                df["y"] = df["y_local"] + wellhead["utm_y"]

            elif wellhead.get("lat") is not None and wellhead.get("lon") is not None:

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

    if coord_type == "Lat/Lon":
        df["x"] = df["lon"]
        df["y"] = df["lat"]
        df.attrs["is_global"] = True

    elif coord_type == "UTM (Global)":
        df["x"] = df["x_utm"]
        df["y"] = df["y_utm"]
        df.attrs["is_global"] = True

    else:
        df["x"] = df["x_local"]
        df["y"] = df["y_local"]
        df.attrs["is_global"] = False

    # =====================================
    # 5. SAVE METADATA (CRITICAL FOR VIEW)
    # =====================================
    zone = df.attrs.get("utm_zone") or wellhead.get("utm_zone")
    hemi = df.attrs.get("hemisphere") or wellhead.get("hemisphere")

    # AUTO DETECT zone dari lon kalau tidak ada
    if zone is None and wellhead.get("lon") is not None:
        zone = int((wellhead["lon"] + 180) / 6) + 1

    # AUTO DETECT hemisphere dari lat
    if hemi not in ["North", "South"] and wellhead.get("lat") is not None:
        hemi = "North" if wellhead["lat"] >= 0 else "South"

    df.attrs["utm_zone"] = int(zone) if zone is not None else 48
    df.attrs["hemisphere"] = hemi if hemi in ["North", "South"] else "North"

    return df

# ======================================================
# UNIT
# ======================================================
def apply_unit_conversion(df, unit):
    df = df.copy()

    # default unit map
    units = {
        "md": "ft",
        "tvd": "ft",
        "x": "ft",
        "y": "ft",
        "inclination": "deg",
        "azimuth": "deg"
    }

    if unit == "m":
        factor = 0.3048

        for c in ["md", "tvd", "x", "y"]:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce") * factor
                units[c] = "m"

    else:
        # tetap ft
        for c in ["md", "tvd", "x", "y"]:
            if c in df.columns:
                units[c] = "ft"

    # lat/lon always degree
    if "lat" in df.columns:
        units["lat"] = "deg"
    if "lon" in df.columns:
        units["lon"] = "deg"

    df.attrs["units"] = units
    df.attrs["unit_system"] = unit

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
    if not {"md","inclination","azimuth"} <= set(df.columns):
        return None

    inc = np.radians(df.inclination)
    azi = np.radians(df.azimuth)
    dls = np.zeros(len(df))

    for i in range(1,len(df)):
        dmd = df.md.iloc[i] - df.md.iloc[i-1]
        if dmd<=0:
            continue

        dogleg = np.arccos(
            np.cos(inc[i]-inc[i-1])
            - np.sin(inc[i-1])*np.sin(inc[i])
            *(1-np.cos(azi[i]-azi[i-1]))
        )
        if df.attrs.get("unit_system") == "m":
            factor = 30
            label = "deg/30m"
        else:
            factor = 100
            label = "deg/100ft"

        dls[i] = np.degrees(dogleg)/dmd * factor
    return dls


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

    if y_col.lower() == "tvd":
        fig.update_yaxes(autorange="reversed")

    return fig

# ======================================================
# METRICS
# ======================================================
def compute_metrics(df):
    df = df.copy()

    # force numeric (CRITICAL FIX)
    for c in ["x", "y", "md", "tvd", "inclination", "azimuth", "dls"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    m = {}

    m["Total MD"] = df["md"].max()
    m["Final TVD"] = df["tvd"].iloc[-1]

    # displacement SAFE
    disp = np.sqrt(df["x"]**2 + df["y"]**2)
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
            df["x"].iloc[-1]**2 + df["y"].iloc[-1]**2
        )

    # vertical section (simple proxy)
    if "tvd" in df:
        m["Vertical section"] = df["tvd"].iloc[-1]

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
        lw = st.slider(
            "Line thickness",
            1,10,4,
            key=f"{prefix}_lw"
        )

        markers = st.checkbox(
            "Show markers",
            True,
            key=f"{prefix}_markers"
        )

    with c2:
        arrows = st.checkbox(
            "Show direction arrows",
            key=f"{prefix}_arrows"
        )

        highlight_dls = st.checkbox(
            "Highlight dogleg severity",
            key=f"{prefix}_dls"
        )

    with c3:
        color = st.color_picker(
            "Trajectory color",
            "#1f77b4",
            key=f"{prefix}_color"
        )

    with st.expander("🎯 Marker Settings", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            wh_color = st.color_picker("Wellhead color", "#00FF00", key=f"{prefix}_wh_color")
        with col2:
            td_color = st.color_picker("TD color", "#FF0000", key=f"{prefix}_td_color")
        with col3:
            kop_color = st.color_picker("KOP color", "#FFA500", key=f"{prefix}_kop_color")

        marker_symbol = st.selectbox(
            "Marker symbol",
            ["circle","diamond","square","cross","x"],
            key=f"{prefix}_marker_symbol"
        )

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

    # fallback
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

            st.caption("Template columns must match manual input: lat, lon, utm_x, utm_y, utm_zone, hemisphere")

            wh_file = st.file_uploader(
                "Upload Wellhead Excel",
                type=["xlsx"]
            )

            if wh_file:
                wellhead_df = pd.read_excel(wh_file)
                st.subheader("📊 Preview Wellhead Data")
                st.dataframe(wellhead_df, use_container_width=True, height=150)
                wellhead_df = normalize_wellhead_df(wellhead_df)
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
                            "UTM Zone (1-60)",
                            min_value=1,
                            max_value=60,
                            value=48,
                            key=f"utm_zone_{i}"
                        )

                        hemisphere = st.selectbox(
                            "Hemisphere",
                            ["North", "South"],
                            key=f"hemisphere_{i}"
                        )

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
                                "Auto (Survey Priority)",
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

                            if {"inclination","azimuth"} <= set(df.columns):
                                st.success("✔ Survey detected → trajectory rebuilt from INC/AZI")
                            else:
                                st.warning("⚠ Survey not found → fallback to X/Y mapping")

                        if wellhead["hemisphere"] not in ["North", "South"]:
                            st.warning(f"{name}: Invalid hemisphere, fallback to North")
                        # st.write("FINAL WELLHEAD USED:", wellhead)
                        # st.write("FILE WH:", file_wh)
                        # st.write("SESSION:", {
                        #     "hemisphere": st.session_state.get(f"hemisphere_{i}")
                        # })
                        # st.write("FINAL:", wellhead)
                        df = resolve_coordinates(df, wellhead, calc_mode)

                        # ✅ VALIDASI TRAJECTORY (TAMBAHKAN DI SINI)
                        if df["x"].std() == 0 and df["y"].std() == 0:
                            st.warning("⚠️ Trajectory has no spatial variation")
                        if calc_mode != "Use X/Y (Raw Mapping)" and {"inclination","azimuth"} <= set(df.columns):
                            st.info("ℹ️ X/Y mapping is ignored because trajectory is recalculated from survey (INC/AZI).")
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

                        unit = st.radio(
                            "Unit",
                            ["ft","m"],
                            horizontal=True,
                            key=f"unit_{i}"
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

            # =============================
            # PROCESSING
            # =============================
            df = apply_unit_conversion(df, unit)
            if resample_step > 0:
                attrs = df.attrs
                df = resample_trajectory(df, resample_step)
                df.attrs = attrs
            df = apply_reference(df, reference, wellhead)
            dls = compute_dls(df)

            if dls is not None:
                df["dls"]=dls

            # =============================
            # QUALITY CHECK (ENGINEERING)
            # =============================
            # MD monotonic
            if not df["md"].is_monotonic_increasing:
                st.error(f"❌ {name}: MD must be increasing")
            # Dogleg spike
            if "dls" in df and df["dls"].max() > 10:
                st.warning(f"⚠ {name}: High DLS detected (>10 deg/30m)")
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

    fig = go.Figure()
    for name, df in trajectories:

        if not df.attrs.get("visible", True):
            continue

        # =========================
        # BASE SURVEY LOCAL
        # =========================
        base_df = df.copy()

        # =========================
        # TRANSFORM VIEW MODE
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

            # =========================
            # VECTOR HARUS IKUT VIEW SPACE (CRITICAL FIX)
            # =========================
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

            # =========================
            # TRANSFORM POSITION
            # =========================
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
                z=1   # 🔥 ini yang bikin TVD tidak terlalu “tinggi”
            ),
            zaxis=dict(autorange="reversed"),
            camera=dict(eye=dict(x=1.6, y=1.6, z=1.2))
        ),
        margin=dict(l=0, r=0, t=0, b=0),
        height=900
    )

    fig.update_layout(
        scene=dict(zaxis=dict(autorange="reversed")),
        height=900
    )

    st.plotly_chart(fig,use_container_width=True,key="plot3d")


    # =============================
    # 2D viewer
    # =============================
    st.subheader("🗺 2D Viewer")

    for i,(name,df) in enumerate(trajectories):

        if not df.attrs.get("visible",True):
            continue

        numeric_cols=[
            c for c in df.columns
            if np.issubdtype(df[c].dtype,np.number)
        ]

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

            metric_units = {
                "Total MD": unit_map.get("md"),
                "Final TVD": unit_map.get("tvd"),
                "Max displacement": unit_map.get("x"),
                "Total horizontal displacement": unit_map.get("x"),
                "Vertical section": unit_map.get("tvd"),
                "Max DLS": "deg/30m" if df.attrs.get("unit_system") == "m" else "deg/100ft",
                "Avg DLS": "deg/30m" if df.attrs.get("unit_system") == "m" else "deg/100ft"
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
    for name,df in trajectories:
        with st.expander(f"📋 Data — {name}"):
            st.dataframe(df,use_container_width=True)
            st.dataframe(df.describe().T.round(3),use_container_width=True)
    st.session_state["trajectory_report"] = generate_trajectory_report(trajectories) if trajectories else {}

    # =============================
    # download
    # =============================
    st.subheader("💾 Download Trajectory")
    if len(trajectories) == 0:
        st.warning("No trajectory available to download")
    else:
        fmt = st.radio(
            "Format",
            ["CSV","Excel (.xlsx)"],
            horizontal=True
        )

        # gabungkan semua well
        combined_df = pd.concat(
            [
                df.assign(well_name=name)
                for name,df in visible_traj
            ],
            ignore_index=True
        )

        # download gabungan
        if fmt=="CSV":

            st.download_button(
                "Download combined CSV",
                combined_df.to_csv(index=False).encode(),
                "trajectory_all.csv",
                "text/csv"
            )

        else:

            buf = BytesIO()

            with pd.ExcelWriter(buf,engine="xlsxwriter") as w:
                combined_df.to_excel(
                    w,
                    sheet_name="all_wells",
                    index=False
                )

            st.download_button(
                "Download combined Excel",
                buf.getvalue(),
                "trajectory_all.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        # download per well
        for name,df in trajectories:

            if fmt=="CSV":

                st.download_button(
                    f"{name} CSV",
                    df.to_csv(index=False).encode(),
                    f"{name}.csv",
                    "text/csv",
                    key=f"dl_csv_{name}"
                )

            else:

                buf = BytesIO()

                with pd.ExcelWriter(buf,engine="xlsxwriter") as w:
                    df.to_excel(
                        w,
                        sheet_name=name[:31],
                        index=False
                    )

                st.download_button(
                    f"{name} Excel",
                    buf.getvalue(),
                    f"{name}.xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"dl_xlsx_{name}"
                )
