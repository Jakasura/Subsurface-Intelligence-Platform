import streamlit as st
import pandas as pd
import numpy as np

from utils.render_cards import render_cards
from .generate_reports import generate_survey_report

# ======================================================
# AUTO DETECT
# ======================================================
DEFAULT_SURVEY_PATTERNS = {
    "md": ["md", "measureddepth"],
    "inclination": ["inc", "inclination"],
    "azimuth": ["azi", "azimuth"]
}

def auto_detect_column(cols, patterns):
    for p in patterns:
        for c in cols:
            if p.lower() in c.lower():
                return c
    return None

def safe_index(cols, value):
    return cols.index(value) if value in cols else 0
# ======================================================
# UNIT SYSTEM
# ======================================================
LENGTH_UNITS = {
    "m": 1.0,
    "ft": 0.3048
}

DLS_UNIT_CONV = {
    "deg/30m": 30,
    "deg/100ft": 100 * 0.3048
}

# ======================================================
# SURVEY COLUMN MAPPER
# ======================================================
def survey_column_mapper(df, key_prefix="survey"):

    cols = df.columns.tolist()

    md_default = auto_detect_column(cols, DEFAULT_SURVEY_PATTERNS["md"])
    inc_default = auto_detect_column(cols, DEFAULT_SURVEY_PATTERNS["inclination"])
    azi_default = auto_detect_column(cols, DEFAULT_SURVEY_PATTERNS["azimuth"])

    c1, c2, c3 = st.columns(3)

    with c1:
        md_col = st.selectbox(
            "Measured Depth (MD)",
            cols,
            index=safe_index(cols, md_default),
            key=f"{key_prefix}_md"
        )

    with c2:
        inc_col = st.selectbox(
            "Inclination",
            cols,
            index=cols.index(inc_default) if inc_default in cols else 0,
            key=f"{key_prefix}_inc"
        )

    with c3:
        azi_col = st.selectbox(
            "Azimuth",
            cols,
            index=cols.index(azi_default) if azi_default in cols else 0,
            key=f"{key_prefix}_azi"
        )

    mapped_df = pd.DataFrame({
        "md": pd.to_numeric(df[md_col], errors="coerce"),
        "inclination": pd.to_numeric(df[inc_col], errors="coerce"),
        "azimuth": pd.to_numeric(df[azi_col], errors="coerce")
    }).dropna()
    mapped_df["azimuth"] = mapped_df["azimuth"] % 360
    return mapped_df


# ======================================================
# MINIMUM CURVATURE
# ======================================================
def minimum_curvature(df):

    required = {"md", "inclination", "azimuth"}

    if not required.issubset(df.columns):
        return None

    df = df.copy()

    df["x"] = 0.0
    df["y"] = 0.0
    df["tvd"] = 0.0

    inc = np.radians(df["inclination"].values)
    azi = np.radians(df["azimuth"].values)

    for i in range(1, len(df)):

        dmd = df["md"].iloc[i] - df["md"].iloc[i - 1]

        if dmd <= 0:
            continue

        cos_dogleg = (
            np.cos(inc[i] - inc[i - 1]) -
            (
                np.sin(inc[i - 1]) *
                np.sin(inc[i]) *
                (1 - np.cos(azi[i] - azi[i - 1]))
            )
        )

        cos_dogleg = np.clip(cos_dogleg, -1, 1)

        dogleg = np.arccos(cos_dogleg)

        rf = 1 if dogleg < 1e-12 else (2 / dogleg) * np.tan(dogleg / 2)

        north = (
            dmd / 2 *
            (
                np.sin(inc[i - 1]) * np.cos(azi[i - 1]) +
                np.sin(inc[i]) * np.cos(azi[i])
            ) * rf
        )

        east = (
            dmd / 2 *
            (
                np.sin(inc[i - 1]) * np.sin(azi[i - 1]) +
                np.sin(inc[i]) * np.sin(azi[i])
            ) * rf
        )

        tvd = (
            dmd / 2 *
            (
                np.cos(inc[i - 1]) +
                np.cos(inc[i])
            ) * rf
        )

        df.loc[df.index[i], "y"] = df.loc[df.index[i - 1], "y"] + north
        df.loc[df.index[i], "x"] = df.loc[df.index[i - 1], "x"] + east
        df.loc[df.index[i], "tvd"] = df.loc[df.index[i - 1], "tvd"] + tvd

    return df

