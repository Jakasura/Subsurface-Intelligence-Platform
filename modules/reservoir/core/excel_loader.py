from io import BytesIO
import pandas as pd

def safe_bool_int(v):

    if pd.isna(v):
        return False

    if v in [True, 1, "1", "true", "TRUE"]:
        return True

    if v in [False, 0, "0", "false", "FALSE", None]:
        return False

    try:
        return bool(int(v))
    except:
        return False

def ensure_range(vmin, vmax=None):

    # =========================
    # BOTH NONE
    # =========================
    if vmin is None and vmax is None:
        return None

    # =========================
    # vmax omitted
    # =========================
    if vmax is None:

        # tuple/list
        if isinstance(vmin, (list, tuple)):

            if len(vmin) == 0:
                return None

            if len(vmin) == 1:
                a = vmin[0]

                if a is None or pd.isna(a):
                    return None

                return (float(a), float(a))

            if len(vmin) == 2:
                a, b = vmin

                if a is None or b is None:
                    return None

                if pd.isna(a) or pd.isna(b):
                    return None

                return (float(a), float(b))

        # scalar
        if pd.isna(vmin):
            return None

        return (float(vmin), float(vmin))

    # =========================
    # explicit min/max
    # =========================
    if vmin is None or vmax is None:
        return None

    if pd.isna(vmin) or pd.isna(vmax):
        return None

    return (float(vmin), float(vmax))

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
                "area": ensure_range(row["area_min"], row["area_max"]),
                "thickness": ensure_range(row["thickness_min"], row["thickness_max"]),
                "porosity": ensure_range(row["porosity_min"], row["porosity_max"]),
                "sw": ensure_range(row["sw_min"], row["sw_max"]),
                "ntg": ensure_range(row["ntg_min"], row["ntg_max"]),
                "rf": ensure_range(row["rf_min"], row["rf_max"]),
            },

            # =========================
            # FLOW
            # =========================
            "flow": {
                "permeability": ensure_range(row["permeability_min"], row["permeability_max"]),
                "viscosity": ensure_range(row["viscosity_min"], row["viscosity_max"]),
                "rw": ensure_range(row["rw_min"], row["rw_max"]),
                "re": ensure_range(row["re_min"], row["re_max"]),
                "skin": ensure_range(row.get("skin_min", 0), row.get("skin_max", 0)),
            },

            "flags": {
                "use_phi": safe_bool_int(row.get("use_phi")),
                "use_perm": safe_bool_int(row.get("use_perm")),
                "active": safe_bool_int(row.get("active", 1)),
            }
        }

        # =========================
        # FLUID (DYNAMIC)
        # =========================
        fluid_block = {}

        # =========================
        # OIL / GAS-OIL
        # =========================
        if fluid in ["oil", "gas_oil"]:
            fluid_block.update({
                "api": ensure_range(row["api_min"], row["api_max"]),
                "rs": ensure_range(row["rs_min"], row["rs_max"]),
                "gas_sg": ensure_range(row["gas_sg_min"], row["gas_sg_max"]),
                "bo": ensure_range(row["bo_min"], row["bo_max"]),
            })

        # =========================
        # GAS / GAS-OIL
        # =========================
        if fluid in ["gas", "gas_oil"]:
            fluid_block.update({
                "bg": ensure_range(row["bg_min"], row["bg_max"]),
                "z": ensure_range(row["z_min"], row["z_max"]),
            })

        # =========================
        # COMMON
        # =========================
        fluid_block.update({
            "temp": ensure_range(row["temp_min"], row["temp_max"]),
        })

        scenario["fluid"] = fluid_block

        # pressure optional
        if (
            "pressure_min" in df.columns and
            "pressure_max" in df.columns and
            pd.notna(row.get("pressure_min")) and
            pd.notna(row.get("pressure_max"))
        ):
            scenario["fluid"]["pressure"] = (
                float(row["pressure_min"]),
                float(row["pressure_max"])
            )

        scenarios.append(scenario)

    return scenarios