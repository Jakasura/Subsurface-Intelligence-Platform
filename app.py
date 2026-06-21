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

from utils.render_cards import render_cards


# ======================================================
# INIT STATE
# ======================================================
init_state()

if "project_refresh" not in st.session_state:
    st.session_state.project_refresh=False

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

def reset_project():

    keep_states = {
        "journey_started",
        "splash_done",
        "active_tab",
    }

    for key in list(st.session_state.keys()):
        if key not in keep_states:
            del st.session_state[key]


    # pastikan tetap masuk workflow
    st.session_state.journey_started = True

    # kembali ke tab data input
    st.session_state.active_tab = "📂 DATA INPUT"

    st.rerun()

def get_project_status():

    status = []

    # WELL LOG
    if has_las_data():

        df = get_df()

        curves = 0

        if isinstance(df, pd.DataFrame):
            curves = len(df.columns)


        status.append(
            {
                "name":"Well Logs",
                "icon":"🟢",
                "curves":curves,
                "samples":len(df) if isinstance(df,pd.DataFrame) else 0
            }
        )


    # TRAJECTORY
    traj = st.session_state.get("trajectory_df")

    if traj is not None:

        status.append(
            {
                "name":"Trajectory",
                "icon":"🟣",
                "samples": len(traj),
                "type":"Survey Points"
            }
        )


    # SEISMIC
    seismic_keys = [
        "seismic_data",
        "seismic_cube",
        "segy_data",
        "seismic_volume"
    ]


    for key in seismic_keys:

        if key in st.session_state and st.session_state[key] is not None:


            seismic_obj = st.session_state[key]


            try:
                shape = seismic_obj.shape
            except:
                shape = None


            status.append(
                {
                    "name":"Seismic",
                    "icon":"🔵",
                    "shape":shape,
                    "type":key
                }
            )

            break

    # HORIZON 2D
    horizon_2d = st.session_state.get(
        "horizon_2d_data",
        {}
    )

    if horizon_2d:

        total_points = sum(
            len(item["data"])
            for item in horizon_2d.values()
            if "data" in item
        )

        status.append(
            {
                "name":"Horizon 2D",
                "icon":"🟡",
                "count":len(horizon_2d),
                "samples":total_points
            }
        )

    # HORIZON 3D
    horizon_3d = st.session_state.get(
        "horizon_3d_data",
        {}
    )

    if horizon_3d:

        total_points = sum(
            len(item["data"])
            for item in horizon_3d.values()
            if "data" in item
        )

        status.append(
            {
                "name":"Horizon 3D",
                "icon":"🟠",
                "count":len(horizon_3d),
                "samples":total_points
            }
        )

    return status

