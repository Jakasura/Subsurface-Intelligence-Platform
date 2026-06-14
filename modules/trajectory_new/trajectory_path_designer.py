import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from .generate_survey import generate_survey
import numpy as np

def add_geometry(df, start_east=0, start_north=0, start_tvd=0):

    if df.empty:
        return df

    northings=[]
    eastings=[]
    tvds=[]
    vertical_sections=[]

    north=start_north
    east=start_east
    tvd=start_tvd

    prev_md=0
    prev_inc=0
    prev_azi=0

    for _,row in df.iterrows():

        md=float(row["MD"])
        inc=float(row["INC"])
        azi=float(row["AZI"])

        delta_md=md-prev_md

        avg_inc=np.radians((inc+prev_inc)/2)
        avg_azi=np.radians((azi+prev_azi)/2)

        delta_tvd = delta_md * np.cos(avg_inc)
        horizontal = delta_md * np.sin(avg_inc)

        delta_n = horizontal * np.cos(avg_azi)
        delta_e = horizontal * np.sin(avg_azi)

        north += delta_n
        east += delta_e
        tvd += delta_tvd

        vs = np.sqrt(north**2 + east**2)

        northings.append(north)
        eastings.append(east)
        tvds.append(tvd)
        vertical_sections.append(vs)

        prev_md=md
        prev_inc=inc
        prev_azi=azi

    df=df.copy()
    df["TVD"]=tvds
    df["Northing"]=northings
    df["Easting"]=eastings
    df["VS"]=vertical_sections

    return df

def resample_survey(df, step=30):

    if df.empty:
        return df

    md_min = df["MD"].min()
    md_max = df["MD"].max()

    md_new = np.arange(md_min, md_max + step, step)

    df_new = pd.DataFrame({"MD": md_new})

    df_new = pd.merge_asof(
        df_new.sort_values("MD"),
        df.sort_values("MD"),
        on="MD",
        direction="nearest"
    )

    return df_new

def apply_td_limit(df, td):
    if df.empty:
        return df

    return df[df["MD"] <= td].copy()

