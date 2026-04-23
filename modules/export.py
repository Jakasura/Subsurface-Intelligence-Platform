# modules/export.py
import streamlit as st
import pandas as pd
from io import BytesIO

def export_data(df):
    """
    Export LAS/processed data including calculations to CSV or Excel.
    User selects columns first, then sees preview of data to be exported.
    Calculation columns are renamed with method suffix.
    """

    # -------------------------------
    # Prepare export dataframe
    # -------------------------------
    df_export = df.copy()

    # Vshale
    if 'df_vsh' in st.session_state and 'vsh_method' in st.session_state:
        method = st.session_state['vsh_method']
        col_name = f"VSH_{method.replace(' ', '_')}"
        df_export[col_name] = st.session_state.df_vsh

    # Porosity
    if 'df_poro' in st.session_state and 'por_method' in st.session_state:
        method = st.session_state['por_method']
        col_name = f"Porosity_{method.replace(' ', '_')}"
        df_export[col_name] = st.session_state.df_poro

    # Water Saturation
    if 'df_sw' in st.session_state and 'sw_method_used' in st.session_state:
        method = st.session_state['sw_method_used']
        col_name = f"Sw_{method.replace(' ', '_')}"
        df_export[col_name] = st.session_state.df_sw

    # Permeability
    if 'Perm' in st.session_state and 'Perm_method' in st.session_state:
        method = st.session_state['Perm_method']
        col_name = f"Perm_{method}"
        df_export[col_name] = st.session_state['Perm']

    # -------------------------------
    # 1. Select Columns to Export
    # -------------------------------
    all_columns = list(df_export.columns)
    selected_columns = st.multiselect(
        "Select Curves to Export:",
        options=all_columns,
        default=all_columns
    )

    if not selected_columns:
        st.warning("Please select at least one column to export.")
        return

    # -------------------------------
    # 2. Preview Data
    # -------------------------------
    df_selected = df_export[selected_columns]
    st.markdown("**Preview Selected Data**")
    st.dataframe(df_selected, use_container_width=True, height=300)

    # -------------------------------
    # 3. Export Options
    # -------------------------------
    export_format = st.radio("Select Export Format:", ["CSV", "Excel"])

    if st.button("Export Selected Data"):
        if export_format == "CSV":
            csv_data = df_selected.to_csv(index=True).encode('utf-8')
            st.download_button(
                label="📥 Download CSV",
                data=csv_data,
                file_name="Petrophysics_Result.csv",
                mime="text/csv"
            )
        else:
            output = BytesIO()
            with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
                df_selected.to_excel(writer, sheet_name="Petrophysics", index=True)
                # ✅ Tidak perlu writer.save(), otomatis tersimpan saat keluar 'with'
            processed_data = output.getvalue()
            st.download_button(
                label="📥 Download Excel",
                data=processed_data,
                file_name="Petrophysics_Result.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        st.success(f"✅ {export_format} ready for download")
