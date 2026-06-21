import streamlit as st
import pandas as pd

def load_trajectory_data(file_or_df=None):
    if isinstance(file_or_df, pd.DataFrame):
        df = file_or_df.copy()
    elif file_or_df is not None:
        df = pd.read_csv(file_or_df)
    else:
        st.warning("No trajectory data provided.")
        return None

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = ["_".join(map(str, col)).lower() for col in df.columns]
    else:
        df.columns = df.columns.astype(str)

    df.columns = (
        pd.Index(df.columns)
        .str.strip()
        .str.lower()
        .str.replace(" ", "")
        .str.replace("(", "", regex=False)
        .str.replace(")", "", regex=False)
    )

    column_aliases = {
        "mdft": "md",
        "tvdft": "tvd",
        "dispnsft": "y",
        "dispewft": "x",
        "incldega": "inclination",
        "azidega": "azimuth",
    }

    df = df.rename(columns={c: column_aliases[c] for c in df.columns if c in column_aliases})
    return df