# ======================================================
# TANGENTIAL METHOD
# Uses current station only
# ======================================================
def tangential_method(df):

    required = {"md", "inclination", "azimuth"}

    if not required.issubset(df.columns):
        return None

    df = df.copy()

    df["x"] = 0.0
    df["y"] = 0.0
    df["tvd"] = 0.0

    inc = np.radians(df["inclination"].values)
    azi = np.radians(df["azimuth"].values)

    for i in range(1, len(df)):

        dmd = df["md"].iloc[i] - df["md"].iloc[i - 1]

        if dmd <= 0:
            continue

        north = dmd * np.sin(inc[i]) * np.cos(azi[i])
        east = dmd * np.sin(inc[i]) * np.sin(azi[i])
        tvd = dmd * np.cos(inc[i])

        df.loc[df.index[i], "y"] = df.loc[df.index[i - 1], "y"] + north
        df.loc[df.index[i], "x"] = df.loc[df.index[i - 1], "x"] + east
        df.loc[df.index[i], "tvd"] = df.loc[df.index[i - 1], "tvd"] + tvd

    return df


# ======================================================
# BALANCED TANGENTIAL METHOD
# Uses average of previous + current
# ======================================================
def balanced_tangential_method(df):

    required = {"md", "inclination", "azimuth"}

    if not required.issubset(df.columns):
        return None

    df = df.copy()

    df["x"] = 0.0
    df["y"] = 0.0
    df["tvd"] = 0.0

    inc = np.radians(df["inclination"].values)
    azi = np.radians(df["azimuth"].values)

    for i in range(1, len(df)):

        dmd = df["md"].iloc[i] - df["md"].iloc[i - 1]

        if dmd <= 0:
            continue

        north = (
            dmd / 2 *
            (
                np.sin(inc[i - 1]) * np.cos(azi[i - 1]) +
                np.sin(inc[i]) * np.cos(azi[i])
            )
        )

        east = (
            dmd / 2 *
            (
                np.sin(inc[i - 1]) * np.sin(azi[i - 1]) +
                np.sin(inc[i]) * np.sin(azi[i])
            )
        )

        tvd = (
            dmd / 2 *
            (
                np.cos(inc[i - 1]) +
                np.cos(inc[i])
            )
        )

        df.loc[df.index[i], "y"] = df.loc[df.index[i - 1], "y"] + north
        df.loc[df.index[i], "x"] = df.loc[df.index[i - 1], "x"] + east
        df.loc[df.index[i], "tvd"] = df.loc[df.index[i - 1], "tvd"] + tvd

    return df

def calculate_dls(df, unit="m"):
    inc = np.radians(df["inclination"].values)
    azi = np.radians(df["azimuth"].values)

    dls = np.zeros(len(df))

    for i in range(1, len(df)):

        dmd = df["md"].iloc[i] - df["md"].iloc[i - 1]
        if dmd <= 0:
            continue

        cos_dl = (
            np.cos(inc[i] - inc[i - 1]) -
            np.sin(inc[i - 1]) * np.sin(inc[i]) *
            (1 - np.cos(azi[i] - azi[i - 1]))
        )

        cos_dl = np.clip(cos_dl, -1, 1)
        dogleg = np.arccos(cos_dl)

        if unit == "ft":
            dls[i] = np.degrees(dogleg) * 100 / dmd   # deg/100ft
        else:
            dls[i] = np.degrees(dogleg) * 30 / dmd    # deg/30m

    df["dls"] = dls
    return df

