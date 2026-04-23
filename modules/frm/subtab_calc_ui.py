import streamlit as st
from utils.state_manager import get_grouped_curve_options


# =====================================
# MASTER OUTPUT LIST
# =====================================

ELASTIC_OUTPUTS = [

    "AI",
    "SI",
    "VPVS",
    "PR",
    "MU_RHO",
    "LAMBDA_RHO",
    "YOUNG_MOD",
    "BULK_MOD",
    "SHEAR_MOD",

]

FLUID_OUTPUTS = [

    "VP_WATER","VP_OIL","VP_GAS",
    "VS_WATER","VS_OIL","VS_GAS",

    "Rho_WATER","Rho_OIL","Rho_GAS",

    "AI_WATER","AI_OIL","AI_GAS",
    "SI_WATER","SI_OIL","SI_GAS",

    "VPVS_WATER","VPVS_OIL","VPVS_GAS",

    "MU_RHO_WATER","MU_RHO_OIL","MU_RHO_GAS",

    "LAMBDA_RHO_WATER",
    "LAMBDA_RHO_OIL",
    "LAMBDA_RHO_GAS",

    "AI_DIFF_GAS_WATER",
    "VP_DIFF_GAS_WATER",

]

ROCK_PHYSICS_OUTPUTS = list(
    dict.fromkeys(
        ELASTIC_OUTPUTS + FLUID_OUTPUTS
    )
)



def _safe_index(options, value, fallback=0):
    try:
        return options.index(value)
    except Exception:
        return fallback


