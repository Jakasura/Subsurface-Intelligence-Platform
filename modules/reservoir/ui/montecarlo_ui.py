import streamlit as st
import pandas as pd
from io import BytesIO
import numpy as np

from modules.reservoir.core.montecarlo import run_monte_carlo
from modules.reservoir.core.process_log_permeability import process_log_permeability
from utils.render_cards import render_cards
from modules.reservoir.core.process_log_porosity import process_log_porosity
from utils.state_manager import get_df, get_meta, get_grouped_curve_options


# =========================================================
# SAFE UTILS
# =========================================================
def normalize_debug(d):
    if not isinstance(d, dict):
        return d

    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out[k] = normalize_debug(v)
        elif isinstance(v, tuple):
            out[k] = (v[0], v[1])
        else:
            out[k] = v
    return out

def ensure_range(v):
    if v is None:
        return (0.0, 0.0)

    if isinstance(v, (list, tuple)):
        if len(v) == 2:
            return (float(v[0]), float(v[1]))
        if len(v) == 1:
            return (float(v[0]), float(v[0]))

    return (float(v), float(v))

def extract_ranges(container, final):
    for k, v in container.items():

        if k in ["name", "desc", "flags"]:
            continue

        if isinstance(v, dict):
            for kk, vv in v.items():
                final[kk] = ensure_range(vv)
        else:
            final[k] = ensure_range(v)

def flatten_final_ranges(final):
    flat = {}

    for block, content in final.items():
        if not isinstance(content, dict):
            continue

        for k, v in content.items():
            v = ensure_range(v)

            if v is None:
                continue

            flat[k] = v

    return flat

def safe_bool(v):
    if v is None:
        return False
    if isinstance(v, float) and np.isnan(v):
        return False
    return bool(v)

def safe_bool_int(v):
    if v in [True, 1, "1", "true", "TRUE"]:
        return True
    if v in [False, 0, "0", "false", "FALSE", None, np.nan]:
        return False
    try:
        return bool(int(v))
    except:
        return False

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
            "active": [1, 1],   # 🔥 NEW TOGGLE CONTROL
            "name": ["Base Case", "Optimistic Case"],
            "desc": ["Default scenario", "High quality reservoir"],

            "fluid_system": ["oil", "gas_oil"],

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

            "bo_min": [1.1, 1.1],
            "bo_max": [1.4, 1.4],

            "bg_min": [0.005, 0.004],
            "bg_max": [0.007, 0.006],

            "z_min": [0.8, 0.9],
            "z_max": [1.1, 1.2],

            "pressure_min": [2500, 2600],
            "pressure_max": [3500, 3600],

            # Flow
            "permeability_min": [50, 80],
            "permeability_max": [150, 200],

            "viscosity_min": [1.0, 0.8],
            "viscosity_max": [2.0, 1.5],

            "rw_min": [0.25, 0.25],
            "rw_max": [0.35, 0.35],

            "re_min": [500, 600],
            "re_max": [800, 900],

            "skin_min": [0, -1],
            "skin_max": [5, 2],

            "use_phi": [0, 0],
            "use_perm": [0, 0],

        })

        df_scen.to_excel(writer, sheet_name="scenarios", index=False)

    output.seek(0)
    return output

