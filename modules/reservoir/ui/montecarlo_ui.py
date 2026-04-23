import streamlit as st
import pandas as pd
from io import BytesIO

from modules.reservoir.core.montecarlo import run_monte_carlo
from modules.reservoir.core.process_log_permeability import process_log_permeability
from modules.reservoir.core.uncertainty import compute_percentiles
from utils.render_cards import render_cards
from modules.reservoir.core.process_log_porosity import process_log_porosity
from utils.state_manager import get_df, get_meta, get_grouped_curve_options

# =========================================================
# SAFE UTILS
# =========================================================
def normalize_debug(d):
    if not d:
        return {}

    return {
        k: (v if isinstance(v, tuple) else (v, v))
        for k, v in d.items()
    }

def ensure_range(v):
    if isinstance(v, tuple):
        return v
    return (v, v)

# =========================================================
# NORMALIZATION
# =========================================================
def normalize_porosity(series, unit):
    if unit is None:
        return series

    u = str(unit).strip().lower()

    # =========================
    # PERCENT / PU GROUP
    # =========================
    if u in ["%", "pu", "percent", "pct"]:
        return series / 100.0

    # =========================
    # FRACTION / V/V GROUP (NO CHANGE)
    # =========================
    if u in [
        "v/v", "vv", "v v", "volume/volume",
        "vol/vol", "fraction", "unitless",
        "", "na", "n/a", "---"
    ]:
        return series

    # =========================
    # EDGE CASE: LABELED V/V BUT ACTUALLY PERCENT
    # =========================
    if "v/v" in u or "vol" in u:
        # heuristic check
        if series.max() > 1.5:
            return series / 100.0
        return series

    return series

def normalize_permeability(series, unit):
    """
    Convert permeability ke standard unit: mD
    """
    if unit is None:
        return series

    u = str(unit).strip().lower()

    # Darcy → mD
    if u in ["d", "darcy"]:
        return series * 1000.0

    # milliDarcy → no change
    if u in ["md", "millidarcy"]:
        return series

    # microdarcy → mD
    if u in ["ud", "microdarcy"]:
        return series / 1000.0

    return series

