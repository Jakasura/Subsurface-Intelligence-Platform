from io import StringIO
import lasio
import pandas as pd
import streamlit as st
from utils.state_manager import (
    get_df, get_log_df, get_meta, get_raw_df, has_las_data, load_las_to_state
)
from .cloud_loader import render_cloud_uploader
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



def render_las_upload():

    st.subheader("Upload LAS File")

    source = st.radio(
        "Source",
        ["Local Upload", "Google Drive / Cloud"],
        horizontal=True,
        key="las_source"
    )

    # =============================
    # SOURCE SELECTION
    # =============================
    if source == "Local Upload":

        uploaded_files = st.file_uploader(
            "Upload LAS File",
            type=["las","LAS"],
            accept_multiple_files=True,
            key="las_uploader_main"
        )

    else:

        uploaded_files = render_cloud_uploader(
            supported_formats=["las"],
            key_prefix="las_cloud"
        )

    if not uploaded_files:
        return

    # support multi file
    for uploaded_las_file in uploaded_files:

        current_file = get_meta("file_name")

        try:

            # hanya proses jika file baru berbeda dari yang sudah ada di session
            if current_file != uploaded_las_file.name:

                las, used_encoding = read_las_with_fallback(uploaded_las_file)

                df_full = las.df().reset_index(drop=False)

                if len(df_full.columns) > 0:
                    df_full.rename(columns={df_full.columns[0]: "DEPTH"}, inplace=True)

                df_full = df_full.loc[:, ~df_full.columns.duplicated()].copy()

                # ============================
                # WELL INFO
                # ============================
                well_info_data = {
                    "Well Name": get_well_value(las, "WELL"),
                    "Company": get_well_value(las, "COMP"),
                    "Field": get_well_value(las, "FLD"),
                    "Location": get_well_value(las, "LOC"),
                    "Country": get_well_value(las, "CTRY"),
                    "Date": get_well_value(las, "DATE"),
                    "Latitude": get_well_value(las, "LATI"),
                    "Longitude": get_well_value(las, "LONG"),
                }

                # ============================
                # CURVE SUMMARY
                # ============================
                curves_df = pd.DataFrame([
                    {
                        "Mnemonic": c.mnemonic,
                        "Unit": c.unit,
                        "Description": c.descr,
                        "Min": df_full[c.mnemonic].min() if c.mnemonic in df_full.columns else None,
                        "Max": df_full[c.mnemonic].max() if c.mnemonic in df_full.columns else None,
                    }
                    for c in las.curves
                ])

                def extract_curve_unit(c):
                    return (
                        (getattr(c, "unit", "") or "").strip()
                        or (getattr(c, "UOM", "") or "").strip()
                        or (getattr(c, "UNIT", "") or "").strip()
                    )

                curve_unit_map = {
                    c.mnemonic.strip().upper(): extract_curve_unit(c)
                    for c in las.curves
                }
                load_las_to_state(
                    df=df_full,
                    las_obj=las,
                    file_name=uploaded_las_file.name,
                    encoding=used_encoding,
                    well_info=well_info_data,
                    curves_df=curves_df,
                    depth_col="DEPT",
                    source="cloud_upload" if source!="Local Upload" else "las_upload",
                    curve_unit_map=curve_unit_map,
                )

                st.success(f"✅ Loaded: {uploaded_las_file.name}")
                st.caption(f"Encoding detected: {used_encoding}")
                print("=== UNIT MAP ===")
                for k, v in curve_unit_map.items():
                    print(k, ":", v)
                # preview
                st.markdown("### LAS Curves Summary")

                if not curves_df.empty:

                    st.dataframe(
                        curves_df,
                        use_container_width=True,
                        height=300
                    )

                else:

                    st.info("No curves available in LAS file")

        except Exception as e:

            st.error(f"❌ Error reading LAS file: {str(e)}")

# ======================================================
# GLOBAL DATA FROM STATE MANAGER
# ======================================================
las_ready = has_las_data()
df_master = get_df() if las_ready else pd.DataFrame()
df_log = get_log_df() if las_ready else pd.DataFrame()
df_raw = get_raw_df() if las_ready else pd.DataFrame()
las_obj = get_meta("las")
well_info_data = get_meta("well_info", {})
curves_df = get_meta("curves_df", pd.DataFrame())
uploaded_file_name = get_meta("file_name", None)