# =========================================================
# LOAD EXCEL
# =========================================================
def load_scenarios_excel(file):

    df = pd.read_excel(file, sheet_name="scenarios")

    scenarios = []

    for _, row in df.iterrows():

        # ❌ skip inactive scenario
        if "active" in df.columns and int(float(row.get("active", 1) or 1)) == 0:
            continue

        fluid = row["fluid_system"]

        scenario = {
            "name": row["name"],
            "desc": row.get("desc", ""),

            "fluid_system": fluid,

            # =========================
            # RESERVOIR
            # =========================
            "reservoir": {
                "area": (row["area_min"], row["area_max"]),
                "thickness": (row["thickness_min"], row["thickness_max"]),
                "porosity": (row["porosity_min"], row["porosity_max"]),
                "sw": (row["sw_min"], row["sw_max"]),
                "ntg": (row["ntg_min"], row["ntg_max"]),
                "rf": (row["rf_min"], row["rf_max"]),
            },

            # =========================
            # FLOW
            # =========================
            "flow": {
                "permeability": (row["permeability_min"], row["permeability_max"]),
                "viscosity": (row["viscosity_min"], row["viscosity_max"]),
                "rw": (row["rw_min"], row["rw_max"]),
                "re": (row["re_min"], row["re_max"]),
                "skin": (row.get("skin_min", 0), row.get("skin_max", 0)),
            },

            "flags": {
                "use_phi": safe_bool_int(row.get("use_phi")),
                "use_perm": safe_bool_int(row.get("use_perm")),
                "active": bool(row.get("active", 1)),
            }
        }

        # =========================
        # FLUID (DYNAMIC)
        # =========================
        fluid_block = {}

        if fluid in ["oil", "gas_oil"]:
            fluid_block.update({
                "api": (row["api_min"], row["api_max"]),
                "rs": (row["rs_min"], row["rs_max"]),
                "bo": (row["bo_min"], row["bo_max"]),
            })

        if fluid in ["gas", "gas_oil"]:
            fluid_block.update({
                "bg": (row["bg_min"], row["bg_max"]),
                "z": (row["z_min"], row["z_max"]),
            })

        scenario["fluid"] = fluid_block

        # pressure optional
        if (
            "pressure_min" in df.columns and
            "pressure_max" in df.columns and
            pd.notna(row.get("pressure_min")) and
            pd.notna(row.get("pressure_max"))
        ):
            scenario["pressure"] = (
                float(row["pressure_min"]),
                float(row["pressure_max"])
            )

        scenarios.append(scenario)

    return scenarios

def reset_montecarlo_state():
    keys_to_clear = [
        "mc_df",
        "mc_percentiles",
        "mc_last_runs",
        "mc_debug",
        "phi_override",
        "perm_override"
    ]

    for k in keys_to_clear:
        st.session_state.pop(k, None)

    st.session_state["scenarios"] = []

def is_phi_active(sc, ui_phi):
    return ui_phi and sc.get("flags", {}).get("use_phi", False)

def is_perm_active(sc, ui_perm):
    return ui_perm and sc.get("flags", {}).get("use_perm", False)

def build_final_ranges_debug(scenario, log_override, phi_active=False, perm_active=False):

    final = {}
    debug = {
        "scenario": normalize_debug(scenario),
        "log_override": normalize_debug(log_override or {}),
        "final": None,
        "applied": []
    }

    for block in ["reservoir", "fluid", "flow", "pressure"]:
        if block in scenario:
            final.setdefault(block, {})
            extract_ranges(scenario[block], final[block])

    debug["applied"].append("scenario")

    if log_override:

        if phi_active and "porosity" in log_override:
            final["reservoir"]["porosity"] = ensure_range(log_override["porosity"])
            debug["applied"].append("porosity_override")

        if perm_active and "permeability" in log_override:
            final.setdefault("flow", {})
            final["flow"]["permeability"] = ensure_range(log_override["permeability"])
            debug["applied"].append("permeability_override")

    debug["final"] = flatten_final_ranges(final)

    return final, debug

def should_apply(table_flag, global_flag):
    return bool(table_flag) and bool(global_flag)

def resolve_flags(sc, use_phi_global, use_perm_global):

    flags = sc.get("flags", {})

    phi_flag = flags.get("use_phi", False)
    perm_flag = flags.get("use_perm", False)

    phi_active = phi_flag and use_phi_global
    perm_active = perm_flag and use_perm_global

    reason = {
        "phi": {
            "scenario_flag": phi_flag,
            "global_flag": use_phi_global,
            "active": phi_active,
            "reason": (
                "OK" if phi_active else
                ("GLOBAL OFF" if not use_phi_global else "SCENARIO OFF")
            )
        },
        "perm": {
            "scenario_flag": perm_flag,
            "global_flag": use_perm_global,
            "active": perm_active,
            "reason": (
                "OK" if perm_active else
                ("GLOBAL OFF" if not use_perm_global else "SCENARIO OFF")
            )
        }
    }

    return phi_flag, perm_flag, phi_active, perm_active, reason

