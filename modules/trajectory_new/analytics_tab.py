import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from utils.render_cards import render_cards
from .generate_reports import build_analytics_report

# ======================================================
# COLUMN DETECTION
# ======================================================
COLUMN_PATTERNS = {
    "md": ["md", "measureddepth"],
    "inclination": ["inc", "inclination"],
    "azimuth": ["azi", "azimuth"],
    "x": ["x", "easting", "east"],
    "y": ["y", "northing", "north"],
    "tvd": ["tvd", "trueverticaldepth"],
    "dls": [
        "dls",
        "dogleg",
        "doglegseverity",
        "dls(deg/100ft)",
        "dlsdeg/100ft",
        "dls(dega/100ft)"
    ]
}


def auto_detect_column(df, target):
    cols = [c.lower().replace(" ", "") for c in df.columns]

    for pattern in COLUMN_PATTERNS[target]:
        for original, cleaned in zip(df.columns, cols):
            if pattern in cleaned:
                return original

    return None


def normalize_columns(df):
    """
    Standardize uploaded trajectory columns
    """
    df = df.copy()

    for std_col in COLUMN_PATTERNS.keys():

        detected = auto_detect_column(df, std_col)

        if detected and std_col not in df.columns:
            df[std_col] = df[detected]

    return df


# ======================================================
# VALIDATION
# ======================================================
def ensure_required_columns(df, required):
    return all(col in df.columns for col in required)


# ======================================================
# ENGINEERING CALCULATIONS
# ======================================================
def compute_build_rate(df):
    if not ensure_required_columns(df, ["md", "inclination"]):
        return None

    dmd = df["md"].diff().replace(0, np.nan)
    dinc = df["inclination"].diff()

    return ((dinc / dmd) * 100).fillna(0)


def compute_turn_rate(df):
    if not ensure_required_columns(df, ["md", "azimuth"]):
        return None

    dmd = df["md"].diff().replace(0, np.nan)

    dazi = df["azimuth"].diff().abs()

    # Wraparound correction (359 -> 1 = 2° not 358°)
    dazi = dazi.apply(lambda x: 360 - x if x > 180 else x)

    return ((dazi / dmd) * 100).fillna(0)


def compute_tortuosity(df):
    if not ensure_required_columns(df, ["md", "x", "y", "tvd"]):
        return None

    total_md = df["md"].iloc[-1] - df["md"].iloc[0]

    dx = df["x"].iloc[-1] - df["x"].iloc[0]
    dy = df["y"].iloc[-1] - df["y"].iloc[0]
    dz = df["tvd"].iloc[-1] - df["tvd"].iloc[0]

    straight_line = np.sqrt(dx**2 + dy**2 + dz**2)

    if straight_line <= 0:
        return None

    return total_md / straight_line


def compute_displacement_efficiency(df):
    if not ensure_required_columns(df, ["x", "y", "md"]):
        return None

    horizontal = np.sqrt(
        (df["x"].iloc[-1] - df["x"].iloc[0])**2 +
        (df["y"].iloc[-1] - df["y"].iloc[0])**2
    )

    total_md = df["md"].iloc[-1] - df["md"].iloc[0]

    if total_md <= 0:
        return None

    return (horizontal / total_md) * 100


def compute_survey_smoothness(df):
    """
    Lower std = smoother well
    """
    if "dls" not in df.columns:
        return None

    return df["dls"].std()


# ======================================================
# VISUALIZATION
# ======================================================
def generate_series_plot(x, y, title, x_title, y_title):

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            name=title
        )
    )

    fig.update_layout(
        title=title,
        xaxis_title=x_title,
        yaxis_title=y_title,
        height=550
    )

    return fig