# =========================================================
# EXCEL TEMPLATE GENERATOR
# =========================================================
def generate_excel_template():

    output = BytesIO()

    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:

        # =========================
        # SCENARIO TEMPLATE (NEW CORE)
        # =========================
        df_scen = pd.DataFrame({
            "name": ["Base Case", "Optimistic Case"],
            "desc": ["Default scenario", "High quality reservoir"],

            # Reservoir
            "area_min": [600, 650],
            "area_max": [700, 750],

            "thickness_min": [8, 9],
            "thickness_max": [12, 14],

            "porosity_min": [0.12, 0.14],
            "porosity_max": [0.18, 0.20],

            "sw_min": [0.2, 0.22],
            "sw_max": [0.3, 0.32],

            "ntg_min": [0.6, 0.65],
            "ntg_max": [0.8, 0.85],

            "rf_min": [0.2, 0.25],
            "rf_max": [0.4, 0.45],

            # Fluid
            "api_min": [28, 30],
            "api_max": [45, 48],

            "rs_min": [500, 550],
            "rs_max": [700, 750],

            "gas_sg_min": [0.6, 0.65],
            "gas_sg_max": [0.8, 0.85],

            "temp_min": [100, 110],
            "temp_max": [140, 150],

            # Optional
            "bo_min": [1.1, 1.1],
            "bo_max": [1.4, 1.4],

            "pressure_min": [2500, 2600],
            "pressure_max": [3500, 3600],

            "use_phi": [0, 0],
            "use_perm": [0, 0],

            # Flow properties (NEW)
            "k_min": [50, 80],
            "k_max": [150, 200],

            "mu_min": [1.0, 0.8],
            "mu_max": [2.0, 1.5],

            "rw_min": [0.25, 0.25],
            "rw_max": [0.35, 0.35],

            "re_min": [500, 600],
            "re_max": [800, 900],

            "skin_min": [0, -1],
            "skin_max": [5, 2],

        })

        df_scen.to_excel(writer, sheet_name="scenarios", index=False)

        # =========================
        # MONTE CARLO INPUT (UNCHANGED)
        # =========================
        df_mc = pd.DataFrame({
            "Parameter": [
                "area", "thickness", "porosity", "sw",
                "ntg", "rf",
                "api", "rs", "gas_sg", "temp",
                "bo",
                "pressure"
            ],
            "Min": [
                600, 8, 0.12, 0.2,
                0.6, 0.2,
                28, 500, 0.6, 100,
                1.1,
                2500
            ],
            "Max": [
                700, 12, 0.18, 0.3,
                0.8, 0.4,
                45, 700, 0.8, 140,
                1.4,
                3500
            ],
            "Use": [
                1,1,1,1,
                1,1,
                1,1,1,1,
                0,
                0
            ]
        })

        df_mc.to_excel(writer, sheet_name="montecarlo_input", index=False)

        # =========================
        # DETERMINISTIC
        # =========================
        df_det = pd.DataFrame({
            "Parameter": ["area","thickness","porosity","sw","ntg","rf","bo"],
            "Value": [650,10,0.15,0.25,0.7,0.3,1.2],
        })

        df_det.to_excel(writer, sheet_name="deterministic", index=False)

        # =========================
        # ECONOMICS
        # =========================
        df_econ = pd.DataFrame({
            "Parameter": ["oil_price","opex","capex","discount_rate"],
            "Value": [70,10,10000000,0.1],
        })

        df_econ.to_excel(writer, sheet_name="economics", index=False)

        # =========================
        # DCA
        # =========================
        df_dca = pd.DataFrame({
            "Parameter": ["qi","di","b_factor"],
            "Value": [1000,0.2,0.8],
        })

        df_dca.to_excel(writer, sheet_name="dca", index=False)

    output.seek(0)
    return output

# =========================================================
# LOAD EXCEL
# =========================================================
def load_scenarios_excel(file):

    df = pd.read_excel(file, sheet_name="scenarios")

    scenarios = []

    for _, row in df.iterrows():

        scenario = {
            "name": row["name"],
            "desc": row.get("desc", ""),

            "area": (row["area_min"], row["area_max"]),
            "thickness": (row["thickness_min"], row["thickness_max"]),
            "porosity": (row["porosity_min"], row["porosity_max"]),
            "sw": (row["sw_min"], row["sw_max"]),
            "ntg": (row["ntg_min"], row["ntg_max"]),
            "rf": (row["rf_min"], row["rf_max"]),

            "api": (row["api_min"], row["api_max"]),
            "rs": (row["rs_min"], row["rs_max"]),
            "gas_sg": (row["gas_sg_min"], row["gas_sg_max"]),
            "temp": (row["temp_min"], row["temp_max"]),

            "use_phi": bool(row.get("use_phi", 0)),
            "use_perm": bool(row.get("use_perm", 0)),
            "permeability": (row["k_min"], row["k_max"]),
            "viscosity": (row["mu_min"], row["mu_max"]),
            "rw": (row["rw_min"], row["rw_max"]),
            "re": (row["re_min"], row["re_max"]),
            "skin": (row.get("skin_min", 0), row.get("skin_max", 0)),
        }

        if "bo_min" in row:
            scenario["bo"] = (row["bo_min"], row["bo_max"])

        if "pressure_min" in row:
            scenario["pressure"] = (row["pressure_min"], row["pressure_max"])

        scenarios.append(scenario)

    return scenarios

def reset_montecarlo_state():
    keys_to_clear = [
        "mc_df",
        "mc_percentiles",
        "mc_last_runs",
    ]

    for k in keys_to_clear:
        st.session_state.pop(k, None)

    st.session_state["scenarios"] = []

