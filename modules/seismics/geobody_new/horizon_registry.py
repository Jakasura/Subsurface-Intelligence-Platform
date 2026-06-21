import streamlit as st
import numpy as np
import pandas as pd


def dataframe_to_grid(df):

    """
    Convert horizon dataframe:

    INLINE
    CROSSLINE
    TWT_MS

    menjadi grid array
    """

    il = np.sort(df["INLINE"].unique())
    xl = np.sort(df["CROSSLINE"].unique())


    grid = np.full(
        (len(il), len(xl)),
        np.nan
    )


    il_map = {
        v: i
        for i, v in enumerate(il)
    }

    xl_map = {
        v: i
        for i, v in enumerate(xl)
    }


    for _, row in df.iterrows():

        i = il_map[row["INLINE"]]
        j = xl_map[row["CROSSLINE"]]

        grid[i, j] = row["TWT_MS"]


    return grid



def normalize_horizon(name, source, data):

    result = None


    # =====================================
    # RGT FORMAT
    # =====================================

    if (
        isinstance(data, dict)
        and "twt_ms" in data
    ):

        result = {
            "id": name,
            "source": source,
            "inline": data["inline"],
            "crossline": data["crossline"],
            "twt_ms": data["twt_ms"]
        }



    # =====================================
    # UPLOADER FORMAT
    # =====================================

    elif (
        isinstance(data, dict)
        and "data" in data
    ):

        df = data["data"]


        if isinstance(df, pd.DataFrame):

            grid = dataframe_to_grid(df)

            result = {
                "id": name,
                "source": source,

                "inline":
                    np.sort(
                        df["INLINE"].unique()
                    ),

                "crossline":
                    np.sort(
                        df["CROSSLINE"].unique()
                    ),

                "twt_ms": grid
            }



    return result




def get_available_horizons_3d():

    horizons = []


    # =====================================
    # UPLOADER
    # =====================================

    uploader = st.session_state.get(
        "horizon_3d_data",
        {}
    )


    if isinstance(uploader, dict):

        for name, item in uploader.items():

            hz = normalize_horizon(
                name,
                "Data Uploader",
                item
            )

            if hz is not None:
                horizons.append(hz)



    # =====================================
    # RGT
    # =====================================

    rgt = st.session_state.get(
        "rgt_horizon_3d",
        {}
    )


    if isinstance(rgt, dict):

        for name, item in rgt.items():

            hz = normalize_horizon(
                name,
                "RGT",
                item
            )

            if hz is not None:
                horizons.append(hz)



    return horizons