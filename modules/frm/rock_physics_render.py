import streamlit as st
import pandas as pd

from modules.rock_physics.rock_physics_ui import build_rock_physics_ui
from modules.rock_physics.rock_physics_calc import add_rock_physics_curves
from modules.rock_physics.rock_physics_display import (
    render_rock_physics_qc,
    render_rock_physics_display,
    render_rock_physics_crossplot,
    render_rock_physics_summary,
)

def _init_rock_physics_state(df):
    if "df_full" not in st.session_state or st.session_state["df_full"] is None:
        st.session_state["df_full"] = df.copy()

    if "rock_physics_base_df" not in st.session_state or st.session_state["rock_physics_base_df"] is None:
        st.session_state["rock_physics_base_df"] = df.copy()

    if "rock_physics_result_df" not in st.session_state:
        st.session_state["rock_physics_result_df"] = None

    if "rock_physics_generated_cols" not in st.session_state:
        st.session_state["rock_physics_generated_cols"] = []

    if "rock_physics_last_inputs" not in st.session_state:
        st.session_state["rock_physics_last_inputs"] = {
            "vp_col": None,
            "vs_col": None,
            "rho_col": None,
            "depth_col": None,
        }

    if "rp_selected_outputs_saved" not in st.session_state:
        st.session_state["rp_selected_outputs_saved"] = ["AI", "SI", "VPVS", "PR", "MU_RHO", "LAMBDA_RHO"]

def _get_master_df(fallback_df=None):
    rp_df = st.session_state.get("rock_physics_result_df", None)
    if rp_df is not None and not rp_df.empty:
        return rp_df.loc[:, ~rp_df.columns.duplicated()].copy()

    df_master = st.session_state.get("df_full", None)
    if df_master is not None and not df_master.empty:
        return df_master.loc[:, ~df_master.columns.duplicated()].copy()

    if fallback_df is not None and not fallback_df.empty:
        return fallback_df.loc[:, ~fallback_df.columns.duplicated()].copy()

    return pd.DataFrame()


def render_rock_physics_tab(df):
    _init_rock_physics_state(df)

    active_df = _get_master_df(df)
    if active_df.empty:
        st.info("No dataframe available.")
        return pd.DataFrame()

    subtab_calc, subtab_display, subtab_crossplot = st.tabs([
        "🧮 Calculation",
        "📈 Display",
        "🔵 Crossplot",
    ])

    with subtab_calc:
        ui_values = build_rock_physics_ui(active_df)
        if ui_values is None:
            return active_df

        st.session_state["rock_physics_last_inputs"] = {
            "vp_col": ui_values["vp_col"],
            "vs_col": ui_values["vs_col"],
            "rho_col": ui_values["rho_col"],
            "depth_col": ui_values["depth_col"],
        }

        render_rock_physics_qc(
            active_df,
            vp_col=ui_values["vp_col"],
            vs_col=ui_values["vs_col"],
            rho_col=ui_values["rho_col"]
        )

        if ui_values["reset_clicked"]:
            reset_df = st.session_state.get("rock_physics_base_df", active_df).copy()
            reset_df = reset_df.loc[:, ~reset_df.columns.duplicated()].copy()

            st.session_state["df_full"] = reset_df
            st.session_state["well_df"] = reset_df
            st.session_state["rock_physics_result_df"] = None
            st.session_state["rock_physics_generated_cols"] = []

            st.success("Rock physics results have been reset.")
            st.dataframe(reset_df, use_container_width=True)
            return reset_df

        if ui_values["run_clicked"]:
            if not ui_values["vp_col"] or not ui_values["vs_col"] or not ui_values["rho_col"]:
                st.error("Please select VP, VS, and Density curves first.")
                return active_df

            if not ui_values["selected_outputs"]:
                st.error("Please select at least one output curve.")
                return active_df

            try:
                updated_df, generated_cols = add_rock_physics_curves(
                    df=active_df.copy(),
                    vp_col=ui_values["vp_col"],
                    vs_col=ui_values["vs_col"],
                    rho_col=ui_values["rho_col"],
                    selected_outputs=ui_values["selected_outputs"],
                    fillna_method=ui_values["fillna_method"],
                    overwrite_existing=ui_values["overwrite_existing"],
                )

                updated_df = updated_df.loc[:, ~updated_df.columns.duplicated()].copy()

                st.session_state["df_full"] = updated_df
                st.session_state["well_df"] = updated_df
                st.session_state["rock_physics_result_df"] = updated_df.copy()

                existing_generated = st.session_state.get("rock_physics_generated_cols", [])
                merged_generated = list(dict.fromkeys(existing_generated + generated_cols))
                st.session_state["rock_physics_generated_cols"] = merged_generated

                st.session_state["rock_physics_last_inputs"] = {
                    "vp_col": ui_values["vp_col"],
                    "vs_col": ui_values["vs_col"],
                    "rho_col": ui_values["rho_col"],
                    "depth_col": ui_values["depth_col"],
                }
                st.session_state["rp_selected_outputs_saved"] = ui_values["selected_outputs"]

                active_df = updated_df
                st.success(f"Generated curves: {', '.join(generated_cols)}")

            except Exception as e:
                st.error(f"Rock physics calculation failed: {e}")
                return active_df

        latest_df = _get_master_df(active_df)

        st.markdown("### Preview Dataset")
        st.dataframe(latest_df, use_container_width=True)

        render_rock_physics_summary(latest_df)

    with subtab_display:
        latest_df = _get_master_df(active_df)
        render_rock_physics_display(latest_df)

    with subtab_crossplot:
        latest_df = _get_master_df(active_df)
        render_rock_physics_crossplot(latest_df)

    return _get_master_df(active_df)