def resolve_scenario(sc, phi_override, perm_override, use_phi_global, use_perm_global):

    phi_flag, perm_flag, phi_active, perm_active, reason = resolve_flags(
        sc, use_phi_global, use_perm_global
    )

    log_override = {}

    debug = {
        "scenario": normalize_debug(sc),
        "log_override": {},
        "final": None,
        "applied": [],
        "reason": {}
    }

    debug["reason"] = {
        "phi": {
            "flag": phi_flag,
            "global": use_phi_global,
            "applied": phi_active,
            "reason": "OK" if phi_active else "SKIP"
        },
        "perm": {
            "flag": perm_flag,
            "global": use_perm_global,
            "applied": perm_active,
            "reason": "OK" if perm_active else "SKIP"
        }
    }

    debug["reason"] = reason

    if phi_active and phi_override:
        log_override["porosity"] = ensure_range(phi_override["porosity"])

    if perm_active and perm_override:
        log_override["permeability"] = ensure_range(perm_override["permeability"])

    final, final_debug = build_final_ranges_debug(
        sc,
        log_override,
        phi_active,
        perm_active
    )

    debug.update(final_debug)

    return final, debug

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

            st.subheader("➕ Create Scenario (Manual)")

            # =====================================================
            # FLUID SYSTEM (CORE SWITCH)
            # =====================================================
            fluid_system_ui = st.selectbox(
                "Fluid System",
                ["oil", "gas", "gas_oil"],
                help="Controls which parameters are active in scenario"
            )

            # =====================================================
            # FIELD VISIBILITY RULES
            # =====================================================
            is_oil = fluid_system_ui in ["oil", "gas_oil"]
            is_gas = fluid_system_ui in ["gas", "gas_oil"]

            # =====================================================
            # BASIC INFO
            # =====================================================
            name = st.text_input("Scenario Name", key="mc_sc_name")
            desc = st.text_area("Description (optional)")

            col1, col2 = st.columns(2)

            # =====================================================
            # RESERVOIR BLOCK (EXPANDABLE INSIDE COL1)
            # =====================================================
            with col1:
                with st.expander("🪨 Reservoir Parameters", expanded=False):
                    area = st.slider("Area (acres)", 500, 800, (600, 700))
                    thickness = st.slider("Thickness (ft)", 5, 20, (8, 12))
                    porosity = st.slider("Porosity", 0.1, 0.3, (0.12, 0.18))
                    sw = st.slider("Sw", 0.1, 0.5, (0.2, 0.3))
                    ntg = st.slider("NTG", 0.3, 1.0, (0.6, 0.8))
                    rf = st.slider("RF", 0.1, 0.6, (0.2, 0.4))

                    st.checkbox(
                        "Use Porosity from Log / Petrophysics (Flag)",
                        key="use_phi_checkbox_flag"
                    )

                    st.checkbox(
                        "Use Permeability from Log / Petrophysics (Flag)",
                        key="use_perm_checkbox_flag"
                    )

            # =====================================================
            # FLUID BLOCK (DYNAMIC)
            # =====================================================
            with col2:
                with st.expander("🛢️ Fluid", expanded=False):
                    api = rs = gas_sg = bo = bg = z = None

                    # -------------------------
                    # OIL PARAMETERS
                    # -------------------------
                    if is_oil:
                        api = st.slider("API", 20, 50, (28, 45))
                        rs = st.slider("Rs", 300, 1000, (500, 700))
                        gas_sg = st.slider("Gas SG", 0.5, 1.0, (0.6, 0.8))

                        use_bo = st.checkbox("Include Bo", value=False)
                        if use_bo:
                            bo = st.slider("Bo", 1.0, 2.0, (1.1, 1.4))
                    else:
                        use_bo = False

                    # -------------------------
                    # GAS PARAMETERS
                    # -------------------------
                    if is_gas:
                        bg = st.slider("Bg (Gas Formation Volume Factor)", 0.001, 0.01, (0.003, 0.006))
                        z = st.slider("Z Factor", 0.7, 1.2, (0.9, 1.1))

                    # -------------------------
                    # COMMON PARAMETERS
                    # -------------------------
                    temp = st.slider("Temp", 80, 200, (100, 140))

                    include_pressure = st.checkbox("Include Pressure")
                    pressure = st.slider("Pressure", 1000, 5000, (2500, 3500)) if include_pressure else None

            # =====================================================
            # FLOW PROPERTIES
            # =====================================================
            with st.expander("🛢️ Flow Properties (for qi calculation)"):

                permeability = st.slider("Permeability (mD)", 1, 1000, (50, 150))
                viscosity = st.slider("Viscosity (cp)", 0.1, 5.0, (1.0, 2.0))
                rw = st.slider("Well Radius (ft)", 0.1, 1.0, (0.25, 0.35))
                re = st.slider("Drainage Radius (ft)", 100, 2000, (500, 800))
                skin = st.slider("Skin Factor", -5.0, 10.0, (0.0, 5.0))

            # =====================================================
            # ADD SCENARIO
            # =====================================================
            if st.button("➕ Add Scenario"):

                if name:

                    scenario = {
                        "name": name,
                        "desc": desc,
                        "fluid_system": fluid_system_ui,

                        # =========================
                        # RESERVOIR
                        # =========================
                        "reservoir": {
                            "area": area,
                            "thickness": thickness,
                            "porosity": porosity,
                            "sw": sw,
                            "ntg": ntg,
                            "rf": rf,
                        },

                        # =========================
                        # FLUID (CLEAN CONDITIONAL)
                        # =========================
                        "fluid": {
                            "api": api,
                            "rs": rs,
                            "gas_sg": gas_sg,
                            "temp": temp,
                            "bo": bo,
                            "bg": bg,
                            "z": z
                        },

                        # =========================
                        # FLOW
                        # =========================
                        "flow": {
                            "permeability": permeability,
                            "viscosity": viscosity,
                            "rw": rw,
                            "re": re,
                            "skin": skin,
                        },

                        # =========================
                        # FLAGS
                        # =========================
                        "flags": {
                            "active": True,
                            "use_phi": st.session_state.get("use_phi_checkbox_flag", False),
                            "use_perm": st.session_state.get("use_perm_checkbox_flag", False),
                        }
                    }

                    if include_pressure:
                        scenario["pressure"] = pressure

                    st.session_state["scenarios"].append(scenario)
                    st.success("Scenario added!")
        else:
            st.subheader("📥 Upload Scenarios (Excel)")

            st.info("Download the template → fill the values → upload to the app")

            # 🔽 DOWNLOAD TEMPLATE
            template_file = generate_excel_template()

            st.download_button(
                label="⬇️ Download Excel Template",
                data=template_file,
                file_name="reservoir_template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            uploaded = st.file_uploader("Upload Scenario Excel", type=["xlsx"])

            if uploaded:

                new_scenarios = load_scenarios_excel(uploaded)
                st.session_state["scenarios"] = new_scenarios
                st.success(f"{len(new_scenarios)} scenarios loaded!")

        # =========================
        # SCENARIO TABLE (INTERACTIVE - UPGRADED)
        # =========================
        if st.session_state["scenarios"]:

            st.subheader("📋 Scenario Table (Editable)")

            scenarios = st.session_state["scenarios"]

            # =====================================================
            # SAFE FLATTEN (FIX LIST/TUPLE CRASH)
            # =====================================================
            def to_scalar(v):
                if v is None:
                    return None

                if isinstance(v, float) and np.isnan(v):
                    return None

                if isinstance(v, (list, tuple, np.ndarray)):
                    if len(v) == 0:
                        return None
                    v = v[0]

                try:
                    if v is None:
                        return None
                    if str(v).lower() == "nan":
                        return None
                    return float(v)
                except:
                    return None
            
            def safe_get(d, *keys):
                for k in keys:
                    if not isinstance(d, dict):
                        return None
                    d = d.get(k, None)
                    if d is None:
                        return None
                return d

            def flatten_scenario(s):

                return {
                    # identity
                    "name": s.get("name"),
                    "desc": s.get("desc"),
                    "fluid_system": s.get("fluid_system"),

                    # flags
                    "active": s.get("flags", {}).get("active", True),
                    "use_phi": s.get("flags", {}).get("use_phi", False),
                    "use_perm": s.get("flags", {}).get("use_perm", False),

                    # =========================
                    # RESERVOIR (SCALAR SAFE)
                    # =========================
                    "area": to_scalar(safe_get(s, "reservoir", "area")),
                    "thickness": to_scalar(safe_get(s, "reservoir", "thickness")),
                    "porosity": to_scalar(safe_get(s, "reservoir", "porosity")),
                    "sw": to_scalar(safe_get(s, "reservoir", "sw")),
                    "ntg": to_scalar(safe_get(s, "reservoir", "ntg")),
                    "rf": to_scalar(safe_get(s, "reservoir", "rf")),

                    # =========================
                    # FLUID
                    # =========================
                    "api": to_scalar(safe_get(s, "fluid", "api")),
                    "rs": to_scalar(safe_get(s, "fluid", "rs")),
                    "gas_sg": to_scalar(safe_get(s, "fluid", "gas_sg")),
                    "temp": to_scalar(safe_get(s, "fluid", "temp")),
                    "bo": to_scalar(safe_get(s, "fluid", "bo")),
                    "bg": to_scalar(safe_get(s, "fluid", "bg")),
                    "z": to_scalar(safe_get(s, "fluid", "z")),

                    # =========================
                    # FLOW
                    # =========================
                    "permeability": to_scalar(safe_get(s, "flow", "permeability")),
                    "viscosity": to_scalar(safe_get(s, "flow", "viscosity")),
                    "rw": to_scalar(safe_get(s, "flow", "rw")),
                    "re": to_scalar(safe_get(s, "flow", "re")),
                    "skin": to_scalar(safe_get(s, "flow", "skin")),
                }

            # =====================================================
            # BUILD DATAFRAME
            # =====================================================
            df_view = pd.DataFrame([flatten_scenario(s) for s in scenarios])

            df_view["delete"] = False

            # =====================================================
            # DATA EDITOR
            # =====================================================
            edited = st.data_editor(
                df_view,
                use_container_width=True,
                num_rows="fixed",
                key="scenario_editor",
                column_config={
                    "name": st.column_config.TextColumn("Scenario"),
                    "desc": st.column_config.TextColumn("Description"),
                    "fluid_system": st.column_config.SelectboxColumn(
                        "Fluid System",
                        options=["oil", "gas", "gas_oil"]
                    ),

                    # reservoir
                    "area": st.column_config.NumberColumn("Area"),
                    "thickness": st.column_config.NumberColumn("Thickness"),
                    "porosity": st.column_config.NumberColumn("Porosity"),
                    "sw": st.column_config.NumberColumn("Sw"),
                    "ntg": st.column_config.NumberColumn("NTG"),
                    "rf": st.column_config.NumberColumn("RF"),

                    # fluid
                    "api": st.column_config.NumberColumn("API"),
                    "rs": st.column_config.NumberColumn("Rs"),
                    "gas_sg": st.column_config.NumberColumn("Gas SG"),
                    "temp": st.column_config.NumberColumn("Temp"),
                    "bo": st.column_config.NumberColumn("Bo"),
                    "bg": st.column_config.NumberColumn("Bg"),
                    "z": st.column_config.NumberColumn("Z"),

                    # flow
                    "permeability": st.column_config.NumberColumn("Permeability"),
                    "viscosity": st.column_config.NumberColumn("Viscosity"),
                    "rw": st.column_config.NumberColumn("rw"),
                    "re": st.column_config.NumberColumn("re"),
                    "skin": st.column_config.NumberColumn("Skin"),

                    # flags
                    "active": st.column_config.CheckboxColumn("Active"),
                    "use_phi": st.column_config.CheckboxColumn("Use Log Porosity"),
                    "use_perm": st.column_config.CheckboxColumn("Use Log Permeability"),

                    "delete": st.column_config.CheckboxColumn("Delete"),
                }
            )

            # =====================================================
            # SYNC BACK (SAFE + INDEX-FREE)
            # =====================================================
            updated_scenarios = []

            for row in edited.to_dict("records"):

                if row["delete"]:
                    continue

                # safer mapping (avoid index mismatch bug)

                s = {}

                s["name"] = row["name"]
                s["desc"] = row["desc"]
                s["fluid_system"] = row["fluid_system"]

                s["reservoir"] = {
                    "area": row["area"],
                    "thickness": row["thickness"],
                    "porosity": row["porosity"],
                    "sw": row["sw"],
                    "ntg": row["ntg"],
                    "rf": row["rf"],
                }

                s["fluid"] = {
                    "api": row["api"],
                    "rs": row["rs"],
                    "gas_sg": row["gas_sg"],
                    "temp": row["temp"],
                    "bo": row["bo"],
                    "bg": row["bg"],
                    "z": row["z"],
                }

                s["flow"] = {
                    "permeability": row["permeability"],
                    "viscosity": row["viscosity"],
                    "rw": row["rw"],
                    "re": row["re"],
                    "skin": row["skin"],
                }

                s.setdefault("flags", {})
                s["flags"]["active"] = row["active"]
                s["flags"]["use_phi"] = safe_bool_int(row.get("use_phi"))
                s["flags"]["use_perm"] = safe_bool_int(row.get("use_perm"))

                updated_scenarios.append(s)

            st.session_state["scenarios"] = updated_scenarios

            # =====================================================
            # ACTIONS
            # =====================================================
            col1, col2, col3 = st.columns(3)

            with col1:
                scenario_names = [s["name"] for s in updated_scenarios]

                if scenario_names:
                    selected = st.selectbox(
                        "Select scenario",
                        scenario_names,
                        label_visibility="collapsed"
                    )
                else:
                    selected = None

            with col2:
                if st.button("🗑️ Delete Selected"):

                    st.session_state["scenarios"] = [
                        s for s, r in zip(updated_scenarios, edited.to_dict("records"))
                        if not r["delete"]
                    ]

                    st.session_state.pop("scenario_editor", None)
                    st.rerun()

            with col3:
                if st.button("💥 Clear All"):
                    st.session_state["scenarios"] = []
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
                    phi_col = st.selectbox("Select Porosity Curve", phi_cols, key="phi_curve_select")

                with col2:
                    method = st.radio("Porosity Method", ["Mean", "P50", "P10-P90 Range"], horizontal=True, key="phi_method_radio")

                use_interval = st.checkbox("Use Depth Interval", key="phi_use_interval")

                depth_range = None
                if use_interval and "DEPTH" in df_log.columns:
                    depth_range = st.slider(
                        "Depth Range",
                        float(df_log["DEPTH"].min()),
                        float(df_log["DEPTH"].max()),
                        (float(df_log["DEPTH"].min()), float(df_log["DEPTH"].max())),
                        key="phi_depth_range"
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
                    perm_col = st.selectbox("Select Permeability Curve", perm_cols, key="perm_curve_select")

                with col2:
                    method = st.radio(
                        "Permeability Method",
                        ["Mean", "P50", "P10-P90 Range"],
                        horizontal=True,
                        key="perm_method_radio"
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
                        ),
                        key="perm_depth_range"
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

        flags = sc.get("flags", {})

        final_ranges, mc_debug = resolve_scenario(
            sc,
            phi_override,
            perm_override,
            use_phi,
            use_perm
        )

        with st.expander(f"🧠 Debug: {sc_name}", expanded=False):

            # =========================
            # 1. SUMMARY TABLE (NEW)
            # =========================
            st.subheader("📋 Scenario Summary")

            summary_df = pd.DataFrame([{
                "Scenario": sc_name,
                "Use Phi": sc.get("flags", {}).get("use_phi", False),
                "Has Phi Override": phi_override is not None,
                "Use Perm": sc.get("flags", {}).get("use_perm", False),
                "Has Perm Override": perm_override is not None,
                "Applied Steps": " → ".join(mc_debug["applied"])
            }])

            st.dataframe(summary_df, use_container_width=True)

            # =========================
            # 2. SIDE BY SIDE INPUT
            # =========================
            st.subheader("🧪 Input vs Override")

            col1, col2, col3 = st.columns(3)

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

            with col3:
                st.subheader("Flag Debug")
                st.write({
                    "GLOBAL phi": use_phi,
                    "SCENARIO phi": sc["flags"]["use_phi"],
                    "FINAL phi active": mc_debug["reason"]["phi"]["active"],

                    "GLOBAL perm": use_perm,
                    "SCENARIO perm": sc["flags"]["use_perm"],
                    "FINAL perm active": mc_debug["reason"]["perm"]["active"],
                })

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

            final_ranges, _ = resolve_scenario(
                sc,
                phi_override,
                perm_override,
                use_phi,
                use_perm
            )

            if not final_ranges:
                st.error(f"{sc['name']} has empty parameter ranges")
                continue

            df_sc = run_monte_carlo(runs, final_ranges, {})

            df_sc["scenario"] = sc["name"]

            results.append(df_sc)

        df = pd.concat(results, ignore_index=True)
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