# ======================================================
# MAIN TAB
# ======================================================
def render_analytics_tab(df_trajectory):

    st.header("📊 Advanced Trajectory Analytics")

    st.caption("""
    Production-grade directional drilling intelligence:
    • Smart DLS Detection
    • Build / Turn Rate
    • Tortuosity
    • Horizontal Efficiency
    • Survey Smoothness
    • Drilling Quality
    """)

    if df_trajectory is None:
        st.info("Upload trajectory first")
        return

    # ==================================================
    # WELL HANDLING
    # ==================================================
    if isinstance(df_trajectory, dict):
        well_names = list(df_trajectory.keys())
    else:
        df_trajectory = {"Trajectory": df_trajectory}
        well_names = ["Trajectory"]

    # ==================================================
    # HELP
    # ==================================================
    with st.expander("❓ Parameter Help", expanded=False):
        st.markdown("""
        ### Key Metrics
        
        **DLS Distribution**
        - Dogleg severity frequency
        - Detects directional aggressiveness
        
        **Build Rate**
        - Inclination change intensity
        - Useful for curve design validation
        
        **Turn Rate**
        - Azimuth steering intensity
        - Useful for lateral steering quality
        
        **Tortuosity**
        - Measures wellbore complexity
        - Higher = more tortuous
        
        **Displacement Efficiency**
        - Horizontal reach efficiency
        - Useful for extended reach wells
        
        **Survey Smoothness**
        - DLS variability consistency
        """)

    # ==================================================
    # CONTROLS
    # ==================================================
    c1, c2 = st.columns(2)

    with c1:
        selected_well = st.selectbox(
            "Select Well",
            well_names,
            key="analytics_well"
        )

    with c2:
        analytics_type = st.selectbox(
            "Analytics Type",
            [
                "DLS Distribution",
                "Build Rate",
                "Turn Rate",
                "Tortuosity",
                "Displacement Efficiency",
                "Survey Smoothness"
            ],
            key="analytics_type"
        )

    # ==================================================
    # NORMALIZE
    # ==================================================
    df = normalize_columns(
        df_trajectory[selected_well]
    )

    # ==================================================
    # DLS DISTRIBUTION
    # ==================================================
    if analytics_type == "DLS Distribution":

        if "dls" not in df.columns:
            st.error("DLS column not detected automatically.")
            return

        fig = go.Figure()

        fig.add_trace(
            go.Histogram(
                x=df["dls"],
                nbinsx=30
            )
        )

        fig.update_layout(
            title="Dogleg Severity Distribution",
            xaxis_title="DLS",
            yaxis_title="Frequency",
            height=550
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            key="analytics_dls_plot"
        )

        metrics = {
            "Max DLS": round(df["dls"].max(), 2),
            "Avg DLS": round(df["dls"].mean(), 2),
            "P90 DLS": round(df["dls"].quantile(0.9), 2),
            "Smoothness Std": round(df["dls"].std(), 2),
        }

        render_cards(metrics, cols_per_row=4)

        st.session_state["analytics_report"] = build_analytics_report(
            selected_well,
            analytics_type,
            df
        )

    # ==================================================
    # BUILD RATE
    # ==================================================
    elif analytics_type == "Build Rate":

        build = compute_build_rate(df)

        if build is None:
            st.error("Required columns: md, inclination")
            return

        df["build_rate"] = build

        st.plotly_chart(
            generate_series_plot(
                df["md"],
                build,
                "Build Rate",
                "MD",
                "deg/100ft"
            ),
            use_container_width=True
        )

        render_cards({
            "Max Build": round(build.max(), 2),
            "Avg Build": round(build.mean(), 2),
            "Median Build": round(build.median(), 2),
        })

        st.session_state["analytics_report"] = build_analytics_report(
            selected_well,
            analytics_type,
            df,
            build
        )

    # ==================================================
    # TURN RATE
    # ==================================================
    elif analytics_type == "Turn Rate":

        turn = compute_turn_rate(df)

        if turn is None:
            st.error("Required columns: md, azimuth")
            return

        df["turn_rate"] = turn

        st.plotly_chart(
            generate_series_plot(
                df["md"],
                turn,
                "Turn Rate",
                "MD",
                "deg/100ft"
            ),
            use_container_width=True
        )

        render_cards({
            "Max Turn": round(turn.max(), 2),
            "Avg Turn": round(turn.mean(), 2),
            "Median Turn": round(turn.median(), 2),
        })

        st.session_state["analytics_report"] = build_analytics_report(
            selected_well,
            analytics_type,
            df,
            turn
        )

    # ==================================================
    # TORTUOSITY
    # ==================================================
    elif analytics_type == "Tortuosity":

        tort = compute_tortuosity(df)

        if tort is None:
            st.error("Required columns: md, x, y, tvd")
            return

        render_cards({
            "Tortuosity Index": round(tort, 4),
            "Classification": (
                "Excellent" if tort < 1.05
                else "Moderate" if tort < 1.15
                else "High"
            )
        }, cols_per_row=2)
	
        st.info("""
        Tortuosity compares actual drilled path vs straight-line path.
        
        Lower values:
        • Smoother well
        • Lower torque/drag
        • Better completion
        
        Higher values:
        • Increased drilling complexity
        • Potential completion challenges
        """)

        st.session_state["analytics_report"] = build_analytics_report(
            selected_well,
            analytics_type,
            df,
            tort
        )

    # ==================================================
    # DISPLACEMENT EFFICIENCY
    # ==================================================
    elif analytics_type == "Displacement Efficiency":

        eff = compute_displacement_efficiency(df)

        if eff is None:
            st.error("Required columns: md, x, y")
            return

        render_cards({
            "Horizontal Efficiency %": round(eff, 2),
            "Classification": (
                "Excellent" if eff > 70
                else "Moderate" if eff > 40
                else "Low"
            )
        }, cols_per_row=2)

        st.info("""
        Displacement Efficiency evaluates horizontal reach relative to MD.
        
        Higher:
        • Better ERD
        • More lateral efficiency
        
        Lower:
        • More vertical / tortuous path
        """)

        st.session_state["analytics_report"] = build_analytics_report(
            selected_well,
            analytics_type,
            df,
            eff
        )

    # ==================================================
    # SURVEY SMOOTHNESS
    # ==================================================
    elif analytics_type == "Survey Smoothness":

        smooth = compute_survey_smoothness(df)

        if smooth is None:
            st.error("DLS required for smoothness")
            return

        render_cards({
            "DLS Std Dev": round(smooth, 3),
            "Smoothness Quality": (
                "Excellent" if smooth < 1
                else "Moderate" if smooth < 3
                else "Poor"
            )
        }, cols_per_row=2)

        st.session_state["analytics_report"] = build_analytics_report(
            selected_well,
            analytics_type,
            df,
            smooth
        )
    # ==================================================
    # RAW DATA
    # ==================================================
    with st.expander("📋 Analytics Dataset"):
        st.dataframe(
            df,
            use_container_width=True
        )