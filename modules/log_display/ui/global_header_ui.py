# ui/global_header_ui.py

import streamlit as st
from datetime import datetime


WINDOW_OPTIONS = ["50", "100", "200", "500", "1000", "2000", "5000", "All"]


def global_header_ui(depth_model, las=None):
    """
    Render global header controls.
    UI should NOT manage session state.
    Returns pure UI state dictionary.
    """
    st.markdown("## 🧾 Global Log Settings")
    # ambil dari LAS
    las_header = {}

    if las and hasattr(las, "well"):
        def safe_get(attr):
            return getattr(getattr(las.well, attr, None), "value", "Unknown")

        las_header = {
            "company": safe_get("COMP"),
            "field": safe_get("FLD"),
            "well": safe_get("WELL"),
        }

    default_company = las_header.get("company", "Unknown")
    default_field = las_header.get("field", "Unknown")
    default_well = las_header.get("well", "Unknown")


    # =====================================================
    # MAIN CONTROLS
    # =====================================================

    with st.container():

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            theme = st.selectbox(
                "Theme",
                ["Light", "Dark"],
                index=0,
                key="theme_select"
            )

        with col2:
            depth_label = st.text_input(
                "Depth Label",
                value="Depth (m)"
            )

        with col3:
            reverse_depth = st.checkbox(
                "Reverse Depth Axis",
                value=True
            )

        with col4:
            window_size_option = st.selectbox(
                "Depth Window",
                WINDOW_OPTIONS,
                index=2
            )

    # =====================================================
    # WINDOW SIZE PARSE
    # =====================================================

    if window_size_option == "All":
        window_enabled = False
        window_size = None
    else:
        window_enabled = True
        window_size = float(window_size_option)


    # =====================================================
    # DEPTH INFO (DISPLAY ONLY)
    # =====================================================

    st.info(
        f"Full Depth Range: "
        f"{depth_model.min_depth:.2f} - {depth_model.max_depth:.2f}"
    )

    # =====================================================
    # WELL INFORMATION
    # =====================================================

    with st.expander("Well Information", expanded=False):

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            company = st.text_input(
                "Company",
                value=st.session_state.get("company", default_company),
                key="company"
            )
        with col2:
            field = st.text_input(
                "Field",
                value=st.session_state.get("field", default_field),
                key="field"
            )
        with col3:
            well = st.text_input(
                "Well Name",
                value=st.session_state.get("well", default_well),
                key="well"
            )
        with col4:
            date = st.text_input(
                "Date",
                value=st.session_state.get(
                    "date",
                    datetime.today().strftime("%d-%b-%Y")
                ),
                key="date"
            )

    # =====================================================
    # RETURN PURE UI STATE
    # =====================================================

    return {
        "theme": theme.lower(),
        "depth_label": depth_label,
        "reverse_depth": reverse_depth,

        # window system
        "window_enabled": window_enabled,
        "window_size": window_size,

        # well info
        "company": company,
        "field": field,
        "well": well,
        "date": date,
    }