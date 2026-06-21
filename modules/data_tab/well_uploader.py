from pathlib import Path
from io import StringIO
import re
import lasio
import pandas as pd
import numpy as np
import streamlit as st
from utils.state_manager import (
    get_df, get_log_df, get_meta, get_raw_df, has_las_data, load_las_to_state, set_meta
)

from .cloud_loader import render_cloud_uploader, render_excel_cloud_uploader

def build_curve_summary_from_editor(
    preview_df,
    edited_curve_df
):
    if preview_df.empty or edited_curve_df.empty:
        return pd.DataFrame()

    summary_rows = []

    for _, row in edited_curve_df.iterrows():

        if not row["Include"]:
            continue

        original_curve = row["Original Curve"]
        curve_name = row["Curve"]

        if original_curve not in preview_df.columns:
            continue

        series = preview_df[original_curve]

        summary_rows.append({
            "Mnemonic": curve_name,
            "Unit": row["Unit"],
            "Description": row["Description"],
            "Min": (
                series.min()
                if pd.api.types.is_numeric_dtype(series)
                else None
            ),
            "Max": (
                series.max()
                if pd.api.types.is_numeric_dtype(series)
                else None
            ),
        })

    return pd.DataFrame(summary_rows)

def replace_null_values(df):

    NULL_VALUES = [
        -999.25,
        -999.250,
        -999.00,
        -999,
        -9999,
        -9999.25,
        -99999,
        -999.75,
    ]

    df = df.copy()

    # numeric values
    df.replace(
        NULL_VALUES,
        np.nan,
        inplace=True
    )

    # string versions
    df.replace(
        {
            "-999.25": np.nan,
            "-999.250": np.nan,
            "-999.00": np.nan,
            "-999": np.nan,
            "-9999": np.nan,
            "-9999.25": np.nan,
            "-99999": np.nan,
            "-999.75": np.nan,
        },
        inplace=True
    )

    return df

# ===============================
# LAS Helper Functions
# ===============================
def read_las_with_fallback(uploaded_file):
    raw = uploaded_file.getvalue()
    encodings = ["utf-8", "cp1252", "latin-1"]
    last_error = None

    for enc in encodings:
        try:
            text = raw.decode(enc)
            las = lasio.read(StringIO(text))
            return las, enc
        except Exception as e:
            last_error = e

    raise last_error

def detect_depth_column(df):

    candidates = [
        "DEPTH",
        "DEPT",
        "MD",
        "TVD",
        "TVDSS"
    ]

    # check columns
    for c in df.columns:
        if str(c).upper() in candidates:
            return c

    # check index
    if df.index.name:
        if str(df.index.name).upper() in candidates:
            return df.index.name

    return None

def get_well_value(las_obj, key, default="Unknown"):
    try:
        item = getattr(las_obj.well, key, None)
        if item is None:
            return default
        value = item.value
        if value is None or str(value).strip() == "":
            return default
        return value
    except Exception:
        return default

# ===============================
# EXCEL / CSV Helper Functions
# ===============================
def read_table_file(uploaded_file):

    ext = Path(uploaded_file.name).suffix.lower()

    if ext == ".csv":
        return pd.read_csv(uploaded_file)

    elif ext in [".xlsx", ".xls"]:
        return pd.read_excel(uploaded_file)

    raise ValueError(
        f"Unsupported file format: {ext}"
    )

def parse_excel_headers(df):

    rename_map = {}
    curve_unit_map = {}
    curve_desc_map = {}

    for col in df.columns:

        original = str(col).strip()

        match = re.match(
            r"^(.*?)\s*\((.*?)\)$",
            original
        )

        if match:

            curve = match.group(1).strip()
            unit = match.group(2).strip()

            rename_map[original] = curve
            curve_unit_map[curve.upper()] = unit

        else:

            rename_map[original] = original
            curve_unit_map[original.upper()] = ""

    df = df.rename(columns=rename_map)

    return df, curve_unit_map, curve_desc_map

def build_curves_from_dataframe(
    df,
    curve_unit_map=None,
    curve_desc_map=None
):

    curve_unit_map = curve_unit_map or {}
    curve_desc_map = curve_desc_map or {}

    curves = []

    for col in df.columns:

        curves.append({
            "Mnemonic": col,
            "Unit": curve_unit_map.get(
                col.upper(),
                ""
            ),
            "Description": curve_desc_map.get(
                col.upper(),
                ""
            ),
            "Min": (
                df[col].min()
                if pd.api.types.is_numeric_dtype(df[col])
                else None
            ),
            "Max": (
                df[col].max()
                if pd.api.types.is_numeric_dtype(df[col])
                else None
            ),
        })

    return pd.DataFrame(curves)