def calculate_bur(df):
    inc = np.radians(df["inclination"])
    md = df["md"]
    bur = np.gradient(inc, md)
    return np.degrees(bur)

def calculate_tvs(df):
    dx = df["x"].iloc[-1]
    dy = df["y"].iloc[-1]
    return np.sqrt(dx**2 + dy**2)

def calculate_closure_azimuth(df):
    return np.degrees(np.arctan2(df["x"].iloc[-1], df["y"].iloc[-1])) % 360

def calculate_tortuosity(df):
    dx = np.diff(df["x"])
    dy = np.diff(df["y"])
    dz = np.diff(df["tvd"])

    segment_length = np.sqrt(dx**2 + dy**2 + dz**2)
    straight_length = np.sum(np.sqrt(dx**2 + dy**2 + dz**2))

    total_md = df["md"].iloc[-1] - df["md"].iloc[0]

    if total_md == 0:
        return 0

    tortuosity = np.sum(segment_length) / total_md
    return tortuosity

def calculate_displacement(df):
    dx = df["x"].iloc[-1]
    dy = df["y"].iloc[-1]
    return np.sqrt(dx**2 + dy**2)

def calculate_vertical_section(df, target_azimuth=None):
    x = df["x"].values
    y = df["y"].values

    if target_azimuth is None:
        return np.sqrt(x**2 + y**2)  # fallback = radial

    az = np.radians(target_azimuth)
    vs = x * np.sin(az) + y * np.cos(az)
    return vs

def survey_qaqc(df):
    issues = []

    if (df["md"].diff().dropna() <= 0).any():
        issues.append("MD not monotonic")

    if df["azimuth"].max() > 360 or df["azimuth"].min() < 0:
        issues.append("Azimuth out of range")

    if df["inclination"].max() > 180:
        issues.append("Inclination > 180°")

    return issues

