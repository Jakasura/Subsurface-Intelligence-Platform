import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Any, Optional, Dict, List
import numpy as np

# =========================================================
# CONSTANTS
# =========================================================
APP_STATE_KEY = "app_state"

LAS_TABS = [
    "well_info",
    "log_display",
    "petrophysics",
    "rock_physics",
    "crossplot",
    "data_table",
    "export",
    "geomechanics",
]

NON_LAS_TABS = [
    "home",
    "overview",
    "help_formula",
    "trajectory",
    "seismic",
]

DEPTH_KEYWORDS = [
    "dept",
    "depth",
    "md",
    "tvd",
    "tvdss",
    "hd",
    "holedepth",
    "measureddepth"
]

def detect_depth_column(df):

    if df is None or df.empty:
        return None

    # 🔥 CHECK INDEX FIRST
    if df.index.name:
        idx_name = df.index.name.lower()
        for keyword in DEPTH_KEYWORDS:
            if keyword in idx_name:
                return df.index.name

    cols_lower = {c.lower(): c for c in df.columns}

    for keyword in DEPTH_KEYWORDS:
        for c_lower, original in cols_lower.items():

            if keyword == c_lower:
                return original

            if keyword in c_lower:
                return original

    return None

def inherit_unit(new_col: str, source_col: str, suffix: str = ""):
    unit = get_unit(source_col)
    if unit:
        set_unit(new_col, unit)

# =========================================================
# INTERNAL HELPERS
# =========================================================
def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _empty_state() -> dict:
    return {
        "data": {
            "raw": pd.DataFrame(),          # original LAS dataframe
            "master": pd.DataFrame(),       # compiled dataframe for all LAS modules
            "clean": pd.DataFrame(),
            "views": {},                    # optional module-specific dataframe views
        },
        "data_masks": {
            "depth": [],   # list of interval masks
            "curve": []    # optional future use
        },
        "meta": {
            "las_file_uploaded": False,
            "file_name": None,
            "encoding": None,
            "las": None,
            "well_info": {},
            "curves_df": pd.DataFrame(),
            "depth_column": "DEPTH",
            "active_data_source": "none",
             "curve_unit_map": {},
        },
        "modules": {
            "las_tabs": LAS_TABS.copy(),
            "non_las_tabs": NON_LAS_TABS.copy(),
            "results": {},                  # per module cached results
        },
        "ui": {
            "active_tab": None,
            "active_subtab": {},
            "widget_values": {},
            "masking_enabled": True,
        },
        "registry": {
            "columns_added": [],
            "column_sources": {},           # {column_name: module_name}
            "column_metadata": {},
            "column_groups": {              # for easier traceability
                "uploaded": [],
                "conditioning": [],
                "petrophysics": [],
                "rock_physics": [],
                "geomechanics": [],
                "other": [],
            },
        },
        "calc_history": []
    }


def set_clean_df(df: pd.DataFrame):
    init_state()
    state = _get_state()
    state["data"]["clean"] = df.copy()

def get_clean_df(copy: bool = True):
    init_state()
    df = _get_state()["data"].get("clean", pd.DataFrame())
    return df.copy() if copy else df

def _ensure_state():
    if APP_STATE_KEY not in st.session_state:
        st.session_state[APP_STATE_KEY] = _empty_state()
    else:
        state = st.session_state[APP_STATE_KEY]

        # 🔥 PATCH missing keys (backward compatibility)
        if "data_masks" not in state:
            state["data_masks"] = {"depth": [], "curve": []}


def _get_state() -> dict:
    _ensure_state()
    return st.session_state[APP_STATE_KEY]

def get_state():
    return _get_state()

# =========================================================
# DEPTH MASK MANAGEMENT
# =========================================================
# internal helper (tidak mengganggu API lama)
def _normalize_curves(curves):
    """
    Backward-safe normalization:
    - None → ALL curves
    - list → dict
    - dict → unchanged
    """
    if curves is None:
        return None  # ALL curves

    if isinstance(curves, list):
        return {c: True for c in curves}

    if isinstance(curves, dict):
        return curves

    return None

