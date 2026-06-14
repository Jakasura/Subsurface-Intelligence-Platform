# ==============================
# Standard Library
# ==============================
import os
import time
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

# ==============================
# Third-party Libraries
# ==============================
import streamlit as st
import pandas as pd

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_masked_df,
    init_state,
    get_df,
    get_raw_df,
    get_log_df,
    get_meta,
    has_las_data,
)

# ==============================
# Modules
# ==============================
from modules.home import render_home
from modules.overview import render_overview
from modules.data_table_v2 import render_data_table
from modules.help.help_formula import render_help_formula
from modules.well_info import render_well_info_tab
from modules.data_tab.data_upload_tab import render_data_tab
from modules.petrophysics_new.render_petrophysics import render_petrophysics
from modules.geomechanics_new.geomechanics_up import render_geomechanics_up
from modules.crossplot.render_crossplot import render_crossplot_tab
from modules.trajectory_new.render_trajectory import render_trajectory_intelligence
from modules.log_display.main import render_log_display
from modules.frm.render_frm import render_frm_tab
from modules.export_v2 import export_data
from modules.reservoir.main import render_reservoir
from modules.data_conditioning.render_data_conditioning_tab import render_data_conditioning_tab


# ======================================================
# INIT STATE
# ======================================================
init_state()

import os, sys

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ======================================================
# JOURNEY STATE
# ======================================================
if "journey_started" not in st.session_state:
    st.session_state.journey_started = False

# default tab untuk landing cards
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "🏠 HOME"

# ======================================================
# HELPERS
# ======================================================
def render_section_title(title, subtitle=None):

    st.markdown(f"""
    <div style="
        padding:10px 14px;
        border-radius:18px;
        background: linear-gradient(135deg,#0b1220,#030617);
        border:1px solid rgba(34,211,238,0.15);
        margin-bottom:12px;
        text-align:center;
    ">
        <h2 style="
            margin:0;
            color:#f97316;
            letter-spacing:0.5px;
        ">
            {title}
        </h2>

        {"<p style='margin:4px 0 0 0;color:#9ca3af;font-size:14px;'>"+subtitle+"</p>" if subtitle else ""}
    </div>
    """, unsafe_allow_html=True)

def render_las_empty_message(title: str, description_md: str):
    render_section_title(title)
    st.markdown(description_md)
    st.info("⬅️ Please upload a LAS file to activate this feature.")

# ======================================================
# PAGE CONFIG
# ======================================================
st.set_page_config(
    page_title="Subsurface Intelligence Platform",
    page_icon="assets/petrophysics_logo.png",
    layout="wide"
)

LOGO_PATH = "assets/petrophysics_logo.png"
DASHBOARD_VERSION = "5.0.0"

# ======================================================
# GLOBAL CSS (SPLASH + THEME + COMPONENT)
# ======================================================
st.markdown("""
<style>

/* ================================
GLOBAL BACKGROUND
================================ */
.stApp {
    background: radial-gradient(circle at top, #0b1220 0%, #050814 70%);
    color: #e5e7eb;
}

/* ================================
SIDEBAR
================================ */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #060a18, #050814);
    border-right: 1px solid #1f2937;
}

/* ================================
HEADERS
================================ */
h1, h2, h3 {
    color: #f97316;
}

/* ================================
METRICS CARD
================================ */
[data-testid="stMetric"] {
    background: linear-gradient(180deg, #0b1220, #060a18);
    border-radius: 16px;
    border: 1px solid rgba(249,115,22,0.35);
}

/* ================================
TABS
================================ */
button[data-baseweb="tab"] {
    background: #060a18;
    color: #9ca3af;
    border-radius: 12px 12px 0 0;
}

button[data-baseweb="tab"][aria-selected="true"] {
    background: #0b1220;
    color: #f97316;
    border-bottom: 3px solid #f97316;
}

/* ================================
SPLASH SCREEN
================================ */
.splash {
    height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
    background: radial-gradient(circle, #0b1220 0%, #050814 70%);
    flex-direction: column;
}

.splash img {
    animation: float 4s ease-in-out infinite;
}

@keyframes float {
    0% {transform: translateY(0px);}
    50% {transform: translateY(-4px);}
    100% {transform: translateY(0px);}
}

/* ================================
LANDING BIG BUTTON STYLE
================================ */
.big-card {
    padding:30px 1px;
    border-radius:16px;
    background:linear-gradient(145deg,#0b1220,#030617);
    border:1px solid rgba(249,115,22,0.25);
    text-align:center;
    transition:0.25s;
    height:230px;
    display:flex;
    flex-direction:column;
    justify-content:center;
    gap:8px;
}

.big-card:hover {
    transform:translateY(-6px);
    border:1px solid #f97316;
    box-shadow:0 12px 35px rgba(249,115,22,0.15);
}

.big-title {
    font-size:26px;
    color:#f97316;
    font-weight:600;
    letter-spacing:0.5px;
}

.big-desc {
    font-size:14px;
    color:#9ca3af;
    max-width:240px;
    margin:auto;
}

/* HILANGKAN GAP BUTTON */
div[data-testid="stButton"] {
    margin-bottom: 0px;
}

/* OPTIONAL: lebih rapat lagi */
div[data-testid="stButton"] button {
    margin-bottom: 0px;
    padding-bottom: 6px;
}
            
</style>
""", unsafe_allow_html=True)

