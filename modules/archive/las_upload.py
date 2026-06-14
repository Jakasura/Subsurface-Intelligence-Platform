from io import StringIO
import lasio
import pandas as pd
import streamlit as st
from utils.state_manager import (
    get_df, get_log_df, get_meta, get_raw_df, has_las_data, load_las_to_state
)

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


# ===============================
# LAS Upload Renderer (Tab: DATA INPUT)
# ===============================
def render_las_upload():
    st.subheader("Upload LAS File")

    uploaded_las_file = st.file_uploader(
        "Upload LAS File", type=["las", "LAS"], key="las_uploader_main"
    )

    current_file = get_meta("file_name")

    if uploaded_las_file is not None:
        try:
            # hanya proses jika file baru berbeda dari yang sudah ada di session
            if current_file != uploaded_las_file.name:

                las, used_encoding = read_las_with_fallback(uploaded_las_file)

                df_full = las.df().reset_index(drop=False)

                if len(df_full.columns) > 0 and df_full.columns[0] != "DEPT":
                    df_full.rename(columns={df_full.columns[0]: "DEPT"}, inplace=True)

                df_full = df_full.loc[:, ~df_full.columns.duplicated()].copy()

                # build well info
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

                # build curves table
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

                # simpan ke session state
                load_las_to_state(
                    df=df_full,
                    las_obj=las,
                    file_name=uploaded_las_file.name,
                    encoding=used_encoding,
                    well_info=well_info_data,
                    curves_df=curves_df,
                    depth_col="DEPT",
                    source="las_upload",
                )

                st.success(f"✅ Uploaded: {uploaded_las_file.name}")
                st.caption(f"Encoding detected/used: {used_encoding}")

                # ============================
                # PREVIEW DATA
                # ============================
                st.markdown("### LAS Curves Summary")
                if not curves_df.empty:
                    st.dataframe(curves_df, use_container_width=True, height=300)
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