def render_trajectory_path_designer(df_trajectory=None):

    st.subheader("🛣 Trajectory Path Designer")

    # ====================================================
    # SESSION INIT
    # ====================================================
    if "traj_sections" not in st.session_state:
        st.session_state.traj_sections=[{
            "Type":"Vertical",
            "Length":500,
            "DLS":0,
            "Target_INC":0,
            "Azimuth":180
        }]

    # ====================================================
    # GLOBAL SETTINGS
    # ====================================================

    st.markdown("### ⚙️ Trajectory Settings")

    p1,p2,p3,p4,p5,p6=st.columns(6)

    with p1:
        kop=st.number_input(
            "KOP",
            value=500.0
        )

    with p2:
        td=st.number_input(
            "TD",
            value=3500.0
        )

    with p3:
        step=st.selectbox(
            "Survey Step",
            [10,30,50],
            key="survey_step"
        )

    with p4:
        method=st.selectbox(
            "Method",
            [
                "Minimum Curvature",
                "Radius Curvature",
                "Tangential",
                "Average Angle"
            ],
            key="traj_method"
        )

    with p5:
        start_east=st.number_input(
            "Start Easting",
            value=0.0
        )

    with p6:
        start_north=st.number_input(
            "Start Northing",
            value=0.0
        )

    st.divider()

    # ====================================================
    # ADD SECTION
    # ====================================================

    st.markdown("### ➕ Add Trajectory Section")

    c1,c2,c3,c4,c5,c6=st.columns(6)

    with c1:
        sec_type=st.selectbox(
            "Type",
            ["Vertical","Build","Hold","Drop","Turn"],
            key="add_section_type"
        )

    with c2:
        sec_length=st.number_input(
            "Length",
            value=500.0,
            step=50.0
        )

    with c3:
        sec_dls=st.number_input(
            "DLS",
            value=3.0,
            step=.5
        )

    with c4:
        sec_inc=st.number_input(
            "Target INC",
            value=45.0
        )

    with c5:
        sec_azi=st.number_input(
            "Azimuth",
            value=180.0
        )

    with c6:

        add_section=st.button(
            "➕ Add",
            use_container_width=True
        )

    if add_section:

        st.session_state.traj_sections.append({

            "Type":sec_type,
            "Length":sec_length,
            "DLS":sec_dls,
            "Target_INC":sec_inc,
            "Azimuth":sec_azi

        })

        st.rerun()

    st.divider()

    # ====================================================
    # TRAJECTORY TABLE
    # ====================================================

    st.markdown("### 📋 Trajectory Program")

    df=pd.DataFrame(
        st.session_state.traj_sections
    )

    if "selected" not in df.columns:
        df["selected"]=False

    edited=st.data_editor(

        df,
        key="trajectory_table",

        use_container_width=True,
        num_rows="dynamic",
        height=350,

        column_config={

            "selected":
            st.column_config.CheckboxColumn(
                "Select"
            ),

            "Type":
            st.column_config.SelectboxColumn(
                "Type",
                options=[
                    "Vertical",
                    "Build",
                    "Hold",
                    "Drop",
                    "Turn"
                ]
            )
        }
    )

    st.session_state.traj_sections=edited.drop(
        columns=["selected"]
    ).to_dict("records")

    # ====================================================
    # DELETE ACTIONS
    # ====================================================
    d1,d2,d3,d4=st.columns([1,1,1,1])
    with d1:

        delete_mode=st.selectbox(

            "Delete",

            [
                "Selected Rows",
                "By Type",
                "All Rows"
            ],

            key="delete_mode"
        )

    with d2:

        type_filter=st.selectbox(

            "Type Filter",

            [
                "Vertical",
                "Build",
                "Hold",
                "Drop",
                "Turn"
            ],

            key="delete_type_filter"
        )

    with d3:

        apply_delete=st.button(
            "🗑 Apply"
        )

    with d4:

        generate=st.button(
            "🚀 Generate",
            use_container_width=True
        )

    if apply_delete:

        temp=edited.copy()

        if delete_mode=="Selected Rows":

            temp=temp[
                temp.selected==False
            ]

        elif delete_mode=="By Type":

            temp=temp[
                temp.Type!=type_filter
            ]

        elif delete_mode=="All Rows":

            temp=temp.iloc[0:0]

        temp=temp.drop(
            columns=["selected"]
        )

        st.session_state.traj_sections=(
            temp.to_dict("records")
        )

        st.rerun()

    # ====================================================
    # GENERATE
    # ====================================================

    if generate:

        survey=generate_survey(
            pd.DataFrame(
                st.session_state.traj_sections
            )
        )

        survey=resample_survey(
            survey,
            step=step
        )

        survey=apply_td_limit(
            survey,
            td
        )

        survey=add_geometry(

            survey,
            start_east=start_east,
            start_north=start_north

        )

        st.session_state[
            "generated_survey"
        ]=survey

    st.divider()

    # ====================================================
    # PREVIEW BELOW TABLE
    # ====================================================

    st.markdown(
        "### 🌍 Well Path Preview"
    )

    if "generated_survey" in st.session_state:

        survey=st.session_state[
            "generated_survey"
        ]

        tabs=st.tabs([
            "Plan",
            "Section",
            "3D"
        ])

        with tabs[0]:

            fig=go.Figure()

            fig.add_trace(
                go.Scatter(
                    x=survey["Easting"],
                    y=survey["Northing"],
                    mode="lines+markers"
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with tabs[1]:

            fig=go.Figure()

            fig.add_trace(
                go.Scatter(
                    x=survey["VS"],
                    y=-survey["TVD"]
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with tabs[2]:

            fig=go.Figure()

            fig.add_trace(

                go.Scatter3d(

                    x=survey["Easting"],
                    y=survey["Northing"],
                    z=-survey["TVD"],

                    mode="lines"
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with st.expander(
            "Survey Program"
        ):
            st.dataframe(
                survey,
                use_container_width=True
            )