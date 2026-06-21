from modules.data_tab.project_folder_ui import render_project_folder_selector
import streamlit as st
import pandas as pd
from .well_uploader import render_well_upload
from .traj_upload_v2 import load_trajectory_data
from .seismic_upload_v2 import render_segy_upload_tab
from .witsml_loader_ui import render_witsml_loader
from .cloud_loader import render_cloud_uploader
from .horizon_upload import render_horizon_upload


def render_data_tab():
    sub_tabs = st.tabs([
        "📂 Project Folder",
        "🧾 Well",
        "📡 Trajectory",
        "🌊 Seismic (SEG-Y)",
        "🗺️ Horizon"
    ])

    with sub_tabs[0]:
        render_project_folder_selector()

    # -----------------------------
    # LAS Tab
    # -----------------------------
    with sub_tabs[1]:
        render_well_upload()

    # -----------------------------
    # Trajectory Tab
    # -----------------------------
    with sub_tabs[2]:
        st.subheader("Upload Trajectory")

        source = st.radio(
            "Data source",
            ["Local Upload","Google Drive / Cloud"],
            horizontal=True
        )

        if source=="Local Upload":
            uploaded_traj = st.file_uploader(
                "Upload trajectory file(s)",
                type=["csv","xlsx", "trajectory"],
                accept_multiple_files=True,
                key="traj_upload"
            )

        else:

            uploaded_traj = render_cloud_uploader(
                supported_formats=["csv","xlsx","trajectory"],
                key_prefix="traj_cloud"
            )

        df = load_trajectory_data(uploaded_traj)

        if df is None:
            st.warning("No valid trajectory files")

        else:
            st.session_state["trajectory_df"]=df
            if isinstance(df,dict):
                well_names=list(df.keys())
                preview_df=pd.concat([d.assign(well_name=name)for name,d in df.items()], ignore_index=True)

            else:
                well_names=["Trajectory"]
                preview_df=df.assign(well_name="Trajectory")
            st.success(f"{len(well_names)} file(s) loaded")

            if isinstance(df, dict):
                preview_list = []

                for name, d in df.items():
                    preview_list.append(d.head().assign(well_name=name))

                preview_df = pd.concat(preview_list, ignore_index=True)

            else:
                preview_df = df.head().assign(well_name="Trajectory")

            st.dataframe(preview_df, use_container_width=True)

            st.caption("Detected wells: "+", ".join(well_names))

    # -----------------------------
    # Seismic Tab
    # -----------------------------
    with sub_tabs[3]:
        render_segy_upload_tab()

    with sub_tabs[4]:

        render_horizon_upload()