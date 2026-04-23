import streamlit as st
import pandas as pd
import numpy as np
import modules.petrophysics_new.core_petrophysics as petro
from modules.petrophysics_new.helpers import _display_plot, _display_table_new

from .debug.debug_porosity_tab import debug_porosity_tab

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_df,
    add_column,
    set_result,
    get_meta,
    get_grouped_curve_options,
)


def render_porosity_tab():
    st.subheader("Porosity")

    # ===============================
    # GET DATA FROM STATE
    # ===============================
    df = get_df()
    depth_col = get_meta("depth_column", "DEPT")

    if df.empty:
        st.warning("No data available.")
        return
    phi = None
    options = get_grouped_curve_options()
    # curve_list = get_curve_list()

    por_method = st.selectbox(
        "Select Porosity Method:",
        [
            "Density Porosity",
            "Sonic Porosity (Wyllie)",
            "Neutron-Density",
            "Effective Porosity"
        ],
        key="por_method"
    )

    col1, col2, col3 = st.columns([1,2,1])

    # ===============================
    # INPUT + CALCULATION
    # ===============================
    with col1:
        if "phi_calculated" not in st.session_state:
            st.session_state["phi_calculated"] = False
        # ---------------- Density ----------------
        if por_method == "Density Porosity":
            rhob_col = st.selectbox("RHOB:", options, key="por_rhob")

            rho_matrix = st.number_input("Matrix Density", value=2.65, key="rho_matrix")
            rho_fluid = st.number_input("Fluid Density", value=1.0, key="rho_fluid")

            if st.button("Calculate Density Porosity"):

                phi = petro.calculate_porosity_density(df[rhob_col].values, rho_matrix, rho_fluid)

                col_name = "PHI_D"

                actual_col = add_column(
                    col_name,
                    phi,
                    source="petrophysics_porosity",
                    overwrite=True,
                    unit = "unitless"
                )

                set_result("petrophysics", "last_phi", {
                    "method": por_method,
                    "col": actual_col
                })
                st.session_state["phi"] = phi
                if phi is None:
                    st.warning("No porosity computed yet.")
                    return

                phi = np.asarray(phi, dtype=float)
                st.session_state["active_method"] = "Density Porosity"
                st.session_state["active_input"] = [rhob_col]
                st.session_state["active_output"] = "PHI_D"
                st.session_state["phi_calculated"] = True
                st.success(f"✅ {actual_col} calculated!")

        # ---------------- Sonic ----------------
        elif por_method == "Sonic Porosity (Wyllie)":
            dt_col = st.selectbox("DT:", options, key="por_dt")

            dt_matrix = st.number_input("DT_matrix", value=55.5, key="dt_matrix")
            dt_fluid = st.number_input("DT_fluid", value=189.0, key="dt_fluid")

            if st.button("Calculate Sonic Porosity"):

                phi = petro.calculate_porosity_sonic(df[dt_col].values, dt_matrix, dt_fluid)

                actual_col = add_column(
                    "PHI_S",
                    phi,
                    source="petrophysics_porosity",
                    overwrite=True,
                    unit = "unitless"
                )

                set_result("petrophysics", "last_phi", {
                    "method": por_method,
                    "col": actual_col
                })
                st.session_state["phi"] = phi
                if phi is None:
                    st.warning("No porosity computed yet.")
                    return
                st.session_state["active_method"] = "Sonic Porosity (Wyllie)"
                st.session_state["active_input"] = [dt_col]
                st.session_state["active_output"] = "PHI_S"
                phi = np.asarray(phi, dtype=float)
                st.session_state["phi_calculated"] = True
                st.success(f"✅ {actual_col} calculated!")

        # ---------------- Neutron-Density ----------------
        elif por_method == "Neutron-Density":

            nphi_col = st.selectbox("Select Neutron Porosity (NPHI) curve:", options, key="por_nphi")
            phid_candidates = [c for c in options if "PHI_D" in c]

            phid_col = st.selectbox("Select Density Porosity (PHID / PHI_D):", options, key="por_phid")

            if st.button("Calculate Neutron-Density"):

                phi = petro.calculate_porosity_neutron_density(
                    df[nphi_col].values, df[phid_col].values
                )

                actual_col = add_column(
                    "PHI_ND",
                    phi,
                    source="petrophysics_porosity",
                    overwrite=True,
                    unit = "unitless"
                )
                st.session_state["phi"] = phi
                if phi is None:
                    st.warning("No porosity computed yet.")
                    return
                st.session_state["active_method"] = "Neutron-Density"
                st.session_state["active_input"] = [nphi_col, phid_col]
                st.session_state["active_output"] = "PHI_ND"
                phi = np.asarray(phi, dtype=float)
                st.session_state["phi_calculated"] = True
                st.success(f"✅ {actual_col} calculated!")

        # ---------------- Effective ----------------
        elif por_method == "Effective Porosity":

            phi_cols = [c for c in df.columns if c.startswith("PHI_")]
            vsh_cols = [c for c in df.columns if c.startswith("VShale_")]

            if not phi_cols:
                st.warning("No porosity available yet.")
                return

            if not vsh_cols:
                st.warning("No VShale available yet.")
                return

            phi_col = st.selectbox("Total Porosity:", options, key="por_phi_total")
            vsh_col = st.selectbox("VShale:", options, key="por_vsh")

            phi_shale = st.number_input("Shale Porosity", value=0.1, key="phi_sh")

            if st.button("Calculate Effective Porosity"):

                phi = petro.calculate_effective_porosity(
                    df[phi_col].values, df[vsh_col].values, phi_shale
                )

                actual_col = add_column(
                    "PHI_E",
                    phi,
                    source="petrophysics_porosity",
                    overwrite=True,
                    unit = "unitless"
                )
                st.session_state["phi"] = phi
                if phi is None:
                    st.warning("No porosity computed yet.")
                    return
                st.session_state["active_method"] = "Effective Porosity"
                st.session_state["active_input"] = [phi_col, vsh_col]
                st.session_state["active_output"] = "PHI_E"
                phi = np.asarray(phi, dtype=float)
                st.session_state["phi_calculated"] = True
                st.success(f"✅ {actual_col} calculated!")

        depth = df[depth_col].values

        if phi is None:
            st.warning("PHI not available")
        else:
            phi = np.asarray(phi).reshape(-1)

            if len(phi) != len(depth):
                st.error(f"Mismatch depth vs phi: {len(depth)} vs {len(phi)}")
            else:
                debug_porosity_tab(
                    depth=depth,
                    phi=phi,
                    rhob=st.session_state.get("rhob"),
                    dt=st.session_state.get("dt"),
                    nphi=st.session_state.get("nphi"),
                    vsh=st.session_state.get("vsh"),
                )

    # ===============================
    # RELOAD DF (IMPORTANT)
    # ===============================
    df = get_df()

    # ===============================
    # PLOT
    # ===============================
    with col2:
        st.subheader("📈 Log Display")

        if not st.session_state["phi_calculated"]:
            st.info("Calculate Porosity first.")
        else:
            phi_cols = [c for c in df.columns if c.startswith("PHI_")]

            _display_plot(df, {"Porosity": phi_cols}, title="Porosity Analysis")
            
    # ===============================
    # TABLE
    # ===============================
    with col3:
        st.subheader("📊 Table Preview")

        if not st.session_state.get("phi_calculated", False):
            st.info("Calculate Porosity first.")
        else:
            active_input = st.session_state.get("active_input", [])
            active_output = st.session_state.get("active_output", None)

            display_cols = [depth_col]

            # input curves (only selected)
            display_cols += active_input

            # output curve
            if active_output:
                display_cols.append(active_output)

            display_cols = list(dict.fromkeys(display_cols))

            _display_table_new(df, display_cols)