from io import BytesIO
import pandas as pd
def safe_bool(v):
    if v is None:
        return False
    if isinstance(v, float) and np.isnan(v):
        return False
    return bool(v)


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