import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import io

from modules.log_display.utils.library_pattern import LITH_LIBRARY

# =========================================================
# TEMPLATE EXCEL
# =========================================================

def download_lithology_template():
    template_df = pd.DataFrame({
        "Top":[300,300],
        "Bottom":[400,400],
        "Lithology":["SAND","SHALE"],
        "Volume":[60,40],
        "Description":["User description SAND","User description SHALE"]
    })

    library_df = pd.DataFrame({
        "Code": list(LITH_LIBRARY.keys()),
        "Name": [LITH_LIBRARY[k]["name"] for k in LITH_LIBRARY],
        "Pattern": [LITH_LIBRARY[k]["pattern"] for k in LITH_LIBRARY],
        "Color": [LITH_LIBRARY[k]["color"] for k in LITH_LIBRARY],
        "Hatch": [LITH_LIBRARY[k]["hatch"] for k in LITH_LIBRARY]
    })

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        library_df.to_excel(writer, sheet_name="Library", index=False)
        template_df.to_excel(writer, sheet_name="Template", index=False)

    st.download_button(
        "⬇ Download Lithology Template",
        output.getvalue(),
        file_name="lithology_template.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    st.info("Use 'Template' sheet for your lithology data. 'Library' sheet is reference.")


# =========================================================
# UI: Upload dan Edit Table
# =========================================================
def render_lithology_manual_ui():

    st.subheader("Lithology Editor")

    download_lithology_template()

    required_cols = ["Top","Bottom","Lithology","Volume","Description"]

    uploaded_file = st.file_uploader("Upload Lithology File", type=["xlsx","csv"])
    
    if uploaded_file:
        try:
            if uploaded_file.name.lower().endswith(".csv"):
                df_upload = pd.read_csv(uploaded_file)
            else:
                excel = pd.ExcelFile(uploaded_file)
                sheet_name = "Template" if "Template" in excel.sheet_names else excel.sheet_names[0]
                df_upload = pd.read_excel(excel, sheet_name=sheet_name)
                if sheet_name!="Template":
                    st.warning(f"Sheet 'Template' not found. Using {sheet_name}")
            df_upload.columns = df_upload.columns.str.strip()
            if not all(col in df_upload.columns for col in required_cols):
                st.error(f"Columns missing. Required: {', '.join(required_cols)}")
            else:
                st.session_state.lith_table = df_upload.copy()
                st.success("Lithology loaded successfully.")
        except Exception as e:
            st.error(f"Error loading file: {e}")

    if "lith_table" not in st.session_state:
        st.session_state.lith_table = pd.DataFrame({
            "Top":[300,300],
            "Bottom":[400,400],
            "Lithology":["SAND","SHALE"],
            "Volume":[60,40],
            "Description":["User description SAND","User description SHALE"]
        })

    df = st.data_editor(
        st.session_state.lith_table,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Lithology": st.column_config.SelectboxColumn(options=list(LITH_LIBRARY.keys()), required=True),
            "Description": st.column_config.TextColumn(max_chars=200)
        },
        key="lith_editor"
    )
    st.session_state.lith_table = df