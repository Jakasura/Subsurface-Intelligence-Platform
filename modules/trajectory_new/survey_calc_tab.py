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
            index=cols.index(md_default) if md_default in cols else 0,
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
        "md": df[md_col],
        "inclination": df[inc_col],
        "azimuth": df[azi_col]
    })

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

        rf = 1 if dogleg == 0 else (2 / dogleg) * np.tan(dogleg / 2)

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

    # ======================================================
    # RUN
    # ======================================================
    if method == "Minimum Curvature":

        calc_df = minimum_curvature(mapped_df)

    elif method == "Tangential":

        calc_df = tangential_method(mapped_df)

    elif method == "Balanced Tangential":

        calc_df = balanced_tangential_method(mapped_df)

    else:
        calc_df = None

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