def build_final_ranges_debug(scenario, log_override):

    final = {}

    debug = {
        "scenario": normalize_debug(scenario),
        "log_override": normalize_debug(log_override or {}),
        "final": None,
        "applied": []
    }

    # =========================
    # SCENARIO BASE
    # =========================
    for k, v in scenario.items():
        if k not in ["name", "desc", "use_phi", "use_perm"]:
            final[k] = ensure_range(v)

    debug["applied"].append("scenario")

    # =========================
    # PHI OVERRIDE
    # =========================
    if log_override and "porosity" in log_override:
        final["porosity"] = ensure_range(log_override["porosity"])
        debug["applied"].append("phi_override")

    # =========================
    # PERM OVERRIDE
    # =========================
    if log_override and "permeability" in log_override:
        final["permeability"] = ensure_range(log_override["permeability"])
        debug["applied"].append("perm_override")

    debug["final"] = normalize_debug(final)

    return final, debug

def build_final_ranges(scenario, log_override):
    final = {}

    # 1. SCENARIO
    for k, v in scenario.items():
        if k not in ["name", "desc", "use_phi", "use_perm"]:
            final[k] = ensure_range(v)

    # 2. LOG OVERRIDE
    if log_override:
        if "porosity" in log_override:
            final["porosity"] = ensure_range(log_override["porosity"])

        if "permeability" in log_override:
            final["permeability"] = ensure_range(log_override["permeability"])

    return final