def clean_well_info_value(value, fallback="-"):
    """
    Clean invalid well info values.
    """

    if value is None:
        return fallback

    # pandas NA / numpy nan
    try:
        if pd.isna(value):
            return fallback
    except Exception:
        pass

    value = str(value).strip()

    invalid_values = {
        "",
        "nan",
        "none",
        "null",
        "<na>",
        "n/a",
        "</div>"
    }

    if value.lower() in invalid_values:
        return fallback

    return value

def apply_curve_selection(df, curve_editor_df):

    selected_curves = curve_editor_df.loc[
        curve_editor_df["Include"] == True,
        "Original Curve"
    ].tolist()

    # pastikan curve ada
    selected_curves = [
        c for c in selected_curves
        if c in df.columns
    ]

    return df[selected_curves].copy()

def render_well_upload():

    tab_las, tab_excel = st.tabs(["📂 LAS File", "📊 Excel / CSV"])
    with tab_las:
        st.subheader("Upload LAS File")
        source = st.radio(
            "Source",
            ["Local Upload", "Google Drive / Cloud"],
            horizontal=True,
            key="las_source"
        )

        if source == "Local Upload":

            uploaded_files = st.file_uploader(
                "Upload LAS File",
                type=["las", "LAS"],
                accept_multiple_files=True,
                key="las_uploader_main"
            )

        else:

            uploaded_files = render_cloud_uploader(
                supported_formats=["las"],
                key_prefix="las_cloud"
            )

        if uploaded_files:

            for uploaded_las_file in uploaded_files:

                try:

                    st.divider()

                    st.markdown(
                        f"## 📄 {uploaded_las_file.name}"
                    )

                    las, used_encoding = read_las_with_fallback(
                        uploaded_las_file
                    )

                    df_full = las.df().reset_index(drop=False)

                    if len(df_full.columns) > 0:

                        df_full.rename(
                            columns={
                                df_full.columns[0]: "DEPTH"
                            },
                            inplace=True
                        )

                    df_full = (
                        df_full.loc[
                            :,
                            ~df_full.columns.duplicated()
                        ]
                        .copy()
                    )

                    # ==========================================
                    # WELL INFO EDITOR
                    # ==========================================
                    st.markdown("### Well Metadata")

                    col1, col2, col3 = st.columns(3)

                    with col1:

                        well_name = st.text_input(
                            "Well Name",
                            value=get_well_value(
                                las,
                                "WELL"
                            ),
                            key=f"well_{uploaded_las_file.name}"
                        )

                    with col2:

                        company = st.text_input(
                            "Company",
                            value=get_well_value(
                                las,
                                "COMP"
                            ),
                            key=f"comp_{uploaded_las_file.name}"
                        )

                    with col3:

                        field = st.text_input(
                            "Field",
                            value=get_well_value(
                                las,
                                "FLD"
                            ),
                            key=f"field_{uploaded_las_file.name}"
                        )

                    col4, col5 = st.columns(2)

                    with col4:

                        latitude = st.text_input(
                            "Latitude",
                            value=get_well_value(
                                las,
                                "LATI"
                            ),
                            key=f"lat_{uploaded_las_file.name}"
                        )

                    with col5:

                        longitude = st.text_input(
                            "Longitude",
                            value=get_well_value(
                                las,
                                "LONG"
                            ),
                            key=f"lon_{uploaded_las_file.name}"
                        )

                    location = st.text_input(
                        "Location",
                        value=get_well_value(
                            las,
                            "LOC"
                        ),
                        key=f"loc_{uploaded_las_file.name}"
                    )

                    country = st.text_input(
                        "Country",
                        value=get_well_value(
                            las,
                            "CTRY"
                        ),
                        key=f"country_{uploaded_las_file.name}"
                    )

                    # ==========================================
                    # CURVE SUMMARY
                    # ==========================================

                    curves_df = pd.DataFrame([

                        {
                            "Mnemonic": c.mnemonic,
                            "Unit": c.unit,
                            "Description": c.descr,
                            "Min": (
                                df_full[c.mnemonic].min()
                                if c.mnemonic in df_full.columns
                                else None
                            ),
                            "Max": (
                                df_full[c.mnemonic].max()
                                if c.mnemonic in df_full.columns
                                else None
                            ),
                        }

                        for c in las.curves

                    ])

                    # ==========================================
                    # CURVE METADATA EDITOR
                    # ==========================================
                    st.markdown(
                        "### Curve Metadata Editor"
                    )

                    curve_editor_df = curves_df[
                        [
                            "Mnemonic",
                            "Unit",
                            "Description"
                        ]
                    ].copy()

                    curve_editor_df.insert(
                        0,
                        "Include",
                        True
                    )

                    edited_curve_df = st.data_editor(
                        curve_editor_df,
                        use_container_width=True,
                        hide_index=True,
                        num_rows="fixed",
                        key=f"curve_editor_{uploaded_las_file.name}"
                    )

                    # ==========================================
                    # DATA PREVIEW
                    # ==========================================
                    with st.expander(
                        "👁 Data Preview",
                        expanded=False
                    ):

                        st.dataframe(
                            df_full.head(100),
                            use_container_width=True
                        )

                    # ==========================================
                    # CURVE SUMMARY
                    # ==========================================
                    with st.expander(
                        "📊 LAS Curves Summary",
                        expanded=False
                    ):

                        st.dataframe(
                            curves_df,
                            use_container_width=True,
                            height=300
                        )

                    st.caption(
                        f"Encoding detected: {used_encoding}"
                    )

                    # ==========================================
                    # LOAD BUTTON
                    # ==========================================
                    if st.button(
                        "📥 Upload To Project",
                        type="primary",
                        use_container_width=True,
                        key=f"load_las_{uploaded_las_file.name}"
                    ):

                        def extract_curve_unit(c):

                            return (
                                (getattr(c, "unit", "") or "").strip()
                                or (getattr(c, "UOM", "") or "").strip()
                                or (getattr(c, "UNIT", "") or "").strip()
                            )

                        # ======================================
                        # RENAME CURVES IN DATAFRAME
                        # ======================================
                        new_names = (
                            edited_curve_df["Mnemonic"]
                            .astype(str)
                            .str.strip()
                        )

                        duplicates = new_names[
                            new_names.duplicated()
                        ]

                        if len(duplicates):

                            st.error(
                                "Duplicate curve names detected: "
                                + ", ".join(
                                    duplicates.unique()
                                )
                            )

                            st.stop()

                        rename_map = {}

                        for i, row in edited_curve_df.iterrows():

                            original_name = (
                                curve_editor_df.iloc[i]["Mnemonic"]
                            )

                            new_name = str(
                                row["Mnemonic"]
                            ).strip()

                            if (
                                original_name
                                and new_name
                                and original_name != new_name
                            ):
                                rename_map[
                                    original_name
                                ] = new_name

                        if rename_map:

                            df_full = df_full.rename(
                                columns=rename_map
                            )

                        # ======================================
                        # REMOVE UNUSED CURVES
                        # ======================================
                        selected_curve_names = (
                            edited_curve_df.loc[
                                edited_curve_df["Include"] == True,
                                "Mnemonic"
                            ]
                            .tolist()
                        )

                        # tambahkan DEPTH selalu
                        if "DEPTH" in df_full.columns:
                            selected_curve_names.append("DEPTH")


                        df_full = df_full[
                            [
                                c for c in selected_curve_names
                                if c in df_full.columns
                            ]
                        ].copy()

                        curve_unit_map = {

                            row["Mnemonic"].strip().upper():
                            row["Unit"]

                            for _, row
                            in edited_curve_df.iterrows()

                        }

                        curves_df_final = pd.DataFrame({

                        "Mnemonic":
                            edited_curve_df.loc[
                                edited_curve_df["Include"],
                                "Mnemonic"
                            ],

                        "Unit":
                            edited_curve_df.loc[
                                edited_curve_df["Include"],
                                "Unit"
                            ],

                        "Description":
                            edited_curve_df.loc[
                                edited_curve_df["Include"],
                                "Description"
                            ]

                        })
                        well_info_data = {

                            "Well Name":
                                clean_well_info_value(
                                    well_name
                                ),

                            "Company":
                                clean_well_info_value(
                                    company
                                ),

                            "Field":
                                clean_well_info_value(
                                    field
                                ),

                            "Location":
                                clean_well_info_value(
                                    location
                                ),

                            "Country":
                                clean_well_info_value(
                                    country
                                ),

                            "Date":
                                get_well_value(
                                    las,
                                    "DATE"
                                ),

                            "Latitude":
                                clean_well_info_value(
                                    latitude
                                ),

                            "Longitude":
                                clean_well_info_value(
                                    longitude
                                ),
                        }

                        set_meta(
                            "raw_df",
                            df_full.copy(deep=True)
                        )

                        load_las_to_state(
                            df=df_full,
                            las_obj=las,
                            file_name=uploaded_las_file.name,
                            encoding=used_encoding,
                            well_info=well_info_data,
                            curves_df=curves_df_final,
                            depth_col=detect_depth_column(df_full),
                            source=(
                                "cloud_upload"
                                if source != "Local Upload"
                                else "las_upload"
                            ),
                            curve_unit_map=
                                curve_unit_map,
                        )

                        st.success(
                            f"✅ Loaded: "
                            f"{uploaded_las_file.name}"
                        )

                except Exception as e:

                    st.error(
                        f"❌ Error reading LAS file: {str(e)}"
                    )

    # =====================================================
    # EXCEL TAB
    # =====================================================
    with tab_excel:

        st.subheader("Upload Excel / CSV Well Data")
        col1, col2, col3 = st.columns(3)

        with col1:
            well_name = st.text_input(
                "Well Name",
                key="excel_well_name"
            )

        with col2:
            field_name = st.text_input(
                "Field",
                key="excel_field_name"
            )

        with col3:
            company_name = st.text_input(
                "Company",
                key="excel_company_name"
            )

        col4, col5 = st.columns(2)

        with col4:
            latitude = st.text_input(
                "Latitude",
                key="excel_latitude"
            )

        with col5:
            longitude = st.text_input(
                "Longitude",
                key="excel_longitude"
            )

        col6, col7 = st.columns(2)

        with col6:
            location = st.text_input(
                "Location",
                key="excel_location"
            )

        with col7:
            country = st.text_input(
                "Country",
                key="excel_country"
            )

        source_excel = st.radio(
            "Source",
            ["Local Upload", "Google Drive / Cloud"],
            horizontal=True,
            key="excel_source"
        )

        if source_excel == "Local Upload":

            uploaded_files = st.file_uploader(
                "Upload Excel / CSV",
                type=["xlsx", "xls", "csv"],
                accept_multiple_files=False,
                key="excel_uploader_main"
            )

        else:

            uploaded_files = (
                render_excel_cloud_uploader()
            )

        if uploaded_files:

            uploaded_file = uploaded_files

            try:

                # ==================================
                # READ DATA
                # ==================================
                df = read_table_file(uploaded_file)

                df, curve_unit_map, curve_desc_map = (
                    parse_excel_headers(df)
                )

                # ==================================
                # HANDLE COMMON NULL VALUES
                # ==================================
                NULL_VALUES = [
                    -999.25,
                    -999.250,
                    -999.00,
                    -999,
                    -9999,
                    -9999.25,
                    -99999,
                    -999.75,
                ]

                for col in df.columns:

                    if pd.api.types.is_numeric_dtype(df[col]):

                        df[col] = df[col].replace(
                            NULL_VALUES,
                            np.nan
                        )

                # convert any string versions too
                df.replace(
                    {
                        "-999.25": np.nan,
                        "-999.250": np.nan,
                        "-999": np.nan,
                        "-9999": np.nan,
                        "-99999": np.nan,
                    },
                    inplace=True
                )

                df = (
                    df.loc[
                        :,
                        ~df.columns.duplicated()
                    ]
                    .copy()
                )

                st.markdown("### Data Preview")

                st.dataframe(
                    df.head(50),
                    use_container_width=True
                )

                st.caption(
                    f"Rows: {len(df):,} | "
                    f"Columns: {len(df.columns)}"
                )

                # ==================================
                # CURVE METADATA EDITOR
                # ==================================
                st.markdown(
                    "### Curve Metadata Editor"
                )

                curve_editor_df = pd.DataFrame({
                    "Include":True,
                    "Original Curve": df.columns,
                    "Curve": df.columns,
                    "Unit": [
                        curve_unit_map.get(
                            c.upper(),
                            ""
                        )
                        for c in df.columns
                    ],
                    "Description": [
                        ""
                        for _ in df.columns
                    ]
                })

                edited_curve_df = st.data_editor(
                    curve_editor_df,
                    column_config={

                        "Original Curve":
                        st.column_config.TextColumn(
                            "Original Curve",
                            disabled=True
                        )

                    },

                    use_container_width=True,
                    hide_index=True,
                    num_rows="fixed",
                    key="excel_curve_editor"
                )

                # ==================================
                # LOAD BUTTON
                # ==================================
                if st.button(
                    "📥 Upload To Project",
                    type="primary",
                    use_container_width=True
                ):

                    # ==================================
                    # VALIDATE DUPLICATES
                    # ==================================

                    new_names = (
                        edited_curve_df["Curve"]
                        .astype(str)
                        .str.strip()
                    )

                    duplicates = new_names[
                        new_names.duplicated()
                    ]

                    if len(duplicates):

                        st.error(
                            "Duplicate curve names detected: "
                            + ", ".join(
                                duplicates.unique()
                            )
                        )

                        st.stop()

                    # ==================================
                    # RENAME DATAFRAME COLUMNS
                    # ==================================
                    rename_map = {}

                    for _, row in edited_curve_df.iterrows():

                        old_name = str(
                            row["Original Curve"]
                        ).strip()

                        new_name = str(
                            row["Curve"]
                        ).strip()

                        if (
                            old_name
                            and new_name
                            and old_name != new_name
                        ):
                            rename_map[old_name] = new_name

                    if rename_map:

                        df = df.rename(
                            columns=rename_map
                        )

                    # ==================================
                    # REMOVE UNUSED CURVES
                    # ==================================
                    selected_curve_names = (
                        edited_curve_df.loc[
                            edited_curve_df["Include"] == True,
                            "Original Curve"
                        ]
                        .tolist()
                    )

                    df = df[
                        [
                            c for c in selected_curve_names
                            if c in df.columns
                        ]
                    ].copy()

                    curve_unit_map_final = dict(
                        zip(
                            edited_curve_df["Curve"],
                            edited_curve_df["Unit"]
                        )
                    )

                    curves_df = pd.DataFrame({

                    "Mnemonic":
                        edited_curve_df.loc[
                            edited_curve_df["Include"],
                            "Curve"
                        ],

                    "Unit":
                        edited_curve_df.loc[
                            edited_curve_df["Include"],
                            "Unit"
                        ],

                    "Description":
                        edited_curve_df.loc[
                            edited_curve_df["Include"],
                            "Description"
                        ]

                    })

                    well_info_data = {

                        "Well Name": clean_well_info_value(
                            well_name or Path(uploaded_file.name).stem
                        ),

                        "Company": clean_well_info_value(
                            company_name
                        ),

                        "Field": clean_well_info_value(
                            field_name
                        ),

                        "Location": clean_well_info_value(
                            location
                        ),

                        "Country": clean_well_info_value(
                            country
                        ),

                        "Date": "-",

                        "Latitude": clean_well_info_value(
                            latitude
                        ),

                        "Longitude": clean_well_info_value(
                            longitude
                        ),
                    }

                    # ==================================
                    # SET DEPTH INDEX
                    # ==================================

                    depth_candidates = [
                        "DEPTH",
                        "DEPT",
                        "MD",
                        "TVD"
                    ]

                    depth_col = None

                    for col in df.columns:

                        if col.upper() in depth_candidates:

                            depth_col = col
                            break

                    if depth_col and depth_col != "DEPTH":

                        df = df.rename(columns={
                            depth_col: "DEPTH"
                        })

                    # ==================================
                    # DEPTH AS INDEX + COLUMN
                    # ==================================
                    if "DEPTH" in df.columns:

                        # pastikan numerik
                        df["DEPTH"] = pd.to_numeric(
                            df["DEPTH"],
                            errors="coerce"
                        )

                        # buang depth null
                        df = df.dropna(subset=["DEPTH"])

                        # jadikan DEPTH sebagai index
                        # drop=False -> DEPTH tetap menjadi kolom
                        df = df.set_index(
                            "DEPTH",
                            drop=False
                        )

                        df.index.name = "DEPTH"

                    for col in df.columns:

                        na_count = (df[col].apply(lambda x: x is pd.NA)).sum()

                        if na_count > 0:
                            print(f"{col} contains {na_count} pd.NA values")

                    set_meta(
                        "raw_df",
                        df.copy(deep=True)
                    )
                    load_las_to_state(
                        df=df,
                        las_obj=None,
                        file_name=uploaded_file.name,
                        encoding="excel",
                        well_info=well_info_data,
                        curves_df=curves_df,
                        source="excel_upload",
                        curve_unit_map={
                            k.upper(): v
                            for k, v in
                            curve_unit_map_final.items()
                        }
                    )

                    st.success(
                        f"✅ Loaded: "
                        f"{uploaded_file.name}"
                    )

            except Exception as e:

                st.error(
                    f"❌ Error reading file: {str(e)}"
                )