import streamlit as st
import pandas as pd

def render_lithology_calc_ui(df: pd.DataFrame = None, track_index: int = 0):
    st.subheader(f"Lithology Track #{track_index + 1}")

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    all_cols = df.columns.tolist()

    default_depth = next((c for c in all_cols if c.upper() in ["DEPTH", "DEPT", "MD"]), all_cols[0] if all_cols else None)
    default_rhob = next((c for c in all_cols if c.upper() in ["RHOB", "DEN", "RHOZ", "DENSITY"]), None)
    default_nphi = next((c for c in all_cols if c.upper() in ["NPHI", "NEUT", "NEU", "NEUTRON"]), None)
    default_gr = next((c for c in all_cols if c.upper() in ["GR", "GAMMA", "GAMMA_RAY"]), None)
    default_dt = next((c for c in all_cols if c.upper() in ["DT", "DTC", "SONIC"]), None)
    default_rt = next((c for c in all_cols if c.upper() in ["RT", "RESD", "ILD", "LLD", "RESISTIVITY"]), None)

    c1, c2 = st.columns(2)

    with c1:
        # depth_col = st.selectbox(
            # "Depth Curve",
            # options=all_cols,
            # index=all_cols.index(default_depth) if default_depth in all_cols else 0,
            # key=f"lith_depth_{track_index}"
        # )

        rhob_col = st.selectbox(
            "Density / RHOB",
            options=all_cols,
            index=all_cols.index(default_rhob) if default_rhob in all_cols else 0,
            key=f"lith_rhob_{track_index}"
        )

        nphi_col = st.selectbox(
            "Neutron / NPHI",
            options=all_cols,
            index=all_cols.index(default_nphi) if default_nphi in all_cols else 0,
            key=f"lith_nphi_{track_index}"
        )

    with c2:
        gr_col = st.selectbox(
            "Gamma Ray / GR",
            options=all_cols,
            index=all_cols.index(default_gr) if default_gr in all_cols else 0,
            key=f"lith_gr_{track_index}"
        )

        use_dt = st.checkbox("Use Sonic / DT", value=(default_dt is not None), key=f"use_dt_{track_index}")
        dt_col = None
        if use_dt:
            dt_col = st.selectbox(
                "Sonic / DT",
                options=all_cols,
                index=all_cols.index(default_dt) if default_dt in all_cols else 0,
                key=f"lith_dt_{track_index}"
            )

        use_rt = st.checkbox("Use Resistivity", value=(default_rt is not None), key=f"use_rt_{track_index}")
        rt_col = None
        if use_rt:
            rt_col = st.selectbox(
                "Resistivity",
                options=all_cols,
                index=all_cols.index(default_rt) if default_rt in all_cols else 0,
                key=f"lith_rt_{track_index}"
            )

    st.markdown("### Lithology Parameters")

    p1, p2, p3 = st.columns(3)
    with p1:
        fluid_density = st.number_input(
            "Fluid Density (ρf)",
            min_value=0.5,
            max_value=1.5,
            value=1.0,
            step=0.01,
            key=f"rho_f_{track_index}"
        )
    with p2:
        gr_clean = st.number_input(
            "GR Clean",
            min_value=0.0,
            max_value=300.0,
            value=30.0,
            step=1.0,
            key=f"gr_clean_{track_index}"
        )
    with p3:
        gr_shale = st.number_input(
            "GR Shale",
            min_value=0.0,
            max_value=300.0,
            value=120.0,
            step=1.0,
            key=f"gr_shale_{track_index}"
        )

    p4, p5 = st.columns(2)
    with p4:
        smoothing_window = st.slider(
            "Smoothing Window",
            min_value=1,
            max_value=21,
            value=5,
            step=2,
            key=f"smoothing_window_{track_index}"
        )
    with p5:
        classification_mode = st.selectbox(
            "Classification Mode",
            options=["basic", "enhanced"],
            index=1,
            key=f"class_mode_{track_index}"
        )

    show_debug = st.checkbox(
        "Show Lithology Calculation Result",
        value=False,
        key=f"show_lith_debug_{track_index}"
    )

    if show_debug:
        df_debug = st.session_state.get("df_lith", df)
        debug_cols = [
            "DEPTH_PLOT",
            "VOL_ILLITE", "VOL_QUARTZ", "VOL_CALCITE", "VOL_DOLO",
            "PHIT", "LITHOLOGY", "CONFIDENCE",
            "RHOB_THEORETICAL", "NPHI_THEORETICAL",
            "GR_THEORETICAL", "DT_THEORETICAL", "MODEL_ERROR"
        ]

        existing_debug_cols = [c for c in debug_cols if c in df_debug.columns]

        if existing_debug_cols:
            st.write("### Debug Lithology Calc")
            st.dataframe(df_debug[existing_debug_cols])
        else:
            st.warning("No main debug columns found")

        extra_debug_cols = [
            "DEBUG_VSH",
            "DEBUG_RHO_MA_EST",
            "DEBUG_SOLID_FRACTION",
            "DEBUG_RHOB_INPUT",
            "DEBUG_NPHI_INPUT",
            "DEBUG_GR_INPUT"
        ]

        existing_extra = [c for c in extra_debug_cols if c in df_debug.columns]

        if existing_extra:
            st.write("### Internal Calc Debug")
            st.dataframe(df_debug[existing_extra])

    config = {
        "depth_col": "__DEPTH_INDEX__",
        "rhob_col": rhob_col,
        "nphi_col": nphi_col,
        "gr_col": gr_col,
        "dt_col": dt_col if use_dt else None,
        "rt_col": rt_col if use_rt else None,
        "fluid_density": fluid_density,
        "gr_clean": gr_clean,
        "gr_shale": gr_shale,
        "smoothing_window": smoothing_window,
        "classification_mode": classification_mode,
        "show_debug": show_debug,
    }

    return config