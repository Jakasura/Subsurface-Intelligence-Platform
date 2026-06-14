import re
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

import modules.petrophysics as petro
from utils.plot_petrophysics import create_log_plot

from utils.state_manager import (
    init_state,
    get_masked_df,
    has_las_data,
    add_column,
    merge_df,
    set_result,
    get_result,
    get_meta,
)


# ===============================
# HELPERS
# ===============================
def _get_working_df() -> pd.DataFrame:
    df = get_masked_df(copy=True)
    if df is None:
        return pd.DataFrame()
    if isinstance(df, pd.DataFrame):
        return df.copy()
    return pd.DataFrame()


def _deduplicate_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame() if df is None else df
    return df.loc[:, ~df.columns.duplicated()].copy()


def _depth_col(df: pd.DataFrame) -> str:
    depth = get_meta("depth_column", "DEPT")
    if depth in df.columns:
        return depth
    if "DEPT" in df.columns:
        return "DEPT"
    if len(df.columns) > 0:
        return df.columns[0]
    return "DEPT"


def _save_column(col_name: str, values, source: str, overwrite: bool = True) -> tuple[str, pd.DataFrame]:
    """
    Save a single calculated column into centralized state manager.
    Returns:
        actual column name in master dataframe,
        latest dataframe after save
    """
    actual_col = add_column(
        col_name=col_name,
        data=values,
        source=source,
        overwrite=overwrite,
        skip_identical=False,
    )
    df_latest = _get_working_df()
    return actual_col, _deduplicate_df(df_latest)


def _save_dataframe(df: pd.DataFrame, source: str, overwrite: bool = True) -> pd.DataFrame:
    """
    Save/merge dataframe into centralized state manager.
    """
    df = _deduplicate_df(df)
    merge_df(
        df_new=df,
        source=source,
        overwrite=overwrite,
        skip_identical=False,
    )
    df_latest = _get_working_df()
    return _deduplicate_df(df_latest)


def _curve_options(df: pd.DataFrame):
    if df is None or df.empty:
        return []
    return df.columns.tolist()


def _safe_selectbox(label, options, key=None, index=0):
    options = options or []
    if not options:
        st.info(f"No options to select for **{label}**.")
        return None
    index = min(index, len(options) - 1)
    return st.selectbox(label, options, index=index, key=key)


def _filter_cols(df: pd.DataFrame, startswith=None, contains=None):
    cols = _curve_options(df)
    out = cols
    if startswith is not None:
        if isinstance(startswith, str):
            startswith = [startswith]
        out = [c for c in out if any(c.upper().startswith(s.upper()) for s in startswith)]
    if contains is not None:
        if isinstance(contains, str):
            contains = [contains]
        out = [c for c in out if any(s.upper() in c.upper() for s in contains)]
    return out


def _display_table(df: pd.DataFrame, cols):
    if df is None or df.empty:
        st.info("No data available.")
        return
    cols = [c for c in cols if c in df.columns]
    cols = list(dict.fromkeys(cols))
    if not cols:
        st.info("No columns available to display.")
        return
    st.dataframe(df[cols], use_container_width=True)


def _display_plot(df: pd.DataFrame, track_map: dict, title: str):
    if df is None or df.empty:
        st.info("No data available for plotting.")
        return

    clean_track_map = {}
    for track, cols in track_map.items():
        valid_cols = [c for c in cols if c in df.columns]
        if valid_cols:
            clean_track_map[track] = valid_cols

    if not clean_track_map:
        st.info("No valid curves available for plotting.")
        return

    fig = create_log_plot(df, clean_track_map, title=title)
    st.plotly_chart(fig, use_container_width=True)


def _extract_variables(expr):
    return set(re.findall(r"[A-Za-z_]\w*", expr))


def _is_numpy_function_name(name: str) -> bool:
    return name in {
        "np", "log", "log10", "exp", "sqrt", "abs",
        "sin", "cos", "tan", "maximum", "minimum"
    }


