import streamlit as st
import pandas as pd
import re

# ======================================================
# SMART COLUMN PARSER (NAME + UNIT SEPARATION)
# ======================================================
def _split_name_unit(col):

    col = str(col).strip().lower()

    # md(ft), incl(deg)
    m = re.match(r"([a-z0-9_]+)\((.+?)\)", col)
    if m:
        name = m.group(1).strip()
        unit = m.group(2).strip()
        return name, unit

    # md_ft or md-ft fallback
    m = re.match(r"([a-z0-9_]+)[_\-]([a-z]+)$", col)
    if m:
        return m.group(1), m.group(2)

    return col, None


# ======================================================
# MAIN CLEAN FUNCTION (UPGRADED)
# ======================================================
def _clean_columns(df):

    # -----------------------------
    # 1. FLATTEN MULTIINDEX
    # -----------------------------
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [
            "_".join(map(str, c)).lower()
            for c in df.columns
        ]
    else:
        df.columns = df.columns.astype(str)

    # -----------------------------
    # 2. BASIC NORMALIZATION
    # -----------------------------
    df.columns = (
        pd.Index(df.columns)
        .str.strip()
        .str.lower()
        .str.replace(" ", "", regex=False)
        .str.replace("-", "", regex=False)
    )

    # -----------------------------
    # 3. SPLIT NAME + UNIT
    # -----------------------------
    rename_map = {}
    unit_map = {}

    for c in df.columns:

        name, unit = _split_name_unit(c)

        rename_map[c] = name

        # store unit per logical column
        if unit:
            unit_map[name] = unit

    df = df.rename(columns=rename_map)

    # -----------------------------
    # 4. ALIAS SYSTEM (YOUR ORIGINAL)
    # -----------------------------
    column_aliases = {

        # depth
        "mdft": "md",
        "mdm": "md",
        "md": "md",
        "measureddepth": "md",

        "tvdft": "tvd",
        "tvdm": "tvd",
        "tvd": "tvd",
        "trueverticaldepth": "tvd",
        "tvdss": "tvdss",

        # position
        "dispnsft": "dispns",
        "dispns": "dispns",
        "ns": "dispns",
        "localnorthing": "dispns",
        "Local Northing": "dispns",
        "northing": "northing",
        "yoffset": "y",
        "vsec": "vsec",

        "dispewft": "dispew",
        "dispew": "dispew",
        "localeasting": "dispew",
        "Local Easting": "dispew",
        "ew": "dispew",
        "easting": "easting",
        "xoffset": "x",

        # angles
        "incldega": "inclination",
        "incdeg": "inclination",
        "inc": "inclination",
        "incl": "inclination",

        "azidega": "azimuth",
        "azideg": "azimuth",
        "azi": "azimuth",
        "azimgrid": "azimuth",
    }

    df = df.rename(columns=column_aliases)

    # -----------------------------
    # 5. MERGE UNIT INFO SAFELY
    # -----------------------------
    if "column_units" not in df.attrs:
        df.attrs["column_units"] = {}

    df.attrs["column_units"].update(unit_map)

    # -----------------------------
    # 6. OPTIONAL: GLOBAL UNIT GUESS
    # -----------------------------
    detected_unit = None

    for u in unit_map.values():
        if u in ["ft", "feet"]:
            detected_unit = "ft"
        elif u in ["m", "meter", "meters"]:
            detected_unit = "m"

    df.attrs["detected_unit"] = detected_unit

    return df

# ======================================================
# LOAD TRAJECTORY (MULTI SUPPORT)
# ======================================================
def load_trajectory_data(files):
    if files is None:
        return None

    if not isinstance(files,list):
        files=[files]

    traj_dict={}
    for i,f in enumerate(files):
        try:
            name=f.name.rsplit(".",1)[0]
            if f.name.lower().endswith(".csv"):
                df = pd.read_csv(f, sep=None, engine="python")
            elif f.name.lower().endswith(".xlsx"):
                df=pd.read_excel(f)
            else:
                st.warning(f"{f.name} unsupported format")
                continue

            df=_clean_columns(df)

            if name in traj_dict:
                name=f"{name}_{i}"
            traj_dict[name]=df

        except Exception as e:
            st.warning(f"{f.name} failed: {e}")

    if len(traj_dict)==0:
        return None

    if len(traj_dict)==1:
        return list(traj_dict.values())[0]

    return traj_dict