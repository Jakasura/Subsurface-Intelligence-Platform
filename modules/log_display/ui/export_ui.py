import streamlit as st
from datetime import datetime
from modules.log_display.export.export_builder import export_figure, export_excel
from modules.log_display.core.session_state import get_state


def export_ui(fig):

    st.sidebar.markdown("## 📤 Export Settings")

    file_name = st.sidebar.text_input(
        "File Name",
        value=f"LogDisplay_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    )

    layout = st.sidebar.selectbox("Page Layout", ["Portrait", "Landscape"], index=1)
    dpi = st.sidebar.slider("Resolution (DPI)", 72, 600, 150)

    col1, col2, col3 = st.sidebar.columns(3)

    # =========================================================
    # PNG
    # =========================================================
    with col1:
        if st.button("Export PNG"):
            handle_export(fig, file_name + ".png")

    # =========================================================
    # PDF
    # =========================================================
    with col2:
        if st.button("Export PDF"):
            handle_export(fig, file_name + ".pdf")

    # =========================================================
    # EXCEL
    # =========================================================
    with col3:
        if st.button("Export Excel"):
            handle_excel_export(file_name + ".xlsx")


# =========================================================
# HANDLERS
# =========================================================

def handle_export(fig, output_path):

    st.info(f"Exporting {output_path} ...")

    export_figure(
        fig=fig,
        output_path=output_path,
        scale=2
    )

    st.success(f"✅ Saved: {output_path}")


def handle_excel_export(output_path):

    st.info(f"Exporting {output_path} ...")

    # contoh ambil data dari state
    data = get_state("export_data", {})

    if not data:
        st.error("No data available for Excel export.")
        return

    export_excel(data, output_path)

    st.success(f"✅ Saved: {output_path}")