def subtab_calc_ui(df):

    cols = df.columns.tolist()
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    options = get_grouped_curve_options()

    if not numeric_cols:
        st.warning("No numeric columns available for rock physics calculation.")
        return None

    last_inputs = st.session_state.get("rock_physics_last_inputs", {})
    last_outputs = st.session_state.get(
        "rp_selected_outputs_saved",
        ["AI","SI","VPVS","PR","MU_RHO","LAMBDA_RHO"],
    )

    # ======================
    # MODE
    # ======================
    st.markdown("### Mode")

    mode_label = st.radio(
        "Calculation Mode",
        options=["Elastic Properties","Fluid Substitution","Both"],
        horizontal=True,
        key="rp_mode",
    )

    mode_map = {
        "Elastic Properties": "elastic",
        "Fluid Substitution": "fluid",
        "Both": "both",
    }

    mode = mode_map[mode_label]

    # ======================
    # INPUT CURVES
    # ======================
    st.markdown("### Input Curves")

    c1, c2, c3 = st.columns(3)

    default_vp = last_inputs.get("vp_col")
    default_vs = last_inputs.get("vs_col")
    default_rho = last_inputs.get("rho_col")

    with c1:
        vp_col = st.selectbox(
            "VP Curve",
            options=options,
            index=_safe_index(options, default_vp),
            key="rp_vp_col",
        )

        vp_input_type = st.radio(
            "VP Input Type",
            ["Velocity","Slowness"],
            horizontal=True,
            key="vp_type"
        )

        if vp_input_type == "Velocity":
            vp_unit = st.selectbox(
                "VP Unit",
                ["m/s","ft/s"],
                key="vp_unit"
            )
        else:
            vp_unit = st.selectbox(
                "Slowness Unit",
                ["us/ft","us/m"],
                key="vp_unit"
            )

    with c2:
        vs_col = st.selectbox(
            "VS Curve",
            options=options,
            index=_safe_index(options, default_vs),
            key="rp_vs_col",
        )

        vs_input_type = st.radio(
            "VS Input Type",
            ["Velocity","Slowness"],
            horizontal=True,
            key="vs_type"
        )

        if vs_input_type == "Velocity":
            vs_unit = st.selectbox(
                "VS Unit",
                ["m/s","ft/s"],
                key="vs_unit"
            )
        else:
            vs_unit = st.selectbox(
                "Slowness Unit",
                ["us/ft","us/m"],
                key="vs_unit"
            )

    with c3:
        rho_col = st.selectbox(
            "Density Curve",
            options=options,
            index=_safe_index(options, default_rho),
            key="rp_rho_col",
        )

        rho_unit = st.selectbox(
            "Density Unit",
            ["g/cc","kg/m3"],
            key="rho_unit"
        )

    # ======================
    # POROSITY
    # ======================
    phi_col = None
    phi_unit = "fraction"

    if mode in ["fluid","both"]:

        st.markdown("### Fluid Input")

        phi_col = st.selectbox(
            "Porosity Curve",
            options=options,
            key="rp_phi_col",
        )

        phi_unit = st.selectbox(
            "Porosity Unit",
            ["fraction","pu","%",],
            index=0,
            key="rp_phi_unit",

            help="""
    fraction = 0–1
    pu = porosity unit (0–100)
    % = percent (0–100)
    """,
        )
    # ======================
    # ADVANCED SETTINGS
    # ======================
    with st.expander("Advanced Settings", expanded=False):

        c1, c2 = st.columns(2)

        with c1:
            depth_col = st.selectbox(
                "Depth Column",
                options=["None"] + numeric_cols,
                key="rp_depth_col",
            )

        with c2:
            fillna_options = [
                "None",
                "Forward Fill",
                "Backward Fill",
                "Interpolate",
            ]

            fillna_default = st.session_state.get(
                "rp_fillna_method",
                "None",
            )

            fillna_method = st.selectbox(
                "Missing value handling",
                options=fillna_options,
                index=fillna_options.index(fillna_default),
                key="rp_fillna_method",
            )

        overwrite_existing = st.checkbox(
            "Overwrite existing curves",
            value=st.session_state.get(
                "rp_overwrite_existing",
                False,
            ),
            key="rp_overwrite_existing",
        )

    # ======================
    # OUTPUT SELECTION
    # ======================
    st.markdown("### Output Curves")

    # ======================
    # FILTER OUTPUT BY MODE
    # ======================
    if mode == "elastic":
        available_outputs = ELASTIC_OUTPUTS
    elif mode == "fluid":
        available_outputs = FLUID_OUTPUTS
    else:
        available_outputs = ROCK_PHYSICS_OUTPUTS

    valid_last_outputs = [
        c for c in last_outputs
        if c in ROCK_PHYSICS_OUTPUTS
    ]

    selected_outputs = st.multiselect(
        "Choose rock physics attributes",
        options=available_outputs,
        default=[
            o for o in valid_last_outputs
            if o in available_outputs
        ],
        key="rp_selected_outputs",
    )

    st.session_state["rp_selected_outputs_saved"] = selected_outputs

    # ======================
    # ACTION BUTTONS
    # ======================
    c1, c2 = st.columns(2)

    with c1:
        run_clicked = st.button(
            "Generate Curves",
            use_container_width=True,
            key="rp_run_btn",
        )

    with c2:
        reset_clicked = st.button(
            "Reset",
            use_container_width=True,
            key="rp_reset_btn",
        )

    # ======================
    # RETURN VALUES
    # ======================
    return {
        "vp_col": None if vp_col == "None" else vp_col,
        "vs_col": None if vs_col == "None" else vs_col,
        "rho_col": None if rho_col == "None" else rho_col,
        "phi_col": None if phi_col == "None" else phi_col,
        "depth_col": None if depth_col == "None" else depth_col,
        "fillna_method": fillna_method,
        "overwrite_existing": overwrite_existing,
        "selected_outputs": selected_outputs,
        "run_clicked": run_clicked,
        "reset_clicked": reset_clicked,
        "mode": mode,
        "vp_input_type": vp_input_type,
        "vp_unit": vp_unit,

        "vs_input_type": vs_input_type,
        "vs_unit": vs_unit,

        "rho_unit": rho_unit,
        "phi_unit": phi_unit,
    }