def build_mask_label(curves, start=None, end=None):
    """
    UI label dengan depth info + curve context
    """

    # curve info
    if not curves:
        curve_part = "ALL CURVES"
    elif isinstance(curves, dict):
        active = [c for c, v in curves.items() if v]
        curve_part = " + ".join(active[:2]) + ("..." if len(active) > 2 else "")
    elif isinstance(curves, list):
        curve_part = " + ".join(curves[:2])
    else:
        curve_part = "ALL CURVES"

    # depth info
    if start is not None and end is not None:
        depth_part = f"{start:.1f}–{end:.1f}"
    else:
        depth_part = "NO DEPTH"

    return f"[{depth_part}] {curve_part}"


def add_depth_mask(start, end, curves=None, source="data_table"):
    init_state()
    state = _get_state()

    curve_map = _normalize_curves(curves)

    mask_id = f"mask_{len(state['data_masks']['depth']) + 1}"

    label = build_mask_label(curve_map, start, end)

    state["data_masks"]["depth"].append({
        "id": mask_id,
        "label": label,

        # metadata (IMPORTANT)
        "start": float(start),
        "end": float(end),

        "curves": curve_map,
        "source": source,

        # NEW: UI detail
        "meta": {
            "start": start,
            "end": end,
            "curve_count": len(curve_map) if curve_map else 0
        }
    })

    _log_history("ADD_MASK", {"id": mask_id, "label": label})
    return mask_id

def remove_mask(mask_id: str):
    init_state()
    state = _get_state()

    state["data_masks"]["depth"] = [
        m for m in state["data_masks"]["depth"]
        if m.get("id") != mask_id
    ]

    _log_history("REMOVE_MASK", {"id": mask_id})

def clear_masks():
    init_state()
    state = _get_state()

    state["data_masks"] = {
        "depth": [],
        "curve": []
    }

    _log_history("CLEAR_MASKS", {})

def apply_masks(df: pd.DataFrame) -> pd.DataFrame:
    init_state()
    state = _get_state()

    if df is None or df.empty:
        return df

    df_out = df.copy()

    depth_col = state["meta"].get("depth_column", "DEPTH")
    if depth_col not in df_out.columns:
        return df_out

    masks = state.get("data_masks", {}).get("depth", [])
    if not masks:
        return df_out

    cols = df_out.columns

    for m in masks:
        start = m.get("start")
        end = m.get("end")

        if start is None or end is None:
            continue

        depth_mask = df_out[depth_col].between(start, end)

        curves = _normalize_curves(m.get("curves"))

        # =====================================================
        # ALL CURVES MODE (SAFE)
        # =====================================================
        if curves is None:
            df_out.loc[depth_mask, cols] = pd.NA
            continue

        # =====================================================
        # SAFE DICT MODE
        # =====================================================
        if not isinstance(curves, dict):
            df_out.loc[depth_mask, cols] = pd.NA
            continue

        active_cols = [
            c for c, active in curves.items()
            if active and c in cols
        ]

        if not active_cols:
            continue

        df_out.loc[depth_mask, active_cols] = pd.NA

    return df_out

def get_masked_df(source="master", copy=True):
    """
    Global masked dataframe getter
    → dipakai semua tab
    """
    init_state()
    state = _get_state()

    df = get_df(source=source, copy=False)

    if df is None or df.empty:
        return pd.DataFrame()

    if not state["ui"].get("masking_enabled", True):
        return df.copy() if copy else df

    # apply masks globally
    df = apply_masks(df.copy())

    return df.copy() if copy else df

# =========================================================
# UNITS MANAGEMENT
# =========================================================
def set_unit(col_name: str, unit: str):
    init_state()
    _get_state()["meta"]["curve_unit_map"][col_name] = unit


def get_unit(col_name: str) -> str:
    init_state()
    return _get_state()["meta"]["curve_unit_map"].get(col_name, "")