# ======================================================
# MAIN TAB
# ======================================================
def render_survey_calc_tab(df_trajectory):

    st.header("📐 Survey Calculation")

    if df_trajectory is None:
        st.info("Upload trajectory data first")
        return

    # Normalize input
    if isinstance(df_trajectory, dict):
        well_names = list(df_trajectory.keys())
    else:
        df_trajectory = {"Trajectory": df_trajectory}
        well_names = ["Trajectory"]

    # Well selection
    selected_well = st.selectbox(
        "Select Well",
        well_names,
        key="survey_calc_well"
    )

    raw_df = df_trajectory[selected_well]

    unit_system = st.selectbox(
        "Unit System",
        ["Metric (m)", "Imperial (ft)"],
        key="survey_unit_system"
    )

    if "Metric" in unit_system:
        length_factor = 1.0
        dls_factor = 30
    else:
        length_factor = 0.3048
        dls_factor = 100 * 0.3048

    if "Metric" in unit_system:
        unit_factor = 1.0
        dls_base = "deg/30m"
    else:
        unit_factor = LENGTH_UNITS["ft"]
        dls_base = "deg/100ft"

    # ======================================================
    # COLUMN MAPPING
    # ======================================================
    with st.expander("🧩 Survey Column Mapping", expanded=True):

        mapped_df = survey_column_mapper(
            raw_df,
            key_prefix=f"survey_{selected_well}"
        )

    # ======================================================
    # METHOD
    # ======================================================
    method = st.selectbox(
        "Calculation Method",
        [
            "Minimum Curvature",
            "Tangential",
            "Balanced Tangential"
        ],
        key="survey_calc_method"
    )
    show_advanced = st.checkbox("Show Advanced Metrics (DLS, BUR, TVS, etc.)")
    # ======================================================
    # RUN
    # ======================================================
    calc_df = mapped_df.copy()
    if method == "Minimum Curvature":
        calc_df = minimum_curvature(mapped_df)
    elif method == "Tangential":
        calc_df = tangential_method(mapped_df)
    elif method == "Balanced Tangential":
        calc_df = balanced_tangential_method(mapped_df)
    else:
        calc_df = None

    if calc_df is None:
        st.error("Unable to calculate survey")
        return

    calc_df = calculate_dls(calc_df, unit="ft" if "Imperial" in unit_system else "m")
    calc_df["bur"] = calculate_bur(calc_df)
    calc_df["tvs"] = calculate_tvs(calc_df)
    tortuosity_value = calculate_tortuosity(calc_df)
    displacement = calculate_displacement(calc_df)
    ref_az = calculate_closure_azimuth(calc_df)
    calc_df["vertical_section"] = calculate_vertical_section(calc_df, ref_az)

    def apply_unit_conversion(df, length_factor):
        df = df.copy()
        df["x"] *= length_factor
        df["y"] *= length_factor
        df["tvd"] *= length_factor
        df["md"] *= length_factor
        return df

    # ======================================================
    # UNIT CONVERSION (SAFE PLACE)
    # ======================================================
    calc_df["x"] *= length_factor
    calc_df["y"] *= length_factor
    calc_df["tvd"] *= length_factor
    calc_df["md"] *= length_factor

    # ======================================================
    # VALIDATION
    # ======================================================
    if calc_df is None:
        st.error("Unable to calculate survey")
        return

    st.success(f"{method} calculation complete")

    # =============================
    # REPORT GENERATION
    # =============================
    survey_report = generate_survey_report(
        calc_df,
        method,
        selected_well
    )

    st.session_state["survey_report"] = survey_report

    def trajectory_stats(df):
        return {
            "Total Displacement": np.sqrt(df["x"].iloc[-1]**2 + df["y"].iloc[-1]**2),
            "Max DLS": df["dls"].max() if "dls" in df else 0,
            "TVD Drift": df["tvd"].iloc[-1],
            "Build Severity": np.gradient(df["inclination"]).max()
        }
    calc_df = apply_unit_conversion(calc_df, length_factor)
    # ======================================================
    # METRICS
    # ======================================================
    metrics = {
        "Final Easting (X)": f"{round(calc_df['x'].iloc[-1], 2)}",
        "Final Northing (Y)": f"{round(calc_df['y'].iloc[-1], 2)}",
        "Final TVD": f"{round(calc_df['tvd'].iloc[-1], 2)}",
        "Total MD": f"{round(calc_df['md'].max(), 2)}",
        "Max Inclination": f"{round(calc_df['inclination'].max(), 2)}°",
        "Final Azimuth": f"{round(calc_df['azimuth'].iloc[-1], 2)}°"
    }

    render_cards(metrics, cols_per_row=3)

    if show_advanced:
        adv_metrics = {
            "Max DLS": round(calc_df["dls"].max(), 2),
            "Max BUR": round(calc_df["bur"].max(), 2),
            "Total TVS": round(calc_df["tvs"].iloc[-1], 2),
            "Closure Azimuth": round(ref_az, 2),
            "Tortuosity": round(tortuosity_value, 4),
            "Total Displacement": round(displacement, 2),
            "Vertical Section": round(calc_df["vertical_section"].iloc[-1], 2)
        }

        st.subheader("📊 Advanced Metrics")
        render_cards(adv_metrics, cols_per_row=3)

    issues = survey_qaqc(calc_df)

    if issues:
        st.warning("QAQC Issues:")
        for i in issues:
            st.write(f"- {i}")

    # ======================================================
    # QA HINTS
    # ======================================================
    if (calc_df["md"].diff().dropna() <= 0).any():
        st.warning("Non-monotonic MD detected")

    # ======================================================
    # OUTPUT TABLE
    # ======================================================
    st.subheader("📋 Calculated Survey")
    st.dataframe(calc_df, use_container_width=True)