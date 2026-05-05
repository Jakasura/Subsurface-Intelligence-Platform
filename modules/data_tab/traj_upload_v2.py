import streamlit as st
import pandas as pd

# ======================================================
# CLEAN COLUMN NAMES + AUTO UNIT
# ======================================================
def _clean_columns(df):

    # flatten multi header
    if isinstance(df.columns,pd.MultiIndex):

        df.columns=[
            "_".join(map(str,c)).lower()
            for c in df.columns
        ]

    else:

        df.columns=df.columns.astype(str)


    # normalize
    df.columns=(
        pd.Index(df.columns)
        .str.strip()
        .str.lower()
        .str.replace(" ","")
        .str.replace("(","",regex=False)
        .str.replace(")","",regex=False)
        .str.replace("-","")
    )


    column_aliases = {

        # depth
        "mdft":"md",
        "mdm":"md",
        "md":"md",
        "measureddepth":"md",

        "tvdft":"tvd",
        "tvdm":"tvd",
        "tvd":"tvd",
        "trueverticaldepth":"tvd",
        "tvdss":"tvdss",

        # position
        "dispnsft":"dispns",
        "dispns":"dispns",
        "ns":"dispns",
        "northing":"northing",
        "yoffset":"y",
        "vsec":"vsec",

        "dispewft":"dispew",
        "dispew":"dispew",
        "ew":"dispew",
        "easting":"easting",
        "xoffset":"x",

        # angles
        "incldega":"inclination",
        "incdeg":"inclination",
        "inc":"inclination",
        "incl":"inclination",

        "azidega":"azimuth",
        "azideg":"azimuth",
        "azi":"azimuth",
        "azimgrid":"azimuth",
    }


    detected_unit=None
    rename_map={}
    for c in df.columns:
        if c in column_aliases:
            rename_map[c]=column_aliases[c]


        # detect unit
        if c.endswith("ft"):

            detected_unit="ft"

        if c.endswith("m"):

            detected_unit="m"


    df=df.rename(columns=rename_map)

    # simpan info unit di metadata
    df.attrs["detected_unit"]=detected_unit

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