def get_all_units() -> dict:
    init_state()
    return _get_state()["meta"]["curve_unit_map"]


def _log_history(action: str, detail: Optional[dict] = None):
    state = _get_state()
    state["calc_history"].append({
        "time": _now(),
        "action": action,
        "detail": detail or {}
    })


def _deduplicate_columns(df: pd.DataFrame) -> pd.DataFrame:
    if df is None:
        return pd.DataFrame()
    if df.empty:
        return df.copy()
    return df.loc[:, ~df.columns.duplicated()].copy()


def _make_unique_column_name(df: pd.DataFrame, col_name: str) -> str:
    if col_name not in df.columns:
        return col_name

    i = 1
    while f"{col_name}_{i}" in df.columns:
        i += 1
    return f"{col_name}_{i}"


def _series_equal_safe(a: pd.Series, b: pd.Series) -> bool:
    try:
        return a.reset_index(drop=True).equals(b.reset_index(drop=True))
    except Exception:
        return False


def _ensure_same_length(df_master: pd.DataFrame, df_new: pd.DataFrame) -> pd.DataFrame:
    if df_master.empty or df_new.empty:
        return df_new

    if len(df_master) != len(df_new):
        return df_new.reindex(df_master.index)

    return df_new

def build_col_name(base, method):
    return f"{base}_{method.replace(' ', '_')}"
    
def get_curve_list(numeric_only=False, exclude_depth=True):
    df = get_df()

    if numeric_only:
        df = df.select_dtypes(include="number")

    cols = df.columns.tolist()

    if exclude_depth:
        depth = get_meta("depth_column", "DEPT")
        cols = [c for c in cols if c != depth]

    return cols

def get_grouped_curve_options(exclude_depth=True):
    registry = get_registry()
    groups = registry.get("column_groups", {})

    depth_col = get_meta("depth_column", "DEPT")

    def clean(cols):
        if exclude_depth:
            return [c for c in cols if c != depth_col]
        return cols

    options = []
    mapping = [
        ("📂 LAS FILE", "uploaded"),
        ("🧼 DATA CONDITIONING", "conditioning"),
        ("🧪 PETROPHYSICS", "petrophysics"),
        ("🪨 ROCK PHYSICS / FRM", "rock_physics"),
        ("🧱 GEOMECHANICS", "geomechanics"),
        ("📦 OTHER", "other"),
    ]

    for label, key in mapping:
        cols = clean(groups.get(key, []))

        if cols:
            options.append(f"--- {label} ---")  # header dummy
            options.extend(cols)               # real values only

    return options

   
def get_grouped_curve_options_geomech(exclude_depth=True):
    registry = get_registry()
    groups = registry.get("column_groups", {})

    depth_col = get_meta("depth_column", "DEPT")

    def clean(cols):
        if exclude_depth:
            return [c for c in cols if c != depth_col]
        return cols

    ui_options = []
    valid_columns = []

    mapping = [
        ("📂 LAS FILE", "uploaded"),
        ("🧼 DATA CONDITIONING", "conditioning"),
        ("🧪 PETROPHYSICS", "petrophysics"),
        ("🪨 ROCK PHYSICS / FRM", "rock_physics"),
        ("🧱 GEOMECHANICS", "geomechanics"),
        ("📦 OTHER", "other"),
    ]

    for label, key in mapping:
        cols = clean(groups.get(key, []))

        if cols:
            ui_options.append(f"--- {label} ---")
            ui_options.extend(cols)
            valid_columns.extend(cols)

    return ui_options, valid_columns
    
