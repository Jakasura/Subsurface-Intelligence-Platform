import streamlit as st
import pandas as pd
import numpy as np

# ======================================
# Facies & Fluid Indicator
# ======================================
def render_facies_fluid_ui(df):
    st.markdown("### Facies & Fluid Indicator Settings")

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if not numeric_cols:
        st.warning("No numeric columns available for Facies/Fluid calculation.")
        return None

    # Pilih kurva VP, VS, RHO
    vp_col = st.selectbox("VP Curve", ["None"] + numeric_cols, key="facies_vp_col")
    vs_col = st.selectbox("VS Curve", ["None"] + numeric_cols, key="facies_vs_col")
    rho_col = st.selectbox("Density Curve", ["None"] + numeric_cols, key="facies_rho_col")

    # Pilih metode
    method = st.radio("Method", ["Rule-Based VP/VS", "AI/SI Ratio"], key="facies_method")

    run_clicked = st.button("Generate Facies / Fluid", key="facies_run_btn")
    reset_clicked = st.button("Reset Facies / Fluid", key="facies_reset_btn")

    return {
        "vp_col": None if vp_col == "None" else vp_col,
        "vs_col": None if vs_col == "None" else vs_col,
        "rho_col": None if rho_col == "None" else rho_col,
        "method": method,
        "run_clicked": run_clicked,
        "reset_clicked": reset_clicked
    }

def compute_facies_fluid(df, vp_col, vs_col, rho_col, method="Rule-Based VP/VS"):
    out = df.copy()
    vp = pd.to_numeric(out[vp_col], errors="coerce")
    vs = pd.to_numeric(out[vs_col], errors="coerce")
    rho = pd.to_numeric(out[rho_col], errors="coerce")

    # Rule-Based Facies
    facies = pd.Series(index=df.index, dtype="object")
    fluid = pd.Series(index=df.index, dtype="object")

    if method == "Rule-Based VP/VS":
        ratio = vp / vs
        facies[ratio < 1.7] = "Shale"
        facies[(ratio >= 1.7) & (ratio < 2.0)] = "Mixed"
        facies[ratio >= 2.0] = "Sand"
        # Simple fluid based on density
        fluid[rho < 2.3] = "Gas"
        fluid[(rho >= 2.3) & (rho < 2.5)] = "Oil"
        fluid[rho >= 2.5] = "Brine"
    else:  # AI/SI method
        ai = vp * rho
        si = vs * rho
        facies[ai / si < 1.8] = "Shale"
        facies[(ai / si >= 1.8) & (ai / si < 2.2)] = "Mixed"
        facies[ai / si >= 2.2] = "Sand"
        fluid[ai / si < 1.8] = "Gas"
        fluid[(ai / si >= 1.8) & (ai / si < 2.2)] = "Oil"
        fluid[ai / si >= 2.2] = "Brine"

    out["Facies"] = facies
    out["Fluid"] = fluid
    return out, ["Facies", "Fluid"]

def render_facies_fluid_tab(df):
    ui = render_facies_fluid_ui(df)
    if ui is None:
        return df

    if ui["reset_clicked"]:
        st.success("Facies & Fluid reset.")
        return df.drop(columns=[c for c in ["Facies", "Fluid"] if c in df.columns])

    if ui["run_clicked"]:
        if not ui["vp_col"] or not ui["vs_col"] or not ui["rho_col"]:
            st.error("Please select VP, VS, and Density curves first.")
            return df
        df_out, new_cols = compute_facies_fluid(df, ui["vp_col"], ui["vs_col"], ui["rho_col"], ui["method"])
        st.success(f"Generated columns: {', '.join(new_cols)}")
        st.dataframe(df_out[new_cols].head(20), use_container_width=True)
        return df_out

    return df

# ======================================
# Multi-Well Batch Processing
# ======================================
def render_multiwell_batch_ui(well_dfs):
    st.markdown("### Multi-Well Batch Processing")
    st.info("Select wells to run FRM calculations in batch")

    well_names = list(well_dfs.keys())
    selected_wells = st.multiselect("Select wells", well_names, default=well_names)

    run_batch = st.button("Run Batch FRM", key="multiwell_run_btn")
    reset_batch = st.button("Reset Batch FRM", key="multiwell_reset_btn")

    return {
        "selected_wells": selected_wells,
        "run_batch": run_batch,
        "reset_batch": reset_batch
    }

def compute_multiwell_batch(well_dfs, selected_wells, vp_col, vs_col, rho_col, selected_outputs):
    out_dfs = {}
    for well in selected_wells:
        df = well_dfs[well].copy()
        df_out, gen_cols = add_rock_physics_curves(
            df=df,
            vp_col=vp_col,
            vs_col=vs_col,
            rho_col=rho_col,
            selected_outputs=selected_outputs,
            overwrite_existing=True
        )
        out_dfs[well] = df_out
    return out_dfs

def render_multiwell_batch_tab(well_dfs, vp_col, vs_col, rho_col, selected_outputs):
    ui = render_multiwell_batch_ui(well_dfs)

    if ui["reset_batch"]:
        st.success("Batch FRM reset for selected wells.")
        return well_dfs

    if ui["run_batch"]:
        if not vp_col or not vs_col or not rho_col:
            st.error("Please provide VP, VS, RHO columns for batch processing.")
            return well_dfs

        out_dfs = compute_multiwell_batch(well_dfs, ui["selected_wells"], vp_col, vs_col, rho_col, selected_outputs)
        st.success(f"Batch FRM completed for wells: {', '.join(ui['selected_wells'])}")
        for well, df_out in out_dfs.items():
            st.markdown(f"**Well: {well}**")
            st.dataframe(df_out.head(10), use_container_width=True)
        return out_dfs

    return well_dfs