def render_sidebar_status():

    status = get_project_status()


    st.markdown(
    """
    <div style="
    background:#060a18;
    border:1px solid rgba(249,115,22,.3);
    border-radius:14px;
    padding:12px;
    ">
    """,
    unsafe_allow_html=True
    )


    st.markdown(
    f"""
    <div style="
    color:#f97316;
    font-size:13px;
    font-weight:700;
    ">
    DATASET STATUS
    </div>

    <div style="
    font-size:24px;
    color:#e5e7eb;
    font-weight:700;
    ">
    {len(status)}
    </div>

    <div style="
    color:#9ca3af;
    font-size:12px;
    ">
    Active Dataset
    </div>
    """,
    unsafe_allow_html=True
    )


    st.markdown("</div>",unsafe_allow_html=True)



    for item in status:

        st.markdown(
        f"""
        <div style="
        margin-top:8px;
        padding:8px;
        border-radius:10px;
        background:#0b1220;
        border:1px solid #1f2937;
        ">

        {item["icon"]}
        <b>{item["name"]}</b>

        </div>
        """,
        unsafe_allow_html=True
        )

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
# SIDEBAR
# ======================================================
def render_project_sidebar():
    with st.sidebar:
        if os.path.exists(LOGO_PATH):
            st.image(LOGO_PATH, use_container_width=True)
        st.markdown("---")

        # ==============================
        # PROJECT STATUS
        # ==============================
        st.subheader("📁 Project Status")
        project_status = get_project_status()

        if project_status:
            names = [x["name"] for x in project_status]

            st.success(f"🟢 {len(project_status)} Dataset Active")
            for item in project_status:


                # =====================
                # WELL LOGS
                # =====================
                if item["name"] == "Well Logs":

                    st.markdown(
                    f"""
                    <div style="
                    padding:8px 10px;
                    margin-bottom:14px;
                    background:#0b1220;
                    border-radius:10px;
                    border:1px solid #1f2937;
                    font-size:13px;
                    line-height:1.35;
                    ">

                    {item["icon"]}
                    <b>{item["name"]}</b>


                    <div style="
                    margin-top:4px;
                    padding-left:18px;
                    font-size:12px;
                    color:#d1d5db;
                    line-height:1.1;
                    ">

                    📊 Samples :
                    <b>{item.get("samples",0):,}</b><br>
                    📈 Curves :
                    <b>{item.get("curves",0)}</b>

                    </div>


                    </div>
                    """,
                    unsafe_allow_html=True
                    )

                # =====================
                # TRAJECTORY
                # =====================
                elif item["name"] == "Trajectory":

                    st.markdown(
                    f"""
                    <div style="
                    padding:8px 10px;
                    margin-bottom:14px;
                    background:#0b1220;
                    border-radius:10px;
                    border:1px solid #1f2937;
                    font-size:13px;
                    line-height:1.35;
                    ">

                    {item["icon"]}
                    <b>{item["name"]}</b>


                    <div style="
                    margin-top:4px;
                    padding-left:18px;
                    font-size:12px;
                    color:#d1d5db;
                    line-height:1.1;
                    ">

                    📍 Survey Points :
                    <b>{item.get("samples",0):,}</b><br>
                    🧭 Type :
                    <b>{item.get("type","Survey")}</b>

                    </div>


                    </div>
                    """,
                    unsafe_allow_html=True
                    )

                # =====================
                # SEISMIC
                # =====================
                elif item["name"] == "Seismic":
                    shape = item.get("shape")

                    if shape:
                        seismic_info = " × ".join(
                            map(str,shape)
                        )
                    else:
                        seismic_info = "Loaded"

                    st.markdown(
                    f"""
                    <div style="
                    padding:8px 10px;
                    margin-bottom:14px;
                    background:#0b1220;
                    border-radius:10px;
                    border:1px solid #1f2937;
                    font-size:13px;
                    line-height:1.35;
                    ">

                    {item["icon"]}
                    <b>{item["name"]}</b>


                    <div style="
                    margin-top:4px;
                    padding-left:18px;
                    font-size:12px;
                    color:#d1d5db;
                    line-height:1.1;
                    ">

                    🧊 Volume :
                    <b>{seismic_info}</b><br>
                    📂 Source :
                    <b>{item.get("type","Seismic")}</b>

                    </div>


                    </div>
                    """,
                    unsafe_allow_html=True
                    )
                # =====================
                # HORIZON 2D / 3D
                # =====================
                elif item["name"] in [
                    "Horizon 2D",
                    "Horizon 3D"
                ]:

                    st.markdown(
                    f"""
                    <div style="
                    padding:8px 10px;
                    margin-bottom:14px;
                    background:#0b1220;
                    border-radius:10px;
                    border:1px solid #1f2937;
                    font-size:13px;
                    line-height:1.35;
                    ">

                    {item["icon"]}
                    <b>{item["name"]}</b>

                    <div style="
                    margin-top:4px;
                    padding-left:18px;
                    font-size:12px;
                    color:#d1d5db;
                    line-height:1.1;
                    ">

                    🗺️ Horizons :
                    <b>{item.get("count",0)}</b><br>

                    📍 Points :
                    <b>{item.get("samples",0):,}</b>

                    </div>

                    </div>
                    """,
                    unsafe_allow_html=True
                    )
        else:
            st.info("⚪ Empty Workspace")

            st.caption(
                """
                Supported:

                • LAS / Well Log
                • Trajectory Survey
                • Seismic Volume
                • Horizon 2D
                • Horizon 3D
                """
            )

        st.markdown("---")

        # ==============================
        # PROJECT CONTROL
        # ==============================
        st.subheader("⚙️ Project Control")
        if st.session_state.journey_started:
            st.warning(
                """
                Reset will remove:

                • Uploaded data
                • Metadata
                • Calculations
                • Generated results
                """
            )

            confirm_reset = st.checkbox(
                "Confirm reset project"
            )

            if confirm_reset:

                if st.button(
                    "♻️ RESET PROJECT",
                    use_container_width=True
                ):

                    reset_project()

        st.markdown("---")

        st.caption(
            f"""
            Version: {DASHBOARD_VERSION}

            Developed for
            Subsurface Analytics Workflow
            """
        )
        st.markdown("💡 **Suggestions / Feedback:** [Click here](https://forms.gle/1RJnrpLVMPbjPPkX8)")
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
        render_home(show_start_button=True)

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
            render_project_sidebar()

    # ======================================================
    # WELL INFO TAB
    # ======================================================
    if "ℹ️ WELL INFO" in tab_map:
        with tab_map["ℹ️ WELL INFO"]:

            if has_las_data():
                render_section_title("Well Information")
                well_info_data = get_meta("well_info")
                curves_df = get_meta("curves_df")
                df_original = get_raw_df()

                if well_info_data is None:
                    well_info_data = {}

                if curves_df is None:
                    curves_df = pd.DataFrame()

                if df_original is None:
                    df_original = pd.DataFrame()

                render_well_info_tab(
                    well_info_data=well_info_data,
                    curves_df=curves_df,
                    df_original=df_original
                )
            else:
                render_las_empty_message(
                    "Well Information",
                    """
                    **Welcome to the Well Information!**

                    This section provides detailed metadata about your well once a LAS file is uploaded. 
                    
                    You will be able to view:
                    - **Well Name** – the official name of the well
                    - **Company / Operator** – the organization responsible for drilling
                    - **Field / Location** – field name and coordinates
                    - **Available Curves** – a list of log curves present in the LAS file (GR, NPHI, RHOB, DT, RT, PERM, etc.)

                    **Tip:** No LAS file uploaded yet. Upload a LAS file using the sidebar to view well details and available log curves.
                    """
                )
                st.info("⬅️ Please upload a Well data to activate the Well Info module.")
        
    # ======================================================
    # DATA CONDITIONING TAB
    # ======================================================
    if "🧼 DATA CONDITIONING" in tab_map:
        with tab_map["🧼 DATA CONDITIONING"]:

            render_section_title("Data Conditioning")

            if has_las_data():
                render_data_conditioning_tab()
            else:
                st.markdown("""
                **Welcome to Data Conditioning Module!**

                This module allows you to clean, normalize, and prepare well log data before interpretation.

                You can perform:
                - QC analysis (missing data, curve completeness)
                - Depth resampling
                - Denoising (moving average, Gaussian, Savitzky-Golay)
                - Spike removal (Hampel filter, Z-score clipping)
                - Normalization (Robust, Standard, MinMax)

                **Tip:** Upload a LAS file first to activate this module.
                """)
                st.info("⬅️ Please upload a Well data to activate the Data Conditioning module.")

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
                    **Welcome to the Well Log Display Module!**

                    This section allows you to visualize your well log data once a LAS file is uploaded.

                    You can perform:
                    - View multiple log tracks side by side (GR, NPHI, RHOB, DT, RT, PERM, etc.)
                    - Customize track display including colors, axis ranges, and grid settings
                    - Scroll and zoom through depth interactively

                    **Tip:** No LAS file uploaded yet. Upload a LAS file using the sidebar to view your well logs.
                    """
                )
                st.info("⬅️ Please upload a Well data to activate the Log Display module.")

    # ======================================================
    # PETROPHYSICS CALCULATIONS
    # ======================================================
    if "🧪 PETROPHYSICS" in tab_map:
        with tab_map["🧪 PETROPHYSICS"]:

            render_section_title("Petrophysics Calculations")

            if not has_las_data():

                st.markdown("""
                **Welcome to the Petrophysics Calculations Module!**

                This section allows you to perform key petrophysical computations once a LAS file is uploaded.
                
                You can perform:
                - Calculate **Shale Volume (Vshale)**
                - Compute **Porosity**
                - Estimate **Water Saturation (Sw)**
                - Evaluate **Permeability**
                - Run **Custom Calculations**
                - Apply **Machine Learning Models**

                **Tip:** Upload a LAS file using the sidebar to activate all features.
                """)
                st.info("⬅️ Please upload a Well data to activate the Petrophysics module.")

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
                **Welcome to the Rock Physics / FRM Module!**

                This section allows you to generate rock physics attributes and fluid replacement modeling outputs once a LAS file is uploaded.

                You can perform:
                - Compute **Acoustic Impedance (AI)**
                - Compute **Shear Impedance (SI)**
                - Generate **Vp/Vs**
                - Estimate **Poisson’s Ratio**
                - Calculate **Lambda-Rho** and **Mu-Rho**
                - Prepare derived logs for **crossplot**, **data table**, and **export**

                **Tip:** Upload a LAS file using the sidebar to activate this feature.
                """)
                st.info("⬅️ Please upload a Well data to activate the Rock Physics module.")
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

                You can perform:
                - Estimation of elastic properties (Young’s Modulus, Poisson’s Ratio)
                - UCS and rock strength correlations
                - Overburden stress and pore pressure
                - Horizontal stress estimation
                - Wellbore stability and mud window analysis
                - Fracture gradient prediction

                **Tip:** Upload a LAS file using the sidebar to activate geomechanics calculations.
                """)
                st.info("⬅️ Please upload a Well data to activate the Geomechanics module.")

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
                **Welcome to the Crossplot Analysis Module!**

                This section allows you to analyze relationships between well log curves once a LAS file is uploaded.

                You can perform:
                - Create scatter plots between any two curves
                - Apply regression/trendlines
                - Interactive zoom and hover

                **Tip:** Upload LAS file to activate Crossplot.
                """)
                st.info("⬅️ Please upload a Well data to activate the Crossplot module.")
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
                **Welcome to the Data Table Viewer Module!**

                This section allows you to inspect all your well log curves and calculated petrophysical parameters once a LAS file is uploaded.
                
                You can perform:
                - View raw LAS curves and computed parameters in a table format
                - Filter, sort, and search through your data interactively
                - Select or hide columns for customized table view
                - Export the table to CSV or Excel for further analysis

                **Tip:** No LAS file uploaded yet. Upload a LAS file using the sidebar to activate the Data Table Viewer.
                """)
                st.info("⬅️ Please upload a Well data to activate the Data Table module.")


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
                **Welcome to the Export Module!**

                This section allows you to export all processed data and calculated petrophysical parameters once a LAS file is uploaded.

                You can perform:
                - Export **calculated parameters** and raw LAS curves
                - Download files in **CSV** or **Excel** formats
                - Use exported data for reporting or further analysis in other tools

                **Tip:** No LAS file uploaded yet. Upload a LAS file using the sidebar to enable data export.
                """)
                st.info("⬅️ Please upload a Well data to activate the Export module.")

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

                You can perform:
                - Visualize wellbore trajectory in 2D / 3D
                - Perform survey calculations and directional analysis
                - Run QAQC and data validation
                - Evaluate anti-collision risk
                - Review target window and completion design
                - Explore pad map and field layout
                - Generate engineering analytics, reports, and exports

                Upload trajectory data to unlock the full suite of engineering tools.
                """)
                st.info("⬅️ Please upload a Trajectory file to activate the Trajectory module.")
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