def get_grouped_curve_options_crossplot(exclude_depth=True):
    registry = get_registry()
    groups = registry.get("column_groups", {})

    depth_col = get_meta("depth_column", "DEPT")

    def clean(cols):
        if exclude_depth:
            return [c for c in cols if c != depth_col]
        return cols

    display_options = []
    value_options = []

    mapping = [
        ("📂 LAS FILE", "uploaded"),
        ("🧼 DATA CONDITIONING", "conditioning"),
        ("🧪 PETROPHYSICS", "petrophysics"),
        ("🪨 ROCK PHYSICS / FRM", "rock_physics"),
        ("🧱 GEOMECHANICS", "geomechanics"),
        ("📦 OTHER", "other"),
    ]

    for label, key in mapping:
        cols = clean(groups.get(key, []))

        if cols:
            display_options.append(f"--- {label} ---")
            display_options.extend(cols)

            value_options.extend(cols)

    return display_options, value_options

# =========================================================
# INIT
# =========================================================
def init_state():
    _ensure_state()


# =========================================================
# TAB HELPERS
# =========================================================
def is_las_tab(tab_name: str) -> bool:
    init_state()
    return tab_name in _get_state()["modules"]["las_tabs"]


def is_non_las_tab(tab_name: str) -> bool:
    init_state()
    return tab_name in _get_state()["modules"]["non_las_tabs"]


def get_las_tabs() -> List[str]:
    init_state()
    return _get_state()["modules"]["las_tabs"]


def get_non_las_tabs() -> List[str]:
    init_state()
    return _get_state()["modules"]["non_las_tabs"]


# =========================================================
# LAS STATUS
# =========================================================
def has_las_data() -> bool:
    init_state()
    state = _get_state()
    df = state["data"]["master"]
    return state["meta"]["las_file_uploaded"] and isinstance(df, pd.DataFrame) and not df.empty


def require_las() -> bool:
    return has_las_data()


# =========================================================
# DATAFRAME ACCESS
# =========================================================
# def get_df(copy: bool = True) -> pd.DataFrame:
#     init_state()
#     df = _get_state()["data"]["master"]

#     if df is None:
#         return pd.DataFrame()

#     # 🔥 HARD CLEAN GLOBAL
#     df = df.loc[:, ~df.columns.duplicated()].copy()

#     return df.copy() if copy else df

def get_df(source="active", copy=True, apply_mask=True):
    init_state()
    state = _get_state()

    if source == "raw":
        df = state["data"]["raw"]
    elif source == "clean":
        df = state["data"].get("clean", pd.DataFrame())
    else:
        df = state["data"]["master"]

    if df is None:
        return pd.DataFrame()

    df = df.loc[:, ~df.columns.duplicated()].copy()

    # 🔥 APPLY GLOBAL MASK HERE
    if apply_mask:
        df = apply_masks(df)

    return df.copy() if copy else df

def get_raw_df(copy: bool = True) -> pd.DataFrame:
    init_state()
    df = _get_state()["data"]["raw"]
    return df.copy() if copy else df


def get_log_df(depth_col: Optional[str] = None) -> pd.DataFrame:
    init_state()
    state = _get_state()
    df = state["data"]["master"].copy()

    if df.empty:
        return df

    if depth_col is None:
        depth_col = state["meta"].get("depth_column", "DEPT")

    if depth_col in df.columns:
        return df.set_index(depth_col, drop=True)

    return df


