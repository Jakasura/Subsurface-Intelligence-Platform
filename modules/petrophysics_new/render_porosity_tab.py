import streamlit as st
import pandas as pd
import numpy as np
import modules.petrophysics_new.core_petrophysics as petro
from modules.petrophysics_new.helpers import _display_plot, _display_table_new

from .debug.debug_porosity_tab import debug_porosity_tab

from modules.petrophysics_new.unit_handler import (
    normalize_unit,
    convert_rhob,
    convert_dt,
    convert_porosity,
    validate_porosity_range,
    validate_dt_range,
    validate_rhob_range,
    validate_vsh_range,
)

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_masked_df,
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
    df = get_masked_df()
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
    curve_unit_map = get_meta("curve_unit_map", {})
    col1, col2, col3 = st.columns([1,2,1])

    rhob_candidates = [
        c for c in options
        if any(k in c.upper() for k in ["RHOB", "Den", "Density"])
    ]

    dt_candidates = [
        c for c in options
        if any(k in c.upper() for k in ["Sonic", "DT", "DTCO"])
    ]

    phi_candidates = [
        c for c in options
        if any(k in c.upper() for k in ["NPHI", "TNPH"])
    ]

    phid_candidates = [
        c for c in options
        if any(k in c.upper() for k in ["PHID", "PHI_D", "DPHI", "DPHZ"])
    ]

    default_rhob = rhob_candidates[0] if rhob_candidates else options[1]
    default_dt = dt_candidates[0] if dt_candidates else options[1]
    default_phi = phi_candidates[0] if phi_candidates else options[1]
    default_phid = phid_candidates[0] if phid_candidates else options[1]

    if phi_candidates:
        default_phi = phi_candidates[0]
        default_phi_index = options.index(default_phi)
    else:
        default_phi = None
        default_phi_index = 0

        st.warning(
            "⚠️ No neutron porosity curve detected automatically.\n"
            "Please select NPHI/TNPH curve manually."
        )

    # ===============================
    # INPUT + CALCULATION
    # ===============================
    with col1:
        if "phi_calculated" not in st.session_state:
            st.session_state["phi_calculated"] = False
        # ---------------- Density ----------------
        if por_method == "Density Porosity":
            rhob_col = st.selectbox("RHOB:", options, index=options.index(default_rhob), key="por_rhob")

            default_rhob_unit = normalize_unit(
                curve_unit_map.get(rhob_col.upper(), "g/cc")
            )

            rhob_unit_options = ["g/cc", "kg/m3"]

            rhob_unit = st.selectbox(
                "RHOB Unit",
                rhob_unit_options,
                index=rhob_unit_options.index(default_rhob_unit)
                if default_rhob_unit in rhob_unit_options else 0,
                key="rhob_unit"
            )

            rho_matrix = st.number_input("Matrix Density", value=2.65, key="rho_matrix")
            rho_fluid = st.number_input("Fluid Density", value=1.0, key="rho_fluid")

            phi_output_unit = st.selectbox(
                "Output Porosity Unit",
                ["v/v", "%"],
                key="phi_output_density"
            )

            validate_rhob_range(
                df[rhob_col].values,
                rhob_unit,
                curve_name=rhob_col
            )

            rhob_std = convert_rhob(
                df[rhob_col].values,
                from_unit=rhob_unit,
                to_unit="g/cc"
            )

            if st.button("Calculate Density Porosity"):
                phi = petro.calculate_porosity_density(
                    rhob_std,
                    rho_matrix,
                    rho_fluid
                )

                phi = np.asarray(phi, dtype=float)

                finite_phi = phi[np.isfinite(phi)]
                qc_min = np.nanmin(finite_phi) if finite_phi.size else None
                qc_max = np.nanmax(finite_phi) if finite_phi.size else None

                # OUTPUT LAST
                phi_out = convert_porosity(phi, "v/v", phi_output_unit)

                col_name = "PHI_D"

                actual_col = add_column(
                    col_name,
                    phi_out,
                    source="petrophysics_porosity",
                    overwrite=True,
                    unit=phi_output_unit,
                    metadata={
                        "curve_family": "POROSITY",
                        "curve_type": "PHID",
                        "petrophysical_domain": "Reservoir Characterization",

                        "calculation_method": "Density Porosity",

                        "equation": "PHID=(RHOma-RHOB)/(RHOma-RHOf)",

                        "input_curves": {
                            "rhob": rhob_col,
                        },

                        "input_units": {
                            "rhob_original": rhob_unit,
                        },

                        "internal_units": {
                            "rhob": "g/cc",
                        },

                        "parameters": {
                            "rho_matrix": rho_matrix,
                            "rho_fluid": rho_fluid,
                        },

                        "output_unit": phi_output_unit,

                        "valid_range": [0, 1],

                        "generated_by": "petrophysics_porosity",

                        "qc": {
                            "nan_count": int(np.isnan(phi).sum()),
                            "min": qc_min,
                            "max": qc_max,
                        }
                    }
                )

                set_result("petrophysics", "last_phi", {
                    "method": por_method,
                    "col": actual_col
                })
                st.session_state["phi"] = phi_out
                phi = np.asarray(phi, dtype=float)
                st.session_state["active_method"] = "Density Porosity"
                st.session_state["active_input"] = [rhob_col]
                st.session_state["active_output"] = "PHI_D"
                st.session_state["phi_calculated"] = True
                st.success(f"✅ {actual_col} calculated!")

        # ---------------- Sonic ----------------
        elif por_method == "Sonic Porosity (Wyllie)":
            dt_col = st.selectbox("DT:", options, index=options.index(default_dt), key="por_dt")

            default_dt_unit = normalize_unit(
                curve_unit_map.get(dt_col.upper(), "us/ft")
            )

            dt_unit_options = ["us/ft", "us/m", "ms/m", "ft/us", "s/m"]

            dt_unit = st.selectbox(
                "DT Unit",
                dt_unit_options,
                index=dt_unit_options.index(default_dt_unit)
                if default_dt_unit in dt_unit_options else 0,
                key="dt_unit"
            )

            dt_matrix = st.number_input("DT_matrix", value=55.5, key="dt_matrix")
            dt_fluid = st.number_input("DT_fluid", value=189.0, key="dt_fluid")

            phi_output_unit = st.selectbox(
                "Output Porosity Unit",
                ["v/v", "%"],
                key="phi_output_sonic"
            )

            validate_dt_range(
                df[dt_col].values,
                dt_unit,
                curve_name=dt_col
            )

            dt_std = convert_dt(
                df[dt_col].values,
                from_unit=dt_unit,
                to_unit="us/ft"
            )

            if st.button("Calculate Sonic Porosity"):
                phi = petro.calculate_porosity_sonic(
                    dt_std,
                    dt_matrix,
                    dt_fluid
                )

                phi = np.asarray(phi, dtype=float)

                finite_phi = phi[np.isfinite(phi)]
                qc_min = np.nanmin(finite_phi) if finite_phi.size else None
                qc_max = np.nanmax(finite_phi) if finite_phi.size else None

                # OUTPUT LAST
                phi_out = convert_porosity(phi, "v/v", phi_output_unit)

                actual_col = add_column(
                    "PHI_S",
                    phi_out,
                    source="petrophysics_porosity",
                    overwrite=True,
                    unit=phi_output_unit,
                    metadata={
                        "curve_family": "POROSITY",
                        "curve_type": "PHIS",
                        "petrophysical_domain": "Reservoir Characterization",

                        "calculation_method": "Wyllie Time Average",

                        "equation": "PHIS=(DTlog-DTma)/(DTf-DTma)",

                        "input_curves": {
                            "dt": dt_col,
                        },

                        "input_units": {
                            "dt_original": dt_unit,
                        },

                        "internal_units": {
                            "dt": "us/ft",
                        },

                        "parameters": {
                            "dt_matrix": dt_matrix,
                            "dt_fluid": dt_fluid,
                        },

                        "output_unit": phi_output_unit,

                        "valid_range": [0, 1],

                        "generated_by": "petrophysics_porosity",

                        "qc": {
                            "nan_count": int(np.isnan(phi).sum()),
                            "min": qc_min,
                            "max": qc_max,
                        }
                    }
                )

                set_result("petrophysics", "last_phi", {
                    "method": por_method,
                    "col": actual_col
                })
                st.session_state["phi"] = phi_out
                st.session_state["active_method"] = "Sonic Porosity (Wyllie)"
                st.session_state["active_input"] = [dt_col]
                st.session_state["active_output"] = "PHI_S"
                phi = np.asarray(phi, dtype=float)
                st.session_state["phi_calculated"] = True
                st.success(f"✅ {actual_col} calculated!")

        # ---------------- Neutron-Density ----------------
        elif por_method == "Neutron-Density":

            nphi_col = st.selectbox("Select Neutron Porosity (NPHI) curve:", options, index=options.index(default_phi), key="por_nphi")
            # =========================================
            # VALIDATION
            # =========================================
            if not any(k in str(nphi_col).upper() for k in ["NPHI", "TNPH"]):
                st.warning(
                    "⚠️ Selected curve may not be a neutron porosity curve."
                )
            default_nphi_unit = normalize_unit(
                curve_unit_map.get(nphi_col.upper(), "v/v")
            )

            nphi_unit = st.selectbox(
                "NPHI Unit",
                ["v/v", "%", "pu", "fraction", "unitless"],

                index=0 if default_nphi_unit == "v/v" else 1,
                key="nphi_unit"
            )

            phid_col = st.selectbox("Select Density Porosity (PHID / PHI_D):", options, index=options.index(default_phid), key="por_phid")

            phi_output_unit = st.selectbox(
                "Output Porosity Unit",
                ["v/v", "%"],
                key="phi_output_neutron"
            )

            phid_unit = normalize_unit(
                curve_unit_map.get(phid_col.upper(), "v/v")
            )

            validate_porosity_range(
                df[nphi_col].values,
                nphi_unit,
                curve_name=nphi_col
            )

            validate_porosity_range(
                df[phid_col].values,
                phid_unit,
                curve_name=phid_col
            )

            nphi_std = convert_porosity(
                df[nphi_col].values,
                from_unit=nphi_unit,
                to_unit="v/v"
            )

            phid_std = convert_porosity(
                df[phid_col].values,
                from_unit=phid_unit,
                to_unit="v/v"
            )

            if st.button("Calculate Neutron-Density"):

                phi = petro.calculate_porosity_neutron_density(
                    nphi_std,
                    phid_std
                )

                phi = np.asarray(phi, dtype=float)

                finite_phi = phi[np.isfinite(phi)]
                qc_min = np.nanmin(finite_phi) if finite_phi.size else None
                qc_max = np.nanmax(finite_phi) if finite_phi.size else None

                # OUTPUT LAST
                phi_out = convert_porosity(phi, "v/v", phi_output_unit)

                actual_col = add_column(
                    "PHI_ND",
                    phi_out,
                    source="petrophysics_porosity",
                    overwrite=True,
                    unit=phi_output_unit,
                    metadata={
                        "curve_family": "POROSITY",
                        "curve_type": "PHIND",
                        "petrophysical_domain": "Reservoir Characterization",

                        "calculation_method": "Neutron Density Average",

                        "equation": "PHIND=(NPHI+PHID)/2",

                        "input_curves": {
                            "nphi": nphi_col,
                            "phid": phid_col,
                        },

                        "input_units": {
                            "nphi_original": nphi_unit,
                            "phid_original": phid_unit,
                        },

                        "internal_units": {
                            "nphi": "v/v",
                            "phid": "v/v",
                        },

                        "output_unit": phi_output_unit,

                        "valid_range": [0, 1],

                        "generated_by": "petrophysics_porosity",

                        "qc": {
                            "nan_count": int(np.isnan(phi).sum()),
                            "min": qc_min,
                            "max": qc_max,
                        }
                    }
                )

                st.session_state["phi"] = phi_out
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

            phi_unit = normalize_unit(
                curve_unit_map.get(phi_col.upper(), "v/v")
            )

            validate_porosity_range(
                df[phi_col].values,
                phi_unit,
                curve_name=phi_col
            )

            phi_std = convert_porosity(
                df[phi_col].values,
                from_unit=phi_unit,
                to_unit="v/v"
            )

            vsh_col = st.selectbox("VShale:", options, key="por_vsh")

            phi_shale = st.number_input("Shale Porosity", value=0.1, key="phi_sh")

            phi_output_unit = st.selectbox(
                "Output Porosity Unit",
                ["v/v", "%"],
                key="phi_output_effective"
            )

            validate_porosity_range(
                df[phi_col].values,
                phi_unit,
                curve_name=phi_col
            )

            vsh_unit = normalize_unit(
                curve_unit_map.get(vsh_col.upper(), "v/v")
            )

            validate_vsh_range(
                df[vsh_col].values,
                vsh_unit,
                curve_name=vsh_col
            )

            vsh_std = convert_porosity(
                df[vsh_col].values,
                from_unit=vsh_unit,
                to_unit="v/v"
            )

            if st.button("Calculate Effective Porosity"):

                phi = petro.calculate_effective_porosity(
                    phi_std,
                    vsh_std,
                    phi_shale
                )

                phi = np.asarray(phi, dtype=float)

                finite_phi = phi[np.isfinite(phi)]
                qc_min = np.nanmin(finite_phi) if finite_phi.size else None
                qc_max = np.nanmax(finite_phi) if finite_phi.size else None

                # OUTPUT LAST
                phi_out = convert_porosity(phi, "v/v", phi_output_unit)

                actual_col = add_column(
                    "PHI_E",
                    phi_out,
                    source="petrophysics_porosity",
                    overwrite=True,
                    unit=phi_output_unit,
                    metadata={
                        "curve_family": "POROSITY",
                        "curve_type": "PHIE",
                        "petrophysical_domain": "Reservoir Characterization",

                        "calculation_method": "Effective Porosity",

                        "equation": "PHIE=PHIT-(VSH*PHISH)",

                        "input_curves": {
                            "phi_total": phi_col,
                            "vsh": vsh_col,
                        },

                        "parameters": {
                            "phi_shale": phi_shale,
                        },

                        "output_unit": phi_output_unit,

                        "valid_range": [0, 1],

                        "generated_by": "petrophysics_porosity",

                        "qc": {
                            "nan_count": int(np.isnan(phi).sum()),
                            "min": qc_min,
                            "max": qc_max,
                        }
                    }
                )

                st.session_state["phi"] = phi_out
                st.session_state["active_method"] = "Effective Porosity"
                st.session_state["active_input"] = [phi_col, vsh_col]
                st.session_state["active_output"] = "PHI_E"
                phi = np.asarray(phi, dtype=float)
                st.session_state["phi_calculated"] = True
                st.success(f"✅ {actual_col} calculated!")

        if depth_col in df.columns:

            depth = df[depth_col].values

        elif (
            df.index.name
            and df.index.name.upper() == depth_col.upper()
        ):

            depth = df.index.values

        else:

            raise KeyError(
                f"Depth column '{depth_col}' not found"
            )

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
    df = get_masked_df()

    # ===============================
    # PLOT
    # ===============================
    with col2:
        st.subheader("📈 Log Display")

        if not st.session_state.get("phi_calculated", False):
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