# ===============================
# PETROPHYSICS CALCULATIONS
# ===============================
def run_petrophysics_calc():
    init_state()

    st.subheader("Petrophysics Calculation")

    if not has_las_data():
        st.info("⬅️ Upload LAS file first to enable Petrophysics calculations.")
        return

    df = _deduplicate_df(_get_working_df())

    if df.empty:
        st.info("LAS data is not available in state manager.")
        return

    depth_col = _depth_col(df)

    calc_type = st.selectbox(
        "Select Calculation Type:",
        [
            "Shale Volume",
            "Porosity",
            "Water Saturation",
            "Permeability",
            "Complete Calculations",
        ],
    )

    # -------------------------------
    # SHALE VOLUME
    # -------------------------------
    if calc_type in ["Shale Volume", "Complete Calculations"]:
        st.markdown("<h3>Shale Volume Calculation</h3>", unsafe_allow_html=True)

        vsh_method = st.selectbox(
            "Select Vshale Method",
            ["Linear", "Larionov (Tertiary)", "Larionov (Older Rocks)", "Clavier", "Steiber"],
            key="vsh_method",
        )

        col1, col2, col3 = st.columns([1, 2, 1])

        df = _deduplicate_df(_get_working_df())
        curve_list = _curve_options(df)

        with col1:
            default_gr_idx = 0
            gr_candidates = [c for c in curve_list if "GR" in c.upper()]
            if gr_candidates and gr_candidates[0] in curve_list:
                default_gr_idx = curve_list.index(gr_candidates[0])

            gr_col = _safe_selectbox("Select Gamma Ray (GR) curve:", curve_list, key="gr_curve", index=default_gr_idx)

            if gr_col is not None:
                gr_series = pd.to_numeric(df[gr_col], errors="coerce")
                gr_min = st.number_input(
                    "GR Clean (GR_min)",
                    value=float(gr_series.quantile(0.05)) if gr_series.notna().any() else 0.0,
                    format="%.2f",
                    key="gr_min",
                )
                gr_max = st.number_input(
                    "GR Shale (GR_max)",
                    value=float(gr_series.quantile(0.95)) if gr_series.notna().any() else 150.0,
                    format="%.2f",
                    key="gr_max",
                )

                if st.button("Calculate Vshale", key="btn_vsh"):
                    if vsh_method == "Linear":
                        vsh = petro.calculate_vshale_linear(df[gr_col], gr_min, gr_max)
                    elif vsh_method == "Larionov (Tertiary)":
                        vsh = petro.calculate_vshale_larionov_tertiary(df[gr_col], gr_min, gr_max)
                    elif vsh_method == "Larionov (Older Rocks)":
                        vsh = petro.calculate_vshale_larionov_older(df[gr_col], gr_min, gr_max)
                    elif vsh_method == "Clavier":
                        vsh = petro.calculate_vshale_clavier(df[gr_col], gr_min, gr_max)
                    else:
                        vsh = petro.calculate_vshale_steiber(df[gr_col], gr_min, gr_max)

                    requested_col = f"VShale_{vsh_method.replace(' ', '_')}"
                    actual_col, df = _save_column(
                        requested_col,
                        vsh,
                        source="petrophysics_vshale",
                        overwrite=True,
                    )

                    set_result(
                        "petrophysics",
                        "last_vsh",
                        {
                            "gr_col": gr_col,
                            "result_col": actual_col,
                            "method": vsh_method,
                        },
                    )

                    st.success(f"✅ {actual_col} Has Been Calculated Successfully!")

        with col2:
            st.subheader("📈 Log Display")
            df = _deduplicate_df(_get_working_df())
            last_vsh = get_result("petrophysics", "last_vsh", default={})
            vsh_cols = [c for c in df.columns if c.startswith("VShale_")]
            gr_plot_col = last_vsh.get("gr_col")

            if vsh_cols:
                track_map = {"VShale": vsh_cols}
                if gr_plot_col in df.columns:
                    track_map = {"Gamma Ray": [gr_plot_col], "VShale": vsh_cols}
                _display_plot(df, track_map, title="Shale Volume Analysis")
            else:
                st.info("Calculate Vshale first to display plot.")

        with col3:
            st.subheader("📊 Table Preview")
            df = _deduplicate_df(_get_working_df())
            last_vsh = get_result("petrophysics", "last_vsh", default={})
            vsh_cols = [c for c in df.columns if c.startswith("VShale_")]
            display_cols = [depth_col]
            if last_vsh.get("gr_col") in df.columns:
                display_cols.append(last_vsh["gr_col"])
            display_cols += vsh_cols
            _display_table(df, display_cols)

    # -------------------------------------------------
    # POROSITY
    # -------------------------------------------------
    if calc_type in ["Porosity", "Complete Calculations"]:
        st.subheader("Porosity Calculation")

        por_method = st.selectbox(
            "Select Porosity Method:",
            [
                "Density Porosity",
                "Sonic Porosity (Wyllie)",
                "Neutron-Density",
                "Effective Porosity",
            ],
            key="por_method",
        )

        col1, col2, col3 = st.columns([1, 2, 1])

        df = _deduplicate_df(_get_working_df())
        curve_list = _curve_options(df)

        with col1:
            if por_method == "Density Porosity":
                rhob_candidates = [c for c in curve_list if "RHOB" in c.upper()]
                rhob_idx = curve_list.index(rhob_candidates[0]) if rhob_candidates else 0
                rhob_col = _safe_selectbox("Select Density (RHOB) curve:", curve_list, key="por_rhob", index=rhob_idx)

                rho_matrix = st.number_input("Matrix Density (g/cc)", value=2.650, step=0.001, key="rho_matrix")
                rho_fluid = st.number_input("Fluid Density (g/cc)", value=1.000, step=0.001, key="rho_fluid")

                if rhob_col is not None and st.button("Calculate Density Porosity", key="btn_por_density"):
                    result = petro.calculate_porosity_density(df[rhob_col], rho_matrix, rho_fluid)
                    actual_col, df = _save_column("PHI_D", result, source="petrophysics_porosity_density", overwrite=True)

                    set_result(
                        "petrophysics",
                        "last_porosity",
                        {"method": por_method, "result_col": actual_col, "input_cols": [rhob_col]},
                    )
                    st.success(f"✅ {actual_col} Has Been Calculated Successfully!")

            elif por_method == "Sonic Porosity (Wyllie)":
                dt_candidates = [c for c in curve_list if c.upper().startswith("DT")]
                dt_idx = curve_list.index(dt_candidates[0]) if dt_candidates else 0
                dt_col = _safe_selectbox("Select Sonic (DT) curve:", curve_list, key="por_dt", index=dt_idx)

                dt_matrix = st.number_input("Matrix Slowness DT_matrix (µs/ft)", value=55.5, step=0.1, key="dt_matrix")
                dt_fluid = st.number_input("Fluid Slowness DT_fluid (µs/ft)", value=189.0, step=1.0, key="dt_fluid")

                if dt_col is not None and st.button("Calculate Sonic Porosity", key="btn_por_sonic"):
                    result = petro.calculate_porosity_sonic(df[dt_col], dt_matrix, dt_fluid)
                    actual_col, df = _save_column("PHI_S", result, source="petrophysics_porosity_sonic", overwrite=True)

                    set_result(
                        "petrophysics",
                        "last_porosity",
                        {"method": por_method, "result_col": actual_col, "input_cols": [dt_col]},
                    )
                    st.success(f"✅ {actual_col} Has Been Calculated Successfully!")

            elif por_method == "Neutron-Density":
                nphi_candidates = [c for c in curve_list if "NPHI" in c.upper()]
                phid_candidates = [c for c in curve_list if c.upper() in ["PHID", "PHI_D"] or "PHI_D" in c.upper()]

                nphi_idx = curve_list.index(nphi_candidates[0]) if nphi_candidates else 0
                phid_idx = curve_list.index(phid_candidates[0]) if phid_candidates else 0

                nphi_col = _safe_selectbox("Select Neutron Porosity (NPHI) curve:", curve_list, key="por_nphi", index=nphi_idx)
                phid_col = _safe_selectbox("Select Density Porosity (PHID / PHI_D):", curve_list, key="por_phid", index=phid_idx)

                if nphi_col is not None and phid_col is not None and st.button("Calculate Neutron-Density Porosity", key="btn_por_nd"):
                    result = petro.calculate_porosity_neutron_density(df[nphi_col], df[phid_col])
                    actual_col, df = _save_column("PHI_ND", result, source="petrophysics_porosity_neutron_density", overwrite=True)

                    set_result(
                        "petrophysics",
                        "last_porosity",
                        {"method": por_method, "result_col": actual_col, "input_cols": [nphi_col, phid_col]},
                    )
                    st.success(f"✅ {actual_col} Has Been Calculated Successfully!")

            elif por_method == "Effective Porosity":
                phi_options = [c for c in curve_list if c.startswith("PHI_")]
                vsh_options = [c for c in curve_list if c.upper().startswith("VSH")]

                phi_col = _safe_selectbox("Select Total Porosity curve:", phi_options, key="por_phi_total")
                vsh_col = _safe_selectbox("Select Vshale curve:", vsh_options, key="por_vsh")
                phi_shale = st.number_input("Shale Porosity (φ_sh)", value=0.10, step=0.01, key="phi_sh")

                if phi_col is not None and vsh_col is not None and st.button("Calculate Effective Porosity", key="btn_por_eff"):
                    result = petro.calculate_effective_porosity(df[phi_col], df[vsh_col], phi_shale)
                    actual_col, df = _save_column("PHI_E", result, source="petrophysics_porosity_effective", overwrite=True)

                    set_result(
                        "petrophysics",
                        "last_porosity",
                        {"method": por_method, "result_col": actual_col, "input_cols": [phi_col, vsh_col]},
                    )
                    st.success(f"✅ {actual_col} Has Been Calculated Successfully!")

        with col2:
            st.subheader("📈 Log Display")
            df = _deduplicate_df(_get_working_df())
            poro_cols = [c for c in df.columns if c.startswith("PHI_")]
            if poro_cols:
                _display_plot(df, {"Porosity": poro_cols}, title="Porosity Analysis")
            else:
                st.info("Calculate porosity first to display plot.")

        with col3:
            st.subheader("📊 Table Preview")
            df = _deduplicate_df(_get_working_df())
            display_cols = [depth_col] + [c for c in df.columns if c.startswith("PHI_")]
            _display_table(df, display_cols)

    # -------------------------------
    # WATER SATURATION
    # -------------------------------
    if calc_type in ["Water Saturation", "Complete Calculations"]:
        st.subheader("Water Saturation Calculation")

        sw_method = st.selectbox(
            "Select SW Method:",
            ["Archie", "Simandoux", "Indonesian", "Dual Water", "Waxman–Smits"],
            key="sw_method",
        )

        col1, col2, col3 = st.columns([1, 2, 1])

        df = _deduplicate_df(_get_working_df())
        sw_columns = _curve_options(df)
        vsh_cols = [c for c in sw_columns if c.upper().startswith("VSH")]
        porosity_cols = [c for c in sw_columns if c.upper().startswith("PHI")]

        Qv = None
        a, m, n = 1.0, 2.0, 2.0
        rsh = None
        rwb = None
        B = None
        rt_col = None
        phi_col = None
        vsh_col = None

        with col1:
            rt_candidates = [c for c in sw_columns if "RT" in c.upper() or "RES" in c.upper()]
            rt_idx = sw_columns.index(rt_candidates[0]) if rt_candidates else 0
            rt_col = _safe_selectbox("Select Resistivity (Rt) Curve:", sw_columns, key="sw_rt", index=rt_idx)

            phi_options = porosity_cols + [c for c in sw_columns if c not in porosity_cols]
            phi_col = _safe_selectbox("Select Porosity Curve:", phi_options, key="sw_phi")

            rw = st.number_input(
                "Formation Water Resistivity (Rw, ohm·m)",
                value=0.05,
                format="%.6f",
                key="sw_rw",
            )

            if sw_method in ["Simandoux", "Indonesian", "Dual Water", "Waxman–Smits"]:
                vsh_options = vsh_cols + [c for c in sw_columns if c not in vsh_cols]
                vsh_col = _safe_selectbox("Select Vshale Curve:", vsh_options, key="sw_vsh")

            if sw_method in ["Simandoux", "Indonesian"]:
                rsh = st.number_input("Shale Resistivity (Rsh, ohm·m)", value=5.0, key="sw_rsh")

            if sw_method in ["Archie", "Indonesian", "Dual Water", "Waxman–Smits"]:
                with st.expander("⚙️ Archie Parameters (Advanced)", expanded=False):
                    a = st.number_input("a – Tortuosity", value=1.0, key="sw_archie_a")
                    m = st.number_input("m – Cementation", value=2.0, key="sw_archie_m")
                    n = st.number_input("n – Saturation", value=2.0, key="sw_archie_n")

            if sw_method == "Dual Water":
                with st.expander("🧪 Dual Water – Special Parameters", expanded=False):
                    rwb = st.number_input(
                        "Rwb – Bound Water Resistivity (ohm·m)",
                        value=0.05,
                        format="%.6f",
                        key="dw_rwb",
                    )

                    qv_mode = st.radio(
                        "Qv Source",
                        ["Estimate from Vshale (Default)", "Manual Input"],
                        horizontal=True,
                        key="dw_qv_mode",
                    )

                    if qv_mode == "Manual Input":
                        Qv = st.number_input("Qv (meq/ml)", value=0.2, key="dw_qv_manual")
                    else:
                        qv_method = st.selectbox(
                            "Qv Correlation Method",
                            ["Juhasz (Default)", "Hill", "Fertl"],
                            key="dw_qv_method",
                        )

                        if vsh_col is not None:
                            if qv_method == "Juhasz (Default)":
                                Qv = petro.estimate_qv_juhasz(df[vsh_col])
                            elif qv_method == "Hill":
                                if phi_col is not None:
                                    Qv = petro.estimate_qv_hill(df[vsh_col], df[phi_col])
                            else:
                                Qv = petro.estimate_qv_fertl(df[vsh_col])

                            if Qv is not None:
                                qv_col_name = f"Qv_{qv_method.split()[0]}"
                                actual_qv_col, df = _save_column(
                                    qv_col_name,
                                    Qv,
                                    source="petrophysics_qv_dual_water",
                                    overwrite=True,
                                )
                                Qv = df[actual_qv_col]

            if sw_method == "Waxman–Smits":
                with st.expander("🧪 Waxman–Smits – Special Parameters", expanded=False):
                    B = st.number_input(
                        "B – Equivalent Conductance of Clay",
                        value=4.5,
                        key="ws_B",
                    )

                    qv_mode = st.radio(
                        "Qv Source",
                        ["Estimate from Vshale (Default)", "Manual Input"],
                        horizontal=True,
                        key="ws_qv_mode",
                    )

                    if qv_mode == "Manual Input":
                        Qv = st.number_input("Qv (meq/ml)", value=0.2, key="ws_qv_manual")
                    else:
                        qv_method = st.selectbox(
                            "Qv Correlation Method",
                            ["Juhasz (Default)", "Hill", "Fertl"],
                            key="ws_qv_method",
                        )

                        if vsh_col is not None:
                            if qv_method == "Juhasz (Default)":
                                Qv = petro.estimate_qv_juhasz(df[vsh_col])
                            elif qv_method == "Hill":
                                if phi_col is not None:
                                    Qv = petro.estimate_qv_hill(df[vsh_col], df[phi_col])
                            else:
                                Qv = petro.estimate_qv_fertl(df[vsh_col])

                            if Qv is not None:
                                qv_col_name = f"Qv_{qv_method.split()[0]}"
                                actual_qv_col, df = _save_column(
                                    qv_col_name,
                                    Qv,
                                    source="petrophysics_qv_waxman_smits",
                                    overwrite=True,
                                )
                                Qv = df[actual_qv_col]

            if sw_method in ["Dual Water", "Waxman–Smits"] and isinstance(Qv, (np.ndarray, pd.Series)):
                try:
                    if np.nanmax(Qv) > 2.0:
                        st.warning(
                            "⚠️ High Qv detected (> 2.0). "
                            "This may indicate overestimated clay conductivity "
                            "and can bias water saturation toward higher Sw."
                        )
                except Exception:
                    pass

            if st.button(f"Calculate {sw_method} Sw", key="btn_sw"):
                if rt_col is None or phi_col is None:
                    st.warning("Required curves are not available.")
                else:
                    if sw_method == "Archie":
                        sw = petro.calculate_sw_archie(df[rt_col], rw, df[phi_col], a, m, n)

                    elif sw_method == "Simandoux":
                        if vsh_col is None:
                            st.warning("Vshale curve is required for Simandoux.")
                            sw = None
                        else:
                            sw = petro.calculate_sw_simandoux(df[rt_col], rw, df[phi_col], df[vsh_col], rsh)

                    elif sw_method == "Indonesian":
                        if vsh_col is None:
                            st.warning("Vshale curve is required for Indonesian.")
                            sw = None
                        else:
                            sw = petro.calculate_sw_indonesia(df[rt_col], rw, df[phi_col], df[vsh_col], rsh, a, m, n)

                    elif sw_method == "Dual Water":
                        if vsh_col is None or Qv is None:
                            st.warning("Vshale/Qv is required for Dual Water.")
                            sw = None
                        else:
                            sw = petro.calculate_sw_dual_water(
                                rt=df[rt_col],
                                rw=rw,
                                porosity=df[phi_col],
                                vshale=df[vsh_col],
                                rwb=rwb,
                                Qv=Qv,
                                a=a,
                                m=m,
                                n=n,
                            )

                    elif sw_method == "Waxman–Smits":
                        if vsh_col is None or Qv is None:
                            st.warning("Vshale/Qv is required for Waxman–Smits.")
                            sw = None
                        else:
                            sw = petro.calculate_sw_waxman_smits(
                                rt=df[rt_col],
                                rw=rw,
                                porosity=df[phi_col],
                                vshale=df[vsh_col],
                                Qv=Qv,
                                B=B,
                                a=a,
                                m=m,
                                n=n,
                            )
                    else:
                        sw = None

                    if sw is not None:
                        col_name = f"Sw_{sw_method.replace('–', '').replace(' ', '_')}"
                        actual_col, df = _save_column(
                            col_name,
                            sw,
                            source=f"petrophysics_sw_{sw_method.lower().replace('–', '').replace(' ', '_')}",
                            overwrite=True,
                        )

                        set_result(
                            "petrophysics",
                            "last_sw",
                            {
                                "method": sw_method,
                                "result_col": actual_col,
                                "rt_col": rt_col,
                                "phi_col": phi_col,
                                "vsh_col": vsh_col,
                            },
                        )

                        st.success(f"✅ {actual_col} has been calculated successfully!")

        with col2:
            st.subheader("📈 Log Display")
            df = _deduplicate_df(_get_working_df())
            last_sw = get_result("petrophysics", "last_sw", default={})
            sw_cols = [c for c in df.columns if c.startswith("Sw_")]
            rt_plot_col = last_sw.get("rt_col")

            if sw_cols:
                track_map = {"Water Saturation": sw_cols}
                if rt_plot_col in df.columns:
                    track_map = {"Resistivity": [rt_plot_col], "Water Saturation": sw_cols}
                _display_plot(df, track_map, title="Water Saturation Analysis")
            else:
                st.info("Calculate water saturation first to display plot.")

        with col3:
            st.subheader("📊 Table Preview")
            df = _deduplicate_df(_get_working_df())
            last_sw = get_result("petrophysics", "last_sw", default={})
            display_cols = [depth_col]

            for c in [last_sw.get("rt_col"), last_sw.get("phi_col"), last_sw.get("vsh_col")]:
                if c in df.columns:
                    display_cols.append(c)

            display_cols += [c for c in df.columns if c.startswith("Sw_")]
            _display_table(df, display_cols)

    # -------------------------------
    # PERMEABILITY
    # -------------------------------
    if calc_type in ["Permeability", "Complete Calculations"]:
        st.subheader("Permeability Calculation")

        perm_method = st.selectbox(
            "Select Permeability Method:",
            [
                "Timur",
                "Coates",
                "Coates–Dumanoir",
                "Wyllie–Rose",
                "SDR (NMR)",
                "Morris–Biggs",
                "Carman–Kozeny",
                "Lucia (Rock Fabric)",
            ],
            key="perm_method",
        )

        ADVANCED_PERM_METHODS = [
            "Coates–Dumanoir",
            "Wyllie–Rose",
            "SDR (NMR)",
            "Morris–Biggs",
            "Carman–Kozeny",
            "Lucia (Rock Fabric)",
        ]

        col1, col2, col3 = st.columns([1, 2, 1])

        df = _deduplicate_df(_get_working_df())
        perm_columns = _curve_options(df)
        phi_cols = [c for c in perm_columns if c.upper().startswith("PHI")]
        sw_cols = [c for c in perm_columns if c.upper().startswith("SW")]
        t2_cols = [c for c in perm_columns if "T2" in c.upper()]

        poro_col = None
        sw_col = None
        t2_col = None

        with col1:
            poro_options = phi_cols + [c for c in perm_columns if c not in phi_cols]
            poro_col = _safe_selectbox("Select Porosity Curve:", poro_options, key="perm_phi")

            if perm_method not in ["SDR (NMR)", "Carman–Kozeny", "Lucia (Rock Fabric)"]:
                sw_options = sw_cols + [c for c in perm_columns if c not in sw_cols]
                sw_col = _safe_selectbox(
                    "Select Water Saturation (Sw / Swirr):",
                    sw_options,
                    key="perm_sw",
                )

            if perm_method in ADVANCED_PERM_METHODS:
                with st.expander("⚙️ Advanced Parameters", expanded=False):
                    if perm_method == "Coates–Dumanoir":
                        a = st.number_input("a coefficient", value=1000.0, key="perm_cd_a")
                        b = st.number_input("b exponent (porosity)", value=4.0, key="perm_cd_b")
                        c = st.number_input("c exponent (Sw)", value=2.0, key="perm_cd_c")

                    elif perm_method == "Wyllie–Rose":
                        a = st.number_input("a coefficient", value=250.0, key="perm_wr_a")
                        b = st.number_input("b exponent", value=3.0, key="perm_wr_b")

                    elif perm_method == "SDR (NMR)":
                        t2_options = t2_cols + [c for c in perm_columns if c not in t2_cols]
                        t2_col = _safe_selectbox("Select T2 Log:", t2_options, key="perm_t2")
                        a = st.number_input("a coefficient", value=4.0, key="perm_sdr_a")
                        m = st.number_input("m exponent (porosity)", value=4.0, key="perm_sdr_m")
                        n = st.number_input("n exponent (T2)", value=2.0, key="perm_sdr_n")

                    elif perm_method == "Morris–Biggs":
                        a = st.number_input("a coefficient", value=1000.0, key="perm_mb_a")
                        b = st.number_input("b exponent", value=3.0, key="perm_mb_b")

                    elif perm_method == "Carman–Kozeny":
                        grain_d = st.number_input(
                            "Grain Diameter (mm)",
                            value=0.2,
                            help="Typical sandstone: 0.15–0.30 mm",
                            key="perm_ck_grain_d",
                        )
                        C = st.number_input("Kozeny Constant", value=5.0, key="perm_ck_C")

                    elif perm_method == "Lucia (Rock Fabric)":
                        rf = st.number_input(
                            "Rock Fabric Number",
                            value=2.0,
                            help="Lower = better connected pore system",
                            key="perm_lucia_rf",
                        )

            if st.button("Calculate Permeability", key="btn_perm"):
                if poro_col is None:
                    st.warning("Porosity curve is required.")
                else:
                    porosity_data = df[poro_col]

                    if perm_method == "Timur":
                        if sw_col is None:
                            st.warning("Sw curve is required for Timur.")
                            perm = None
                        else:
                            perm = petro.calculate_permeability_timur(porosity_data, df[sw_col])

                    elif perm_method == "Coates":
                        if sw_col is None:
                            st.warning("Sw curve is required for Coates.")
                            perm = None
                        else:
                            perm = petro.calculate_permeability_coates(porosity_data, df[sw_col])

                    elif perm_method == "Coates–Dumanoir":
                        if sw_col is None:
                            st.warning("Sw curve is required for Coates–Dumanoir.")
                            perm = None
                        else:
                            perm = petro.calculate_permeability_coates_dumanoir(porosity_data, df[sw_col], a, b, c)

                    elif perm_method == "Wyllie–Rose":
                        if sw_col is None:
                            st.warning("Sw curve is required for Wyllie–Rose.")
                            perm = None
                        else:
                            perm = petro.calculate_permeability_wyllie_rose(porosity_data, df[sw_col], a, b)

                    elif perm_method == "SDR (NMR)":
                        if t2_col is None:
                            st.warning("T2 curve is required for SDR (NMR).")
                            perm = None
                        else:
                            perm = petro.calculate_permeability_sdr(porosity_data, df[t2_col], a, m, n)

                    elif perm_method == "Morris–Biggs":
                        if sw_col is None:
                            st.warning("Sw curve is required for Morris–Biggs.")
                            perm = None
                        else:
                            perm = petro.calculate_permeability_morris_biggs(porosity_data, df[sw_col], a, b)

                    elif perm_method == "Carman–Kozeny":
                        perm = petro.calculate_permeability_carman_kozeny(porosity_data, grain_d, C)

                    elif perm_method == "Lucia (Rock Fabric)":
                        perm = petro.calculate_permeability_lucia(porosity_data, rf)

                    else:
                        perm = None

                    if perm is not None:
                        try:
                            if np.nanmax(perm) > 10000:
                                st.warning(
                                    "⚠️ High permeability detected (>10 Darcy). "
                                    "Please verify porosity, Sw, or model applicability."
                                )
                        except Exception:
                            pass

                        col_name = f"Perm_{perm_method.replace('–', '').replace(' ', '_')}"
                        actual_col, df = _save_column(
                            col_name,
                            perm,
                            source=f"petrophysics_perm_{perm_method.lower().replace('–', '').replace(' ', '_')}",
                            overwrite=True,
                        )

                        set_result(
                            "petrophysics",
                            "last_perm",
                            {
                                "method": perm_method,
                                "result_col": actual_col,
                                "poro_col": poro_col,
                                "sw_col": sw_col,
                                "t2_col": t2_col,
                            },
                        )

                        st.success(f"✅ {actual_col} has been calculated successfully!")

        with col2:
            st.subheader("📈 Log Display")
            df = _deduplicate_df(_get_working_df())
            last_perm = get_result("petrophysics", "last_perm", default={})
            perm_cols = [c for c in df.columns if c.startswith("Perm_")]
            poro_plot_col = last_perm.get("poro_col")

            if perm_cols:
                track_map = {"Permeability": perm_cols}
                if poro_plot_col in df.columns:
                    track_map = {"Porosity": [poro_plot_col], "Permeability": perm_cols}
                _display_plot(df, track_map, title="Permeability Analysis")
            else:
                st.info("Calculate permeability first to display plot.")

        with col3:
            st.subheader("📊 Table Preview")
            df = _deduplicate_df(_get_working_df())
            last_perm = get_result("petrophysics", "last_perm", default={})
            display_cols = [depth_col]

            for c in [last_perm.get("poro_col"), last_perm.get("sw_col"), last_perm.get("t2_col")]:
                if c in df.columns:
                    display_cols.append(c)

            display_cols += [c for c in df.columns if c.startswith("Perm_")]
            _display_table(df, display_cols)

    st.divider()

    # ===============================
    # CUSTOM FORMULA PANEL
    # ===============================
    st.subheader("🧮 Custom Formula / Manual Calculation")

    formula_list = [
        {
            "name": "Volume Shale",
            "example": "Volume_Shale = (GR - GR_min) / (GR_max - GR_min)",
            "description": "Hitung volume shale berdasarkan gamma ray log",
        },
        {
            "name": "Bulk Modulus",
            "example": "Bulk_Modulus = RHOB * (1 - NPHI)",
            "description": "Bulk modulus sederhana menggunakan density dan porositas",
        },
        {
            "name": "Porosity Adjusted",
            "example": "Porosity_Adj = NPHI * factor",
            "description": "Koreksi porositas dengan faktor tertentu",
        },
        {
            "name": "Saturation",
            "example": "Saturation = (RHOB - RHOB_fluid) / (RHOB_matrix - RHOB_fluid)",
            "description": "Hitung saturasi air dari densitas matriks dan fluida",
        },
        {
            "name": "Mixed Curve Example",
            "example": "MixedCurve = (RHOB - NPHI)**2 + GR*factor",
            "description": "Menggabungkan beberapa log/kurva dengan konstanta",
        },
        {
            "name": "Effective Porosity",
            "example": "Phi_eff = NPHI * (1 - Volume_Shale)",
            "description": "Porositas efektif yang dikoreksi volume shale",
        },
        {
            "name": "Water Saturation Archie",
            "example": "Sw = ((a * Rw) / (Rt * Phi**m))**(1/n)",
            "description": "Saturasi air menggunakan persamaan Archie",
        },
        {
            "name": "Bulk Density Porosity",
            "example": "Porosity_BD = (RHOB_matrix - RHOB) / (RHOB_matrix - RHOB_fluid)",
            "description": "Porositas dari log densitas",
        },
    ]

    st.subheader("ℹ️ Formula Cheat Sheet")
    with st.expander("📋 Interactive Formula Cheat Sheet"):
        for formula in formula_list:
            with st.container():
                if st.button(f"🔹 {formula['name']}", key=formula["name"]):
                    st.code(formula["example"], language="python")
                    st.markdown(f"**Description:** {formula['description']}")
                    st.success("✅ Copy this formula and paste it into the Custom Formula panel below.")

    with st.expander("Click here to see the list of available calculations and examples"):
        st.markdown("""
        ##✅ Operators
        | Operator | Example | Description |
        |----------|--------|-------------|
        | `+` | `New = RHOB + NPHI` | Penjumlahan antar kolom |
        | `-` | `New = RHOB - NPHI` | Pengurangan antar kolom |
        | `*` | `New = RHOB * NPHI` | Perkalian antar kolom |
        | `/` | `New = RHOB / NPHI` | Pembagian antar kolom |
        | `**` | `New = NPHI ** 2` | Pangkat / eksponensial |
        | `()` | `New = (RHOB - 1.0) / NPHI` | Grup operasi |

        ##✅ NumPy Functions (Available in formula)
        | Function | Example | Description |
        |----------|--------|-------------|
        | `log()` | `New = log(RHOB)` | Logaritma natural |
        | `log10()` | `New = log10(RHOB)` | Logaritma basis 10 |
        | `exp()` | `New = exp(NPHI)` | Eksponensial |
        | `sqrt()` | `New = sqrt(RHOB)` | Akar kuadrat |
        | `sin()` / `cos()` / `tan()` | `New = sin(RHOB)` | Fungsi trigonometri |
        | `abs()` | `New = abs(RHOB - NPHI)` | Nilai absolut |
        | `maximum()` / `minimum()` | `New = maximum(RHOB, NPHI)` | Nilai maksimum/minimum antar kolom |

        ##✅ Example Formulas for Petrophysics
        | Formula | Description |
        |---------|-------------|
        | `Porosity_Adj = NPHI * 0.85` | Koreksi porositas |
        | `Density_Corr = RHOB - 0.3*NPHI` | Density corrected |
        | `Volume_Shale = (GR - GR_min) / (GR_max - GR_min)` | Hitung volume shale |
        | `Bulk_Modulus = RHOB * (1 - NPHI)` | Bulk modulus sederhana |
        | `Log_Ratio = log(RHOB / NPHI)` | Logaritma rasio |
        | `Density_Sq = RHOB ** 2` | Density kuadrat |
        | `Abs_Diff = abs(RHOB - NPHI)` | Perbedaan absolut |
        | `Sine_Log = sin(log(RHOB))` | Kombinasi fungsi |
        """)

    st.subheader("⚡Custom Calculations")

    df = _deduplicate_df(_get_working_df())

    if df.empty:
        st.info("⬅️ Upload LAS file first to enable Custom Formula calculations.")
    else:
        st.markdown("Select available curves for reference (optional):")
        selected_cols = st.multiselect(
            "Reference Curves",
            options=df.columns.tolist(),
            default=[],
            key="custom_formula_reference_curves",
        )

        custom_formula = st.text_input(
            "Enter formula for new curve (e.g. NewCurve = (RHOB - NPHI)**2 + GR*factor):",
            "",
            key="custom_formula_input",
        )

        col1, col2, col3 = st.columns([1, 2, 1])

        col_name = None
        expr = None
        user_inputs = {}

        with col1:
            if custom_formula.strip() != "" and "=" in custom_formula:
                col_name, expr = custom_formula.split("=", 1)
                col_name = col_name.strip()
                expr = expr.strip()

                allowed_cols = selected_cols if selected_cols else df.columns.tolist()
                safe_dict_preview = {c: df[c] for c in allowed_cols if c in df.columns}

                variables = _extract_variables(expr)
                missing_vars = [
                    v for v in variables
                    if v not in safe_dict_preview and not _is_numpy_function_name(v)
                ]

                for var in missing_vars:
                    default_key = f"custom_param_default_{var}"
                    if default_key not in st.session_state:
                        st.session_state[default_key] = 0.0

                for var in missing_vars:
                    user_inputs[var] = st.number_input(
                        f"Enter value for parameter '{var}'",
                        value=float(st.session_state[f"custom_param_default_{var}"]),
                        step=0.01,
                        key=f"user_input_{var}",
                    )
                    st.session_state[f"custom_param_default_{var}"] = user_inputs[var]

            if st.button("Apply Custom Formula", key="btn_custom_formula"):
                if custom_formula.strip() == "":
                    st.warning("⚠️ Please enter a formula before applying.")

                elif "=" not in custom_formula:
                    st.error("⚠️ Formula must be in format: NewCol = expression")

                else:
                    try:
                        df = _deduplicate_df(_get_working_df())

                        col_name, expr = custom_formula.split("=", 1)
                        col_name = col_name.strip()
                        expr = expr.strip()

                        allowed_cols = selected_cols if selected_cols else df.columns.tolist()

                        safe_dict = {c: df[c] for c in allowed_cols if c in df.columns}
                        safe_dict.update(user_inputs)

                        safe_dict.update({
                            "np": np,
                            "log": np.log,
                            "log10": np.log10,
                            "exp": np.exp,
                            "sqrt": np.sqrt,
                            "abs": np.abs,
                            "sin": np.sin,
                            "cos": np.cos,
                            "tan": np.tan,
                            "maximum": np.maximum,
                            "minimum": np.minimum,
                        })

                        result_series = pd.eval(expr, local_dict=safe_dict, engine="python")
                        actual_col, df = _save_column(
                            col_name,
                            result_series,
                            source="petrophysics_custom_formula",
                            overwrite=True,
                        )

                        set_result(
                            "petrophysics",
                            "last_custom_formula",
                            {
                                "result_col": actual_col,
                                "selected_cols": selected_cols,
                            },
                        )

                        st.success(f"✅ Formula '{actual_col}' applied successfully!")

                    except Exception as e:
                        st.error(f"❌ Error in formula: {str(e)}")

        with col2:
            st.subheader("📈 Log Display")
            df = _deduplicate_df(_get_working_df())
            last_custom = get_result("petrophysics", "last_custom_formula", default={})
            result_col = last_custom.get("result_col")
            result_selected_cols = last_custom.get("selected_cols", [])

            if result_col is not None and result_col in df.columns:
                plot_cols = [result_col] + [c for c in result_selected_cols if c in df.columns]
                _display_plot(
                    df,
                    {"Custom Formula": plot_cols},
                    title=f"Custom Formula Analysis: {result_col}",
                )
            else:
                st.info("Apply custom formula first to display plot.")

        with col3:
            st.subheader("📊 Table Preview")
            df = _deduplicate_df(_get_working_df())
            last_custom = get_result("petrophysics", "last_custom_formula", default={})
            result_col = last_custom.get("result_col")
            result_selected_cols = last_custom.get("selected_cols", [])

            if result_col is not None and result_col in df.columns:
                display_cols = [depth_col, result_col] + [c for c in result_selected_cols if c in df.columns]
                _display_table(df, display_cols)
            else:
                st.info("Apply custom formula first to display table.")