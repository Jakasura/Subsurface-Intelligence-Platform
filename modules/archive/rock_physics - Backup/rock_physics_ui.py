import streamlit as st


ROCK_PHYSICS_OUTPUTS = [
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


def _safe_index(options, value, fallback=0):
    try:
        return options.index(value)
    except Exception:
        return fallback


def build_rock_physics_ui(df):
    cols = df.columns.tolist()
    numeric_cols = df.select_dtypes(include="number").columns.tolist()

    if not numeric_cols:
        st.warning("No numeric columns available for rock physics calculation.")
        return None

    last_inputs = st.session_state.get("rock_physics_last_inputs", {})
    last_outputs = st.session_state.get("rp_selected_outputs_saved", ["AI", "SI", "VPVS", "PR", "MU_RHO", "LAMBDA_RHO"])

    vp_options = ["None"] + numeric_cols
    vs_options = ["None"] + numeric_cols
    rho_options = ["None"] + numeric_cols
    depth_options = ["None"] + cols

    default_vp = last_inputs.get("vp_col") if last_inputs.get("vp_col") in numeric_cols else "None"
    default_vs = last_inputs.get("vs_col") if last_inputs.get("vs_col") in numeric_cols else "None"
    default_rho = last_inputs.get("rho_col") if last_inputs.get("rho_col") in numeric_cols else "None"

    default_depth = last_inputs.get("depth_col")
    if default_depth not in cols:
        default_depth = "None"
        for c in depth_options:
            if str(c).upper() in ["DEPT", "DEPTH", "MD", "TVDSS"]:
                default_depth = c
                break

    st.markdown("### Input Curves")
    c1, c2, c3 = st.columns(3)

    with c1:
        vp_col = st.selectbox(
            "VP Curve",
            options=vp_options,
            index=_safe_index(vp_options, default_vp),
            key="rp_vp_col"
        )

    with c2:
        vs_col = st.selectbox(
            "VS Curve",
            options=vs_options,
            index=_safe_index(vs_options, default_vs),
            key="rp_vs_col"
        )

    with c3:
        rho_col = st.selectbox(
            "Density Curve",
            options=rho_options,
            index=_safe_index(rho_options, default_rho),
            key="rp_rho_col"
        )

    with st.expander("Advanced / Optional Settings", expanded=False):
        c1, c2 = st.columns(2)

        with c1:
            depth_col = st.selectbox(
                "Depth Column",
                options=depth_options,
                index=_safe_index(depth_options, default_depth),
                key="rp_depth_col"
            )

            use_metric = st.checkbox(
                "Use metric assumption",
                value=st.session_state.get("rp_use_metric", True),
                key="rp_use_metric"
            )

        with c2:
            fillna_options = ["None", "Forward Fill", "Backward Fill", "Interpolate"]
            fillna_default = st.session_state.get("rp_fillna_method", "None")
            if fillna_default not in fillna_options:
                fillna_default = "None"

            fillna_method = st.selectbox(
                "Missing value handling",
                options=fillna_options,
                index=fillna_options.index(fillna_default),
                key="rp_fillna_method"
            )

            overwrite_existing = st.checkbox(
                "Overwrite existing output curves",
                value=st.session_state.get("rp_overwrite_existing", False),
                key="rp_overwrite_existing"
            )

    st.markdown("### Output Curves")

    valid_last_outputs = [c for c in last_outputs if c in ROCK_PHYSICS_OUTPUTS]
    if not valid_last_outputs:
        valid_last_outputs = ["AI", "SI", "VPVS", "PR", "MU_RHO", "LAMBDA_RHO"]

    selected_outputs = st.multiselect(
        "Choose rock physics attributes to generate",
        options=ROCK_PHYSICS_OUTPUTS,
        default=valid_last_outputs,
        key="rp_selected_outputs"
    )

    st.session_state["rp_selected_outputs_saved"] = selected_outputs

    c1, c2 = st.columns(2)

    with c1:
        run_clicked = st.button(
            "Generate Rock Physics Curves",
            use_container_width=True,
            key="rp_run_btn"
        )

    with c2:
        reset_clicked = st.button(
            "Reset Rock Physics Result",
            use_container_width=True,
            key="rp_reset_btn"
        )

    return {
        "vp_col": None if vp_col == "None" else vp_col,
        "vs_col": None if vs_col == "None" else vs_col,
        "rho_col": None if rho_col == "None" else rho_col,
        "depth_col": None if depth_col == "None" else depth_col,
        "use_metric": use_metric,
        "fillna_method": fillna_method,
        "overwrite_existing": overwrite_existing,
        "selected_outputs": selected_outputs,
        "run_clicked": run_clicked,
        "reset_clicked": reset_clicked,
    }