# =========================================================
# LOAD WELL DATA
# =========================================================
def load_las_to_state(
    df: pd.DataFrame,
    las_obj: Any = None,
    file_name: Optional[str] = None,
    encoding: Optional[str] = None,
    well_info: Optional[Dict[str, Any]] = None,
    curves_df: Optional[pd.DataFrame] = None,
    depth_col: str = "DEPTH",
    source: str = "las_upload",
    curve_unit_map: Optional[Dict[str, str]] = None,
):
    """
    Main entry point from sidebar LAS uploader.
    This replaces scattered st.session_state assignments.
    """
    init_state()

    if df is None:
        df = pd.DataFrame()

    df = _deduplicate_columns(df)

    state = _get_state()
    state["meta"]["las_file_uploaded"] = not df.empty
    state["meta"]["file_name"] = file_name
    state["meta"]["encoding"] = encoding
    state["meta"]["las"] = las_obj
    state["meta"]["well_info"] = well_info or {}
    if isinstance(curves_df, pd.DataFrame):
        curves_df = curves_df.copy()
        required_cols = [
            "Mnemonic",
            "Unit",
            "Description"
        ]

        for col in required_cols:
            if col not in curves_df.columns:
                curves_df[col] = ""

        curves_df = curves_df[required_cols]
        curves_df["Mnemonic"] = (
            curves_df["Mnemonic"]
            .astype(str)
            .str.strip()
        )

        curves_df["Unit"] = (
            curves_df["Unit"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        curves_df["Description"] = (
            curves_df["Description"]
            .fillna("")
            .astype(str)
            .replace(
                {
                    "nan":"",
                    "None":""
                }
            )
            .str.strip()
        )
    else:
        curves_df = pd.DataFrame(
            columns=[
                "Mnemonic",
                "Unit",
                "Description"
            ]
        )

    state["meta"]["curves_df"] = curves_df.copy()
    curve_info = {}
    for _, row in curves_df.iterrows():
        mnemonic = str(
            row["Mnemonic"]
        ).strip()

        if not mnemonic:
            continue

        curve_info[mnemonic] = {
            "unit": str(
                row.get("Unit", "")
            ).strip(),

            "descr": str(
                row.get("Description", "")
            ).strip()
        }

    state["meta"]["curve_info"] = curve_info
    state["meta"]["curve_unit_map"] = (curve_unit_map or {})
    df = _deduplicate_columns(df)
    depth_col = detect_depth_column(df)

    if depth_col:
        if depth_col != "DEPTH":
            df = df.rename(columns={depth_col: "DEPTH"})
        depth_col = "DEPTH"
    else:
        st.warning("No depth column detected")
        depth_col = None

    state = _get_state()

    state["data"]["raw"] = df.copy()
    state["data"]["master"] = df.copy()


    state["meta"]["depth_column"] = depth_col
    state["meta"]["active_data_source"] = source

    state["registry"]["columns_added"] = list(df.columns)
    state["registry"]["column_sources"] = {col: source for col in df.columns}
    state["registry"]["column_groups"]["petrophysics"] = []
    state["registry"]["column_groups"]["rock_physics"] = []
    state["registry"]["column_groups"]["geomechanics"] = []
    state["registry"]["column_groups"]["other"] = []

    cols = list(df.columns)
    cols = [c for c in cols if c.upper() != "DEPTH"]

    state["registry"]["column_groups"]["uploaded"] = cols

    _log_history(
        action="LOAD_LAS",
        detail={
            "source": source,
            "file_name": file_name,
            "encoding": encoding,
            "rows": int(df.shape[0]),
            "cols": int(df.shape[1]),
            "depth_col": depth_col,
        }
    )


# =========================================================
# SET / RESET MASTER DATA
# =========================================================
def set_df(df: pd.DataFrame, source: str = "manual", as_raw: bool = False):
    init_state()

    if df is None:
        df = pd.DataFrame()

    df = _deduplicate_columns(df)

    state = _get_state()
    state["data"]["master"] = df.copy()

    if as_raw:
        state["data"]["raw"] = df.copy()

    state["meta"]["las_file_uploaded"] = not df.empty

    for col in df.columns:
        state["registry"]["column_sources"].setdefault(col, source)
        if col not in state["registry"]["columns_added"]:
            state["registry"]["columns_added"].append(col)

    _log_history(
        action="SET_DF",
        detail={
            "source": source,
            "rows": int(df.shape[0]),
            "cols": int(df.shape[1]),
            "as_raw": as_raw,
        }
    )


# =========================================================
# MERGE CALC RESULTS INTO MASTER
# =========================================================
def merge_df(
    df_new: pd.DataFrame,
    source: str = "calculation",
    overwrite: bool = False,
    skip_identical: bool = True,
    allow_row_mismatch: bool = False,
):
    """
    Merge calculation results into master dataframe.

    Main behavior:
    - all LAS-based module outputs compiled into one master dataframe
    - no deletion of old columns
    - duplicate names handled safely
    """
    init_state()

    if df_new is None or df_new.empty:
        _log_history("MERGE_SKIPPED", {"source": source, "reason": "empty_input"})
        return {"added": [], "updated": [], "skipped": [], "renamed": {}}

    state = _get_state()
    df_master = state["data"]["master"]
    df_new = _deduplicate_columns(df_new)

    if not allow_row_mismatch:
        df_new = _ensure_same_length(df_master, df_new)

    if df_master.empty:
        state["data"]["master"] = df_new.copy()
        for col in df_new.columns:
            state["registry"]["column_sources"][col] = source
            if col not in state["registry"]["columns_added"]:
                state["registry"]["columns_added"].append(col)
        _assign_columns_to_group(list(df_new.columns), source)

        _log_history("MERGE_INIT", {
            "source": source,
            "added": list(df_new.columns)
        })
        return {"added": list(df_new.columns), "updated": [], "skipped": [], "renamed": {}}

    added = []
    updated = []
    skipped = []
    renamed = {}

    for col in df_new.columns:
        new_series = df_new[col]

        if col not in df_master.columns:
            # ALIGN by index (AMAN)
            df_master[col] = new_series.reindex(df_master.index)
            added.append(col)
            state["registry"]["column_sources"][col] = source
            if col not in state["registry"]["columns_added"]:
                state["registry"]["columns_added"].append(col)
            continue

        old_series = df_master[col]

        if skip_identical and _series_equal_safe(old_series, new_series):
            skipped.append(col)
            continue

        if overwrite:
            # ALIGN by index (AMAN)
            df_master[col] = new_series.reindex(df_master.index)
            updated.append(col)
            state["registry"]["column_sources"][col] = source
        else:
            unique_col = _make_unique_column_name(df_master, col)
            df_master[unique_col] = new_series.reindex(df_master.index)
            added.append(unique_col)
            renamed[col] = unique_col
            state["registry"]["column_sources"][unique_col] = source
            if unique_col not in state["registry"]["columns_added"]:
                state["registry"]["columns_added"].append(unique_col)

    df_master = _deduplicate_columns(df_master)
    state["data"]["master"] = df_master.copy()

    _assign_columns_to_group(added + updated, source)

    _log_history(
        action="MERGE",
        detail={
            "source": source,
            "incoming_columns": list(df_new.columns),
            "added": added,
            "updated": updated,
            "skipped": skipped,
            "renamed": renamed,
            "overwrite": overwrite,
        }
    )

    return {
        "added": added,
        "updated": updated,
        "skipped": skipped,
        "renamed": renamed
    }


def _assign_columns_to_group(columns: List[str], source: str):
    state = _get_state()

    if "petrophysics" in source.lower():
        group = "petrophysics"
    elif "rock" in source.lower() or "frm" in source.lower():
        group = "rock_physics"
    elif "geomechanics" in source.lower():
        group = "geomechanics"
    # elif source == "las_upload":
    #     group = "uploaded"
    elif source in [
        "las_upload",
        "excel_upload",
        "csv_upload",
        "cloud_upload"
    ]:
        group = "uploaded"
    elif source == "data_conditioning":
        group = "conditioning"
    else:
        group = "other"

    for col in columns:
        if col not in state["registry"]["column_groups"][group]:
            state["registry"]["column_groups"][group].append(col)

def get_column_metadata(col_name: str) -> dict:
    init_state()
    return (
        _get_state()["registry"]
        .get("column_metadata", {})
        .get(col_name, {})
    )

def set_column_metadata(col_name: str, metadata: dict):
    init_state()

    state = _get_state()

    if "column_metadata" not in state["registry"]:
        state["registry"]["column_metadata"] = {}

    state["registry"]["column_metadata"][col_name] = metadata

# =========================================================
# ADD / DELETE COLUMN
# =========================================================
def add_column(
    col_name,
    data,
    source="calculation",
    overwrite=False,
    unit=None,
    metadata=None,
):
    init_state()

    df_master = get_df(copy=False)

    if df_master is None or df_master.empty:
        return None

    # data = pd.Series(data).reindex(df_master.index)

    # preserve row order
    if len(data) != len(df_master):
        raise ValueError(
            f"Length mismatch: "
            f"data={len(data)} "
            f"master={len(df_master)}"
        )

    data = pd.Series(
        np.asarray(data),
        index=df_master.index
    )

    df_new = pd.DataFrame({col_name: data})

    # 🔥 SET UNIT AWAL (SEBELUM MERGE)
    if unit:
        set_unit(col_name, unit)

    result = merge_df(
        df_new,
        source=source,
        overwrite=overwrite,
        skip_identical=False
    )

    # HANDLE RENAME
    final_col = None
    if result["added"]:
        final_col = result["added"][0]
    elif result["updated"]:
        final_col = result["updated"][0]
    else:
        final_col = col_name

    # 🔥 FIX: kalau rename terjadi → copy unit ke nama baru
    if unit and final_col != col_name:
        set_unit(final_col, unit)

    # =========================
    # SAVE METADATA
    # =========================
    if metadata:
        state = _get_state()

        if "column_metadata" not in state["registry"]:
            state["registry"]["column_metadata"] = {}

        state["registry"]["column_metadata"][final_col] = metadata

    return final_col

def delete_columns(col_names: list[str]):
    init_state()
    state = _get_state()
    df_master = state["data"]["master"]

    if df_master.empty:
        return

    for col_name in col_names:
        if col_name in df_master.columns:
            df_master = df_master.drop(columns=[col_name])

            state["registry"]["column_sources"].pop(col_name, None)

            if col_name in state["registry"]["columns_added"]:
                state["registry"]["columns_added"].remove(col_name)

            for _, cols in state["registry"]["column_groups"].items():
                if col_name in cols:
                    cols.remove(col_name)

    state["data"]["master"] = df_master

    _log_history("DELETE_COLUMNS", {"columns": col_names})


# =========================================================
# META
# =========================================================
def set_meta(key: str, value: Any):
    init_state()
    _get_state()["meta"][key] = value
    _log_history("SET_META", {"key": key})


def get_meta(key: str, default=None):
    init_state()
    return _get_state()["meta"].get(key, default)


# =========================================================
# RESULTS CACHE
# =========================================================
def set_result(module: str, name: str, value: Any):
    init_state()
    state = _get_state()
    if module not in state["modules"]["results"]:
        state["modules"]["results"][module] = {}
    state["modules"]["results"][module][name] = value
    _log_history("SET_RESULT", {"module": module, "name": name})


def get_result(module: str, name: str, default=None):
    init_state()
    return _get_state()["modules"]["results"].get(module, {}).get(name, default)


def clear_results(module: Optional[str] = None):
    init_state()
    state = _get_state()

    if module is None:
        state["modules"]["results"] = {}
        _log_history("CLEAR_RESULTS_ALL", {})
    else:
        state["modules"]["results"][module] = {}
        _log_history("CLEAR_RESULTS_MODULE", {"module": module})


# =========================================================
# UI CACHE
# =========================================================
def set_ui_state(key: str, value: Any):
    init_state()
    _get_state()["ui"]["widget_values"][key] = value


def get_ui_state(key: str, default=None):
    init_state()
    return _get_state()["ui"]["widget_values"].get(key, default)


def set_active_tab(tab_name: str):
    init_state()
    _get_state()["ui"]["active_tab"] = tab_name


def get_active_tab(default=None):
    init_state()
    return _get_state()["ui"].get("active_tab", default)


# =========================================================
# VIEWS
# =========================================================
def set_view(name: str, df: pd.DataFrame):
    init_state()
    _get_state()["data"]["views"][name] = _deduplicate_columns(df)
    _log_history("SET_VIEW", {"name": name})


def get_view(name: str, default=None):
    init_state()
    return _get_state()["data"]["views"].get(name, default)


# =========================================================
# REGISTRY / HISTORY
# =========================================================
def get_registry() -> dict:
    init_state()
    return _get_state()["registry"]


def get_history() -> list:
    init_state()
    return _get_state()["calc_history"]


def clear_history():
    init_state()
    _get_state()["calc_history"] = []
    _log_history("CLEAR_HISTORY", {})


# =========================================================
# RESET
# =========================================================
def clear_all():
    st.session_state[APP_STATE_KEY] = _empty_state()


def clear_las_only():
    init_state()
    state = _get_state()

    state["data"]["raw"] = pd.DataFrame()
    state["data"]["master"] = pd.DataFrame()
    state["data"]["views"] = {}

    state["meta"]["las_file_uploaded"] = False
    state["meta"]["file_name"] = None
    state["meta"]["encoding"] = None
    state["meta"]["las"] = None
    state["meta"]["well_info"] = {}
    state["meta"]["curves_df"] = pd.DataFrame()
    state["meta"]["active_data_source"] = "none"

    state["modules"]["results"] = {}
    state["registry"]["columns_added"] = []
    state["registry"]["column_sources"] = {}
    state["registry"]["column_groups"] = {
        "uploaded": [],
        "petrophysics": [],
        "rock_physics": [],
        "geomechanics": [],
        "other": [],
    }

    state["ui"]["widget_values"] = {}
    state["ui"]["active_subtab"] = {}
    state["ui"]["active_tab"] = None
    
    _log_history("CLEAR_LAS_ONLY", {})

def get_master_df_safe() -> pd.DataFrame:
    init_state()
    df = _get_state()["data"]["master"]
    if df is None or not isinstance(df, pd.DataFrame):
        return pd.DataFrame()
    return df.copy()

def get_unit_flexible(curve_name: str) -> str:
    unit_map = get_meta("curve_unit_map", {})

    def norm(s):
        return s.strip().upper().replace(".", "").replace("_", "")

    target = norm(curve_name)

    for k, v in unit_map.items():
        if norm(k) == target:
            return v

    return ""

def normalize_depth_to_depth(name: str) -> str:
    name = name.strip().upper().replace(".", "").replace("_", "")

    aliases = {
        "DEPT": "DEPTH",
        "DEP": "DEPTH",
        "MD": "DEPTH",
        "HD": "DEPTH",
        "HOLEDEPTH": "DEPTH",
        "TVD": "DEPTH",
        "TVDSS": "DEPTH",
        "DEPTH": "DEPTH",
    }

    return aliases.get(name, name)

# =========================================================
# DEBUG
# =========================================================
def debug_panel(location: str = "sidebar"):
    init_state()
    state = _get_state()
    df = state["data"]["master"]
    raw_df = state["data"]["raw"]

    target = st.sidebar if location == "sidebar" else st

    target.markdown("## 🐞 State Manager Debug")
    target.write("### LAS Uploaded")
    target.write(state["meta"]["las_file_uploaded"])

    target.write("### File")
    target.write(state["meta"]["file_name"])

    target.write("### Master Shape")
    target.write(df.shape)

    target.write("### Raw Shape")
    target.write(raw_df.shape)

    target.write("### Column Sources")
    target.write(state["registry"]["column_sources"])

    target.write("### Column Groups")
    target.write(state["registry"]["column_groups"])

    target.write("### Results Modules")
    target.write(list(state["modules"]["results"].keys()))

    unit_map = state["meta"].get("curve_unit_map", {})

    if unit_map:
        target.write("### Units Table")
        target.dataframe(
            pd.DataFrame({
                "Curve": list(unit_map.keys()),
                "Unit": list(unit_map.values())
            }),
            use_container_width=True
        )
    else:
        target.write("No units defined")

    target.write("### History")
    hist = state["calc_history"]
    if hist:
        target.dataframe(pd.DataFrame(hist), use_container_width=True)
    else:
        target.write("No history yet.")