# =========================================================
# MAIN UI
# =========================================================
def render_montecarlo_ui():

    st.subheader("Monte Carlo Simulation")

    # =========================
    # STATE INIT
    # =========================
    if "scenarios" not in st.session_state:
        st.session_state["scenarios"] = []

    # =====================================================
    # SCENARIO MANAGER (MIN-MAX FORMAT)
    # =====================================================
    st.markdown("### 🎭 Scenario Manager")

    scenarios = st.session_state["scenarios"]

    with st.expander("➕ Add Scenario", expanded=False):
        mode = st.radio("Input Mode", ["Manual", "Excel Upload"], horizontal=True)
        if mode == "Manual":
            st.info("Use the controls in the sidebar to add scenarios")
            st.subheader("➕ Create Scenario (Manual)")

            name = st.text_input("Scenario Name", key="mc_sc_name")
            desc = st.text_area("Description (optional)")

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("🪨 Reservoir")

                area = st.slider("Area (acres)", 500, 800, (600, 700))
                thickness = st.slider("Thickness (ft)", 5, 20, (8, 12))
                porosity = st.slider("Porosity", 0.1, 0.3, (0.12, 0.18))
                sw = st.slider("Sw", 0.1, 0.5, (0.2, 0.3))
                ntg = st.slider("NTG", 0.3, 1.0, (0.6, 0.8))
                rf = st.slider("RF", 0.1, 0.6, (0.2, 0.4))

            with col2:
                st.subheader("🛢️ Fluid")

                api = st.slider("API", 20, 50, (28, 45))
                rs = st.slider("Rs", 300, 1000, (500, 700))
                gas_sg = st.slider("Gas SG", 0.5, 1.0, (0.6, 0.8))
                temp = st.slider("Temp", 80, 200, (100, 140))

                use_bo = st.checkbox("Include Bo")
                bo = st.slider("Bo", 1.0, 2.0, (1.1, 1.4)) if use_bo else None

                include_pressure = st.checkbox("Include Pressure")
                pressure = st.slider("Pressure", 1000, 5000, (2500, 3500)) if include_pressure else None

            with st.expander("🛢️ Flow Properties (for qi calculation)"):
                
                k = st.slider("Permeability (mD)", 1, 1000, (50, 150))
                mu = st.slider("Viscosity (cp)", 0.1, 5.0, (1.0, 2.0))
                
                rw = st.slider("Well Radius (ft)", 0.1, 1.0, (0.25, 0.35))
                re = st.slider("Drainage Radius (ft)", 100, 2000, (500, 800))
                
                skin = st.slider("Skin Factor", -5.0, 10.0, (0.0, 5.0))

            if st.button("➕ Add Scenario"):

                if name:

                    scenario = {
                        "name": name,
                        "desc": desc,

                        "area": area,
                        "thickness": thickness,
                        "porosity": porosity,
                        "sw": sw,
                        "ntg": ntg,
                        "rf": rf,

                        "api": api,
                        "rs": rs,
                        "gas_sg": gas_sg,
                        "temp": temp,

                        # 🔥 ADD THIS
                        "use_phi": False,
                        "use_perm": False,

                        "permeability": k,
                        "viscosity": mu,
                        "rw": rw,
                        "re": re,
                        "skin": skin, 
                    }

                    if use_bo:
                        scenario["bo"] = bo

                    if include_pressure:
                        scenario["pressure"] = pressure

                    st.session_state["scenarios"].append(scenario)
                    st.success("Scenario added!")
        else:
            st.subheader("📥 Upload Scenarios (Excel)")

            st.info("Download the template → fill the values → upload to the app")

            # 🔽 DOWNLOAD TEMPLATE
            template_df = generate_excel_template()

            st.download_button(
                label="⬇️ Download Excel Template",
                data=generate_excel_template(),
                file_name="reservoir_template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            uploaded = st.file_uploader("Upload Scenario Excel", type=["xlsx"])

            if uploaded:

                new_scenarios = load_scenarios_excel(uploaded)
                st.session_state["scenarios"] = new_scenarios
                st.success(f"{len(new_scenarios)} scenarios loaded!")

        # =========================
        # SCENARIO TABLE (INTERACTIVE)
        # =========================
        if st.session_state["scenarios"]:

            st.subheader("📋 Scenario Table (Editable)")
            apply_phi_to_all = st.checkbox("Apply Log Porosity to ALL Scenarios")
            df = pd.DataFrame(st.session_state["scenarios"])

            df["delete"] = False
            if apply_phi_to_all:
                df["use_phi"] = True
            edited = st.data_editor(
                df,
                use_container_width=True,
                num_rows="fixed",
                column_config={
                    "name": st.column_config.TextColumn("Scenario"),
                    "desc": st.column_config.TextColumn("Description"),
                    "delete": st.column_config.CheckboxColumn("Delete"),
                    "use_phi": st.column_config.CheckboxColumn("Use Log Porosity"),
                    "use_perm": st.column_config.CheckboxColumn("Use Log Permeability"),
                },
                key="scenario_editor"
            )
            st.session_state["scenarios"] = edited.drop(columns=["delete"]).to_dict("records")

            col1, col2, col3 = st.columns(3)

            with col1:
                selected = st.selectbox(
                    "Select scenario",
                    [s["name"] for s in scenarios],
                    label_visibility="collapsed",
                    key="selected_scenario_for_deletion"
                )

            with col2:
                if st.button("🗑️ Delete Selected"):

                    edited_df = edited.copy()

                    edited_df = edited_df[edited_df["delete"] == False]
                    edited_df = edited_df.drop(columns=["delete"])

                    st.session_state["scenarios"] = edited_df.to_dict("records")

                    # 🔥 IMPORTANT RESET
                    st.session_state.pop("scenario_editor", None)

                    st.rerun()

            with col3:
                if st.button("💥 Clear All"):
                    st.session_state["scenarios"] = []

                    # 🔥 IMPORTANT: reset editor state
                    st.session_state.pop("scenario_editor", None)

                    st.rerun()

    # =====================================================
    # DEPTH-BASED POROSITY (NEW FEATURE)
    # =====================================================
    phi_override = None

    use_phi = st.checkbox("Use Porosity from Log / Petrophysics", key="use_phi_checkbox")

    if use_phi:
        df_log = get_df()
        if df_log is not None and not df_log.empty:
            options = get_grouped_curve_options()

            phi_cols = [
                c for c in options
                if c in df_log.columns and (
                    c.upper().startswith("PHI")
                    or c.upper() in ["NPHI", "PHIT", "POR", "PORO"]
                )
            ]

            if phi_cols:
                col1, col2 = st.columns(2)

                with col1:
                    phi_col = st.selectbox("Select Porosity Curve", phi_cols)

                with col2:
                    method = st.radio("Porosity Method", ["Mean", "P50", "P10-P90 Range"], horizontal=True)

                use_interval = st.checkbox("Use Depth Interval", key="phi_use_interval")

                depth_range = None
                if use_interval and "DEPTH" in df_log.columns:
                    depth_range = st.slider(
                        "Depth Range",
                        float(df_log["DEPTH"].min()),
                        float(df_log["DEPTH"].max()),
                        (float(df_log["DEPTH"].min()), float(df_log["DEPTH"].max()))
                    )

                unit_map = get_meta("curve_unit_map", {})

                phi_override = process_log_porosity(
                    df_log=df_log,
                    phi_cols=phi_cols,
                    phi_col=phi_col,
                    method=method,
                    use_interval=use_interval,
                    depth_range=depth_range,
                    unit_map=unit_map,
                    normalize_fn=normalize_porosity,
                    render_cards=render_cards,
                    st=st
                )

            else:
                st.warning("No porosity curve found")
        else:
            st.warning("No log data available")

    # =====================================================
    # DEPTH-BASED PERMEABILITY (NEW FEATURE)
    # =====================================================
    perm_override = None

    use_perm = st.checkbox("Use Permeability from Log / Petrophysics", key="use_perm_checkbox")

    if use_perm:
        df_log = get_df()
        if df_log is not None and not df_log.empty:
            options = get_grouped_curve_options()

            perm_cols = [
                c for c in options
                if c in df_log.columns and (
                    c.upper().startswith("PERM")
                    or c.upper() in ["K", "PERMEABILITY"]
                )
            ]

            if perm_cols:

                col1, col2 = st.columns(2)

                with col1:
                    perm_col = st.selectbox("Select Permeability Curve", perm_cols)

                with col2:
                    method = st.radio(
                        "Permeability Method",
                        ["Mean", "P50", "P10-P90 Range"],
                        horizontal=True
                    )

                # 🔥 NEW (optional but recommended)
                apply_unit_conversion = st.checkbox(
                    "Convert Unit to mD (recommended)",
                    value=True,
                    key="perm_unit_conversion_checkbox"
                )

                use_interval = st.checkbox("Use Depth Interval", key="perm_use_interval")

                depth_range = None
                if use_interval and "DEPTH" in df_log.columns:
                    depth_range = st.slider(
                        "Depth Range",
                        float(df_log["DEPTH"].min()),
                        float(df_log["DEPTH"].max()),
                        (
                            float(df_log["DEPTH"].min()),
                            float(df_log["DEPTH"].max())
                        )
                    )

                unit_map = get_meta("curve_unit_map", {})

                perm_override = process_log_permeability(
                    df_log=df_log,
                    perm_cols=perm_cols,
                    perm_col=perm_col,
                    method=method,
                    use_interval=use_interval,
                    depth_range=depth_range,
                    unit_map=unit_map,
                    normalize_fn=normalize_permeability if apply_unit_conversion else (lambda x, u: x),
                    render_cards=render_cards,
                    st=st
                )

            else:
                st.warning("No permeability curve found")
        else:
            st.warning("No log data available")

    st.divider()

    # =====================================================
    # SCENARIO ENGINE
    # =====================================================
    st.subheader("🔥 Scenario Engine")

    scenarios = st.session_state["scenarios"]

    selected_scenarios = []

    if scenarios:
        selected_scenarios = st.multiselect(
            "Select Scenarios (for Visualization only)",
            [s["name"] for s in scenarios],
            default=[s["name"] for s in scenarios] if scenarios else []
        )

    # ambil scenario pertama hanya untuk debug view
    if not selected_scenarios:
        st.info("Select at least one scenario for debug")
        return

    # ambil scenario yang dipilih user (contoh: pertama saja untuk debug view)
    for sc_name in selected_scenarios:

        sc = next((s for s in scenarios if s["name"] == sc_name), None)
        if sc is None:
            continue

        log_override = {}

        if use_phi and sc.get("use_phi", False) and phi_override:
            log_override.update(phi_override)

        if use_perm and sc.get("use_perm", False) and perm_override:
            log_override.update(perm_override)

        # ✅ FIX HERE
        final_ranges, mc_debug = build_final_ranges_debug(sc, log_override)

        with st.expander(f"🧠 Debug: {sc_name}", expanded=False):

            # =========================
            # 1. SUMMARY TABLE (NEW)
            # =========================
            st.subheader("📋 Scenario Summary")

            summary_df = pd.DataFrame([{
                "Scenario": sc_name,
                "Use Phi": sc.get("use_phi", False),
                "Has Phi Override": phi_override is not None,
                "Use Perm": sc.get("use_perm", False),
                "Has Perm Override": perm_override is not None,
                "Applied Steps": " → ".join(mc_debug["applied"])
            }])

            st.dataframe(summary_df, use_container_width=True)

            # =========================
            # 2. SIDE BY SIDE INPUT
            # =========================
            st.subheader("🧪 Input vs Override")

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Scenario Input (Raw Table)")
                def safe_value(v):
                    if isinstance(v, tuple):
                        return f"{v[0]} → {v[1]}"
                    return str(v)

                scenario_df = pd.DataFrame([
                    {
                        "Parameter": k,
                        "Value": safe_value(v),
                        "Type": type(v).__name__
                    }
                    for k, v in mc_debug["scenario"].items()
                ])

                st.dataframe(
                    scenario_df,
                    use_container_width=True,
                    hide_index=True
                )

            with col2:
                st.subheader("Phi and Perm Override")
                if mc_debug["log_override"]:
                    override_df = pd.DataFrame([
                        {"Parameter": k, "Min": v[0], "Max": v[1]}
                        for k, v in mc_debug["log_override"].items()
                    ])
                    st.dataframe(override_df, use_container_width=True)
                else:
                    st.info("No override applied")

            # =========================
            # 3. EXECUTION TRACE (NEW)
            # =========================
            st.subheader("⚙️ Execution Trace")

            trace_df = pd.DataFrame({
                "Step": mc_debug["applied"],
                "Status": ["✔"] * len(mc_debug["applied"])
            })

            st.dataframe(trace_df, use_container_width=True)

            # =========================
            # 4. FINAL RESULT (COMPACT)
            # =========================
            st.subheader("🎯 Final Range Output")

            final_df = pd.DataFrame([
                {"Parameter": k, "Min": v[0], "Max": v[1]}
                for k, v in mc_debug["final"].items()
            ])

            st.dataframe(final_df, use_container_width=True)

    # =====================================================
    # RUN SIMULATION
    # =====================================================
    runs = st.number_input("Runs", 10000, step=1000)

    colR1, colR2 = st.columns([1, 5])

    with colR1:
        if st.button("♻️ Reset MC"):
            reset_montecarlo_state()
            st.rerun()

    run_clicked = st.button("🚀 Run Simulation")

    # =========================
    # RUN LOGIC (FIXED)
    # =========================
    if run_clicked:

        results = []

        for sc in scenarios:

            log_override = {}

            if use_phi and sc.get("use_phi", False) and phi_override:
                log_override.update(phi_override)

            if use_perm and sc.get("use_perm", False) and perm_override:
                log_override.update(perm_override)

            final_ranges = build_final_ranges(sc, log_override)

            df_sc = run_monte_carlo(runs, final_ranges, {})
            df_sc["scenario"] = sc["name"]

            results.append(df_sc)

        df = pd.concat(results)

        st.session_state["mc_df"] = df

    st.divider()

    # =========================
    # TABLE
    # =========================
    df = st.session_state.get("mc_df")

    # with st.expander("Simulation Results"):
    st.subheader("📊 Simulation Results")
    if df is not None:
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No simulation results yet")