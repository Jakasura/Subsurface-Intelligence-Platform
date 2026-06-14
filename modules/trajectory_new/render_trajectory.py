import streamlit as st
import pandas as pd

from .trajectory_path_designer import render_trajectory_path_designer
from .trajectory_v2 import render_trajectory_tab
from .survey_calc_tab import render_survey_calc_tab
from .qaqc_tab import render_qaqc_tab
from .anti_collision_tab import render_anti_collision_tab
from .target_window_tab import render_target_window_tab
from .completion_tab import render_completion_tab
from .pad_map_tab import render_pad_map_tab
from .analytics_tab import render_analytics_tab
from .reports_tab import render_reports_tab

# ======================================================
# HELPERS — STATE VALIDATOR ONLY (NO MERGE / NO FEATURE CHANGE)
# ======================================================
def _trajectory_has_data(df_trajectory):
    """
    Validate trajectory session state without changing structure.

    Supports:
    - None
    - Single DataFrame
    - Dict of multiple uploaded trajectory DataFrames

    IMPORTANT:
    Does NOT merge multi-file trajectory uploads.
    Preserves original state exactly as uploaded.
    """

    # No upload
    if df_trajectory is None:
        return False

    # Single trajectory file
    if isinstance(df_trajectory, pd.DataFrame):
        return not df_trajectory.empty

    # Multi trajectory upload (dict)
    if isinstance(df_trajectory, dict):
        if len(df_trajectory) == 0:
            return False

        for value in df_trajectory.values():
            if isinstance(value, pd.DataFrame) and not value.empty:
                return True

        return False

    return False


# ======================================================
# TRAJECTORY INTELLIGENCE V2 MAIN NAVIGATION
# ======================================================
def render_trajectory_intelligence(df_trajectory):
    """
    Main Trajectory Intelligence Suite
    """

    # st.title("🛰 Trajectory Intelligence Suite")

    # ======================================================
    # MAIN TAB LAYOUT (ALWAYS SHOW)
    # ======================================================
    tabs = st.tabs([
        "Trajectory",
        "Trajectory Designer",
        "Survey Calc",
        "QAQC",
        "Anti-Collision",
        "Target Window",
        "Completion",
        "Pad Map",
        "Analytics",
        "Reports"
    ])

    # ======================================================
    # TAB 1 — TRAJECTORY
    # ======================================================
    with tabs[0]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access Trajectory")
            st.markdown("""
            ### Available after uploading trajectory data:

            • Interactive well path visualization (Plan / Section / 3D)  
            • MD, TVD, Inclination, and Azimuth analysis  
            • Well trajectory geometry review  
            • Multi-well trajectory comparison  
            • Directional drilling visualization  

            ---
            """)
        else:
            render_trajectory_tab(df_trajectory)

    # ======================================================
    # TAB 2 — TRAJECTORY DESIGNER
    # ======================================================
    with tabs[1]:

        if not _trajectory_has_data(df_trajectory):
            st.info(
                "📂 Please upload trajectory data first to access Trajectory Designer"
            )

            st.markdown("""
            ### Available after uploading trajectory data:

            • Interactive well path design workflow  
            • Vertical / Build / Hold / Drop section creation  
            • Real-time trajectory path generation  
            • Custom KOP, DLS, Inclination and Azimuth setup  
            • Live survey table generation  
            • Interactive well planning support  
            • Future anti-collision design integration  
            • Export designed survey to trajectory workflow  

            ---
            """)

        else:
            render_trajectory_path_designer(
                df_trajectory
            )

    # ======================================================
    # TAB 3 — SURVEY CALC
    # ======================================================
    with tabs[2]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access Survey Calc")
            st.markdown("""
            ### Available after uploading trajectory data:

            • Minimum Curvature calculations  
            • Dogleg Severity (DLS)  
            • Vertical Section calculations  
            • Closure Distance / Closure Azimuth  
            • Northing / Easting calculations  
            • MTF / GTF analysis  
            • Advanced directional survey engineering  

            ---
            """)
        else:
            render_survey_calc_tab(df_trajectory)

    # ======================================================
    # TAB 4 — QAQC
    # ======================================================
    with tabs[4]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access QAQC")
            st.markdown("""
            ### Available after uploading trajectory data:

            • Missing survey detection  
            • Invalid inclination / azimuth checks  
            • DLS anomaly detection  
            • Survey consistency validation  
            • Engineering QAQC flags  
            • Data quality scorecards  

            ---
            """)
        else:
            render_qaqc_tab(df_trajectory)

    # ======================================================
    # TAB 5 — ANTI COLLISION
    # ======================================================
    with tabs[4]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access Anti-Collision")
            st.markdown("""
            ### Available after uploading trajectory data:

            • Offset well comparison  
            • Separation factor analysis  
            • Collision risk detection  
            • Closest approach calculations  
            • Well spacing review  
            • Multi-well hazard identification  

            ---
            """)
        else:
            render_anti_collision_tab(df_trajectory)

    # ======================================================
    # TAB 6 — TARGET WINDOW
    # ======================================================
    with tabs[5]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access Target Window")
            st.markdown("""
            ### Available after uploading trajectory data:

            • Landing point analysis  
            • Reservoir entry verification  
            • Lateral placement review  
            • Zone compliance checks  
            • TVD target monitoring  
            • Sweet spot alignment  

            ---
            """)
        else:
            render_target_window_tab(df_trajectory)

    # ======================================================
    # TAB 7 — COMPLETION
    # ======================================================
    with tabs[6]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access Completion")
            st.markdown("""
            ### Available after uploading trajectory data:

            • Stage spacing analysis  
            • Cluster spacing design  
            • Plug & Perf review  
            • Lateral completion optimization  
            • Completion interval calculations  
            • Stimulation planning support  

            ---
            """)
        else:
            render_completion_tab(df_trajectory)

    # ======================================================
    # TAB 8 — PAD MAP
    # ======================================================
    with tabs[7]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access Pad Map")
            st.markdown("""
            ### Available after uploading trajectory data:

            • Surface location visualization  
            • Multi-well pad layout  
            • Slot spacing analysis  
            • Pad development planning  
            • Spatial well distribution  
            • Field layout optimization  

            ---
            """)
        else:
            render_pad_map_tab(df_trajectory)

    # ======================================================
    # TAB 9 — ANALYTICS
    # ======================================================
    with tabs[8]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access Analytics")
            st.markdown("""
            ### Available after uploading trajectory data:

            • KPI dashboards  
            • Drilling efficiency metrics  
            • DLS trend analysis  
            • Comparative well benchmarking  
            • Performance optimization insights  
            • Engineering intelligence dashboards  

            ---
            """)
        else:
            render_analytics_tab(df_trajectory)

    # ======================================================
    # TAB 10 — REPORTS
    # ======================================================
    with tabs[9]:
        if not _trajectory_has_data(df_trajectory):
            st.info("📂 Please upload trajectory data first to access Reports")
            st.markdown("""
            ### Available after uploading trajectory data:

            • Trajectory summary reports  
            • Survey calculation reports  
            • QAQC reports  
            • Anti-collision reports  
            • Completion engineering reports  
            • Executive-ready summaries  

            ---
            """)
        else:
            render_reports_tab(df_trajectory)