# ======================================================
# SPLASH SCREEN
# ======================================================
if "splash_done" not in st.session_state:
    placeholder = st.empty()
    with placeholder.container():
        if os.path.exists(LOGO_PATH):
            st.markdown('<div class="splash">', unsafe_allow_html=True)
            st.image(LOGO_PATH, width=400)
            st.markdown(
                "<p style='color:#22d3ee;letter-spacing:4px;'>Subsurface Intelligence Platform</p>",
                unsafe_allow_html=True
            )
            st.markdown('</div>', unsafe_allow_html=True)
        time.sleep(1.2)
    placeholder.empty()
    st.session_state.splash_done = True

# ======================================================
# SIDEBAR
# ======================================================
# with st.sidebar:
    # if os.path.exists(LOGO_PATH):
        # st.image(LOGO_PATH, use_container_width=True)
            
    # st.markdown("---")
    # st.subheader("ℹ️ About")
    # st.info(
        # """
        # Subsurface Intelligence Platform is an integrated dashboard for subsurface data analysis and visualization.

        # Includes:

        # • Petrophysics
        # • Rock Physics & Fluid Replacement Modeling (FRM)
        # • Seismic & AVO
        # • Well Trajectory
        # • Geomechanics

        # Designed to support fast and reliable interpretation in one unified platform.

        # Coded by Jakasura Leandro Tarigan
        # """
    # )

    # st.divider()
    # st.markdown("💡 **Suggestions / Feedback:** [Click here](https://forms.gle/1RJnrpLVMPbjPPkX8)")
    # st.markdown(f"<p style='color:#888;font-size:18px;'>Version: {DASHBOARD_VERSION}</p>", unsafe_allow_html=True)

# ======================================================
# GLOBAL DATA FROM STATE MANAGER
# ======================================================
las_ready = has_las_data()
df_master = get_df() if las_ready else pd.DataFrame()
df_log = get_log_df() if las_ready else pd.DataFrame()
df_raw = get_raw_df() if las_ready else pd.DataFrame()
las_obj = get_meta("las_obj")
well_info_data = get_meta("well_info", {})
curves_df = get_meta("curves_df", pd.DataFrame())
uploaded_file_name = get_meta("file_name", None)

import base64

def get_base64_image(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

# ======================================================
# HEADER CENTERED (STYLE ORIGINAL)
# ======================================================
if not st.session_state.journey_started:

    st.markdown('<div class="header">', unsafe_allow_html=True)

    if os.path.exists(LOGO_PATH):
        logo_base64 = get_base64_image(LOGO_PATH)

        st.markdown(f"""
        <div style="text-align:center;">
            <img src="data:image/png;base64,{logo_base64}" 
                 style="width:180px; margin-bottom:10px;">
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div style="text-align:center;">
        <h1 style="margin-bottom:0; font-size:50px;">
            Subsurface Intelligence Platform
        </h1>
        <p style="
            color:#22d3ee;
            letter-spacing:4px;
            margin-top:-8px;
            font-size:25px;
        ">
            CALCULATIONS, VISUALIZATION & INTERPRETATION
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

# Use this if you want to use side bar
# if not st.session_state.journey_started:

    # st.markdown(
        # '<div style="text-align:center;">'
        # '<h1 style="margin-bottom:0; font-size:50px;">'
        # 'Subsurface Intelligence Platform'
        # '</h1>'
        # '<p style="color:#22d3ee;letter-spacing:4px;margin-top:-8px;font-size:25px;">'
        # 'CALCULATIONS, VISUALIZATION & INTERPRETATION'
        # '</p>'
        # '</div>',
        # unsafe_allow_html=True
    # )
    # st.markdown("<hr>", unsafe_allow_html=True)

# ======================================================
# DYNAMIC TABS (tanpa menghilangkan fitur)
# ======================================================
BASE_TABS = [
    "🏠 HOME",
    "📊 OVERVIEW",
    "📖 HELP & FORMULA",
]

WORKFLOW_TABS = [
    "📂 DATA INPUT",
    "ℹ️ WELL INFO",
    "🧼 DATA CONDITIONING",
    "🧪 PETROPHYSICS",
    "🔬 ROCK PHYSICS",
    "🪨 GEOMECHANICS",
    "📈 LOG DISPLAY",
    "📉 CROSSPLOT",
    "📋 DATA TABLE",
    "💾 EXPORT",
    "📡 TRAJECTORY",
    "🌊 SEISMIC",
    "🛢️ RESERVOIR",
]

if st.session_state.journey_started:
    tab_labels = WORKFLOW_TABS
else:
    tab_labels = BASE_TABS


def nav_button(label):
    is_active = st.session_state.active_tab == label

    container = st.container()

    with container:
        if st.button(label, use_container_width=True):
            st.session_state.active_tab = label
            st.rerun()  # 🔥 INI KUNCINYA

        st.markdown(f"""
        <div style="
            height:2px;
            width:100%;
            margin-top:-20px;
            border-radius:2px;
            background:{"#22d3ee" if is_active else 'transparent'};
            transition:0.3s;
        "></div>
        """, unsafe_allow_html=True)

# ======================================================
# HOME / BASE TABS
# ======================================================
if not st.session_state.journey_started:
    c1, c2, c3 = st.columns(3, gap="large")

    with c1:
        nav_button("🏠 HOME")

    with c2:
        nav_button("📊 OVERVIEW")

    with c3:
        nav_button("📖 HELP & FORMULA")

# ======================================================
# HOME & OVERVIEW (ALWAYS VISIBLE)
# ======================================================
if not st.session_state.journey_started:

    if st.session_state.active_tab == "🏠 HOME":
        render_home(
            show_start_button=True
        )

    elif st.session_state.active_tab == "📊 OVERVIEW":
        render_overview()

    elif st.session_state.active_tab == "📖 HELP & FORMULA":
        render_help_formula()


# ======================================================
# WORKFLOW TABS (HIDDEN UNTIL START JOURNEY)
# ======================================================
if st.session_state.journey_started:

    tab_labels = WORKFLOW_TABS
    tabs = st.tabs(tab_labels)
    tab_map = dict(zip(tab_labels, tabs))

    # ======================================================
    # DATA UPLOAD TAB (DIREKOMENDASI)
    # ======================================================
    if "📂 DATA INPUT" in tab_map:
        with tab_map["📂 DATA INPUT"]:

            render_section_title("Data Input")
            render_data_tab()

    # ======================================================
    # WELL INFO TAB
    # ======================================================
    if "ℹ️ WELL INFO" in tab_map:
        with tab_map["ℹ️ WELL INFO"]:

            if has_las_data():  # jangan pakai las_ready global
                render_section_title("Well Information")
                render_well_info_tab(
                    well_info_data=get_meta("well_info", {}),
                    curves_df=get_meta("curves_df", pd.DataFrame()),
                    df_log=get_log_df()
                )
            else:
                render_las_empty_message(
                    "Well Information",
                    """
                    **Welcome to the Well Information panel!**

                    This section provides detailed metadata about your well once a LAS file is uploaded. You will be able to view:

                    - **Well Name** – the official name of the well
                    - **Company / Operator** – the organization responsible for drilling
                    - **Field / Location** – field name and coordinates
                    - **Available Curves** – a list of log curves present in the LAS file (GR, NPHI, RHOB, DT, RT, PERM, etc.)

                    **Tip:** No LAS file uploaded yet. Upload a LAS file using the sidebar to view well details and available log curves.
                    """
                )
        
    # ======================================================
    # DATA CONDITIONING TAB
    # ======================================================
    if "🧼 DATA CONDITIONING" in tab_map:
        with tab_map["🧼 DATA CONDITIONING"]:

            render_section_title("🧼 Data Conditioning")

            if has_las_data():
                render_data_conditioning_tab()
            else:
                st.markdown("""
                **Welcome to Data Conditioning!**

                This module allows you to clean, normalize, and prepare well log data before interpretation.

                You can perform:
                - QC analysis (missing data, curve completeness)
                - Depth resampling
                - Denoising (moving average, Gaussian, Savitzky-Golay)
                - Spike removal (Hampel filter, Z-score clipping)
                - Normalization (Robust, Standard, MinMax)

                **Tip:** Upload a LAS file first to activate this module.
                """)
                st.info("⬅️ Please upload LAS file to activate Data Conditioning.")

    # ======================================================
    # LOG DISPLAY TAB
    # ======================================================
    if "📈 LOG DISPLAY" in tab_map:
        with tab_map["📈 LOG DISPLAY"]:
            if has_las_data():
                render_section_title("Well Log Display")
                render_log_display(get_log_df(), get_meta("las"))
            else:
                render_las_empty_message(
                    "Well Log Display",
                    """
                    **Welcome to the Well Log Display panel!**

                    This section allows you to visualize your well log data once a LAS file is uploaded. You can:

                    - View multiple log tracks side by side (GR, NPHI, RHOB, DT, RT, PERM, etc.)
                    - Customize track display including colors, axis ranges, and grid settings
                    - Scroll and zoom through depth interactively

                    **Tip:** No LAS file uploaded yet. Upload a LAS file using the sidebar to view your well logs.
                    """
                )

    # ======================================================
    # PETROPHYSICS CALCULATIONS
    # ======================================================
    if "🧪 PETROPHYSICS" in tab_map:
        with tab_map["🧪 PETROPHYSICS"]:

            render_section_title("Petrophysics Calculations")

            if not has_las_data():

                st.markdown("""
                **Welcome to the Petrophysics Calculations panel!**

                This section allows you to perform key petrophysical computations once a LAS file is uploaded.

                - Calculate **Shale Volume (Vshale)**
                - Compute **Porosity**
                - Estimate **Water Saturation (Sw)**
                - Evaluate **Permeability**
                - Run **Custom Calculations**
                - Apply **Machine Learning Models**

                **Tip:** Upload a LAS file using the sidebar to activate all features.
                """)
                st.info("⬅️ Please upload a LAS file to activate this feature.")

            else:
                render_petrophysics()

    # ======================================================
    # ROCK PHYSICS / FRM TAB
    # ======================================================
    if "🔬 ROCK PHYSICS" in tab_map:
        with tab_map["🔬 ROCK PHYSICS"]:

            render_section_title("Rock Physics / FRM")

            if not has_las_data():

                st.markdown("""
                **Welcome to the Rock Physics / FRM panel!**

                This section allows you to generate rock physics attributes and fluid replacement modeling outputs once a LAS file is uploaded. You can:

                - Compute **Acoustic Impedance (AI)**
                - Compute **Shear Impedance (SI)**
                - Generate **Vp/Vs**
                - Estimate **Poisson’s Ratio**
                - Calculate **Lambda-Rho** and **Mu-Rho**
                - Prepare derived logs for **crossplot**, **data table**, and **export**

                **Tip:** Upload a LAS file using the sidebar to activate this feature.
                """)
                st.info("⬅️ Please upload a LAS file to activate this feature.")
            else:
                render_frm_tab(df_master)

    # ======================================================
    # GEOMECHANICS
    # ======================================================
    if "🪨 GEOMECHANICS" in tab_map:
        with tab_map["🪨 GEOMECHANICS"]:

            render_section_title("Geomechanics Analysis")

            if not has_las_data():

                st.markdown("""
                **Welcome to the Geomechanics Module!**

                This section is designed to analyze mechanical rock properties
                and in-situ stress conditions derived from well logs.

                **Planned capabilities include:**
                - Estimation of elastic properties (Young’s Modulus, Poisson’s Ratio)
                - UCS and rock strength correlations
                - Overburden stress and pore pressure
                - Horizontal stress estimation
                - Wellbore stability and mud window analysis
                - Fracture gradient prediction

                **Tip:** Upload a LAS file using the sidebar to activate geomechanics calculations.
                """)
                st.info("⬅️ Please upload a LAS file to activate the Geomechanics module.")

            else:
                render_geomechanics_up()
    # ======================================================
    # CROSSPLOT
    # ======================================================
    if "📉 CROSSPLOT" in tab_map:
        with tab_map["📉 CROSSPLOT"]:

            render_section_title("Crossplot Analysis")

            if not has_las_data():
                st.markdown("""
                **Welcome to the Crossplot Analysis panel!**

                This section allows you to analyze relationships between well log curves once a LAS file is uploaded. You can:

                - Create scatter plots between any two curves
                - Apply regression/trendlines
                - Interactive zoom and hover

                **Tip:** Upload LAS file to activate Crossplot.
                """)
                st.info("⬅️ Please upload a LAS file to activate this feature.")
            else:
                render_crossplot_tab()


    # ======================================================
    # DATA TABLE TAB
    # ======================================================
    if "📋 DATA TABLE" in tab_map:
        with tab_map["📋 DATA TABLE"]:

            render_section_title("Data Table Viewer")
            df = get_df() if has_las_data() else pd.DataFrame()

            if df is not None and not df.empty:
                render_data_table(df)
            else:
                st.markdown("""
                **Welcome to the Data Table Viewer!**

                This section allows you to inspect all your well log curves and calculated petrophysical parameters once a LAS file is uploaded. You can:

                - View raw LAS curves and computed parameters in a table format
                - Filter, sort, and search through your data interactively
                - Select or hide columns for customized table view
                - Export the table to CSV or Excel for further analysis

                **Tip:** No LAS file uploaded yet. Upload a LAS file using the sidebar to activate the Data Table Viewer.
                """)
                st.info("⬅️ Please upload a LAS file to activate this feature.")


    # ======================================================
    # EXPORT TAB
    # ======================================================
    if "💾 EXPORT" in tab_map:
        with tab_map["💾 EXPORT"]:

            render_section_title("Export")

            df = get_masked_df() if has_las_data() else pd.DataFrame()

            if isinstance(df, pd.DataFrame) and not df.empty:
                export_data(df)

            else:
                st.markdown("""
                **Welcome to the Export panel!**

                This section allows you to export all processed data and calculated petrophysical parameters once a LAS file is uploaded. You can:

                - Export **calculated parameters** and raw LAS curves
                - Download files in **CSV** or **Excel** formats
                - Use exported data for reporting or further analysis in other tools

                **Tip:** No LAS file uploaded yet. Upload a LAS file using the sidebar to enable data export.
                """)
                st.info("⬅️ Please upload a LAS file to activate this feature.")

    # ======================================================
    # TRAJECTORY TAB
    # ======================================================
    if "📡 TRAJECTORY" in tab_map:
        with tab_map["📡 TRAJECTORY"]:

            render_section_title("Trajectory Intelligence Suite")

            with st.expander("ℹ️ About Trajectory Module", expanded=False):
                st.markdown("""
                **Welcome to the Trajectory Intelligence Suite!**

                This module helps you upload, visualize, and analyze well trajectory data through an integrated directional drilling workflow.

                What you can do:
                - Visualize wellbore trajectory in 2D / 3D
                - Perform survey calculations and directional analysis
                - Run QAQC and data validation
                - Evaluate anti-collision risk
                - Review target window and completion design
                - Explore pad map and field layout
                - Generate engineering analytics, reports, and exports

                Upload trajectory data to unlock the full suite of engineering tools.
                """)

            df_trajectory = st.session_state.get("trajectory_df")
            render_trajectory_intelligence(df_trajectory)


    # ======================================================
    # SEISMIC TAB
    # ======================================================
    if "🌊 SEISMIC" in tab_map:
        with tab_map["🌊 SEISMIC"]:

            render_section_title("Seismic Interpretation")
            
            with st.expander("ℹ️ About Seismic Module", expanded=False):
                st.markdown("""
                **Welcome to the Seismic module!**

                This panel provides tools for seismic visualization and interpretation:

                - 📐 **2D seismic viewer** (inline / crossline / time slice)
                - 🧊 **Basic 3D seismic visualization**
                - 📊 **Seismic attributes**
                - 🎚️ Interactive sliders for **inline, crossline, and time**
                - 🔗 **Well–Seismic Tie (Upcoming)**

                """)
                st.info("⬇️ Upload seismic data (SEG-Y / numpy cube) to activate this module.")
            from modules.seismics.seismic import render_seismic_tab
            render_seismic_tab()

    # ======================================================
    # RESERVOIR TAB
    # ======================================================
    if "🛢️ RESERVOIR" in tab_map:
        with tab_map["🛢️ RESERVOIR"]:

            render_section_title("Reservoir Engineering")

            render_reservoir()