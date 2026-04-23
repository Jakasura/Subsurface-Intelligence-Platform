import streamlit as st
from modules.data_tab.cloud_loader import render_cloud_uploader
import pandas as pd

def init_image_table_state():
    if "image_table_df" not in st.session_state:
        st.session_state.image_table_df = pd.DataFrame()

    if "image_table_items" not in st.session_state:
        st.session_state.image_table_items = []

def parse_image_file(uploaded_file) -> pd.DataFrame:
    name = uploaded_file.name.lower()

    if name.endswith(".csv"):

        # 🔥 AUTO DETECT DELIMITER
        df = pd.read_csv(uploaded_file, sep=None, engine="python")

    elif name.endswith(".xlsx") or name.endswith(".xls"):
        df = pd.read_excel(uploaded_file)

    else:
        raise ValueError("Unsupported file format")

    df.columns = [c.strip().lower() for c in df.columns]
    return df

def detect_depth_column(df):

    DEPTH_ALIASES = [
        "depth", "dept", "md", "tvd", "tvdss",
        "z", "measureddepth", "holedepth"
    ]

    def normalize(name):
        return name.strip().lower().replace(".", "").replace("_", "")

    for col in df.columns:
        col_clean = normalize(col)

        for alias in DEPTH_ALIASES:
            if alias in col_clean or col_clean in alias:
                return col

    return None

def df_to_image_log(df: pd.DataFrame):

    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    # =========================
    # DETECT DEPTH
    # =========================
    depth_col = detect_depth_column(df)

    if depth_col is None:
        raise ValueError(
            f"Depth column not found. Available columns: {list(df.columns)}"
        )


    value_cols = [c for c in df.columns if c != depth_col]

    depth = df[depth_col].astype(float).tolist()

    matrix = []

    for _, row in df.iterrows():
        row_values = []

        for col in value_cols:
            raw = row[col]

            if pd.isna(raw):
                continue

            if isinstance(raw, str):
                # support "1 2 3" or "1,2,3"
                parts = raw.replace(",", " ").split()
                row_values.extend([float(x) for x in parts if x.strip()])
            else:
                row_values.append(float(raw))

        matrix.append(row_values)

    return {
        "depth": depth,
        "matrix": matrix,
        "channels": value_cols
    }

def df_to_image_matrix(df: pd.DataFrame):

    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    depth_col = next((c for c in df.columns if "depth" in c), None)
    if not depth_col:
        raise ValueError("No depth column")

    value_cols = [c for c in df.columns if c != depth_col]

    depth = []
    matrix = []

    for _, row in df.iterrows():

        depth.append(float(row[depth_col]))

        vec = []

        for c in value_cols:
            raw = row[c]

            if pd.isna(raw):
                vec.append(0.0)
                continue

            if isinstance(raw, str):
                # split spectral values
                vec.extend([float(x) for x in raw.split() if x])
            else:
                vec.append(float(raw))

        matrix.append(vec)

    return depth, matrix, value_cols

def df_to_image_items(df: pd.DataFrame):

    depth_col = detect_depth_column(df)

    if depth_col is None:
        return []

    value_cols = [c for c in df.columns if c != depth_col]

    items = []

    for col in value_cols:
        items.append({
            "name": col,
            "type": "image_channel"
        })

    return items

def render_image_excel_csv_uploader(track_dict: dict, t: str):

    init_image_table_state()

    st.subheader("Image Excel/CSV Uploader")

    source = st.radio(
        "Source",
        ["Local Upload", "Cloud"],
        horizontal=True,
        key=f"img_source_{t}"
    )

    uploaded_files = None

    if source == "Local Upload":

        uploaded_files = st.file_uploader(
            "Upload Image Metadata (CSV / Excel)",
            type=["csv", "xlsx", "xls"],
            accept_multiple_files=True,
            key=f"img_uploader_{t}"
        )

    else:

        uploaded_files = render_cloud_uploader(
            supported_formats=["csv", "xlsx", "xls"],
            key_prefix=f"img_cloud_{t}"
        )

    if not uploaded_files:
        return track_dict

    all_items = []

    for f in uploaded_files:

        try:
            df = parse_image_file(f)

            st.session_state.image_table_df = df

            items = df_to_image_items(df)
            all_items.extend(items)

            st.success(f"Loaded: {f.name}")

        except Exception as e:
            st.error(f"Error loading file {f.name}: {str(e)}")

    # ==========================
    # STORE TO SESSION STATE
    # ==========================
    st.session_state.image_table_items = all_items

    # ==========================
    # CONNECT TO IMAGE TRACK
    # ==========================
    track_dict["image_items"] = all_items
    track_dict["type"] = "image"

    # optional debug preview
    with st.expander("Preview Parsed Data"):
        st.dataframe(st.session_state.image_table_df, use_container_width=True)

    return track_dict