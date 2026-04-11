import streamlit as st
import numpy as np
import os

from .seismic_attributes import compute_attribute
from ..seismic_helpers.seismic_viewer import interactive_3d_viewer, interactive_2d_attr_viewer
from ..seismic_helpers.seismic_export import export_2d_slice, export_volume_sgy
from ..attribute_new.custom_attribute import render_custom_attribute_tab
from utils.render_cards import render_cards


def render_seismic_attribute_tab():

    st.subheader("Seismic Attributes")

    # ==========================================
    # INIT STORAGE
    # ==========================================
    if "attr_results" not in st.session_state:
        st.session_state["attr_results"] = {}

    # ==========================================
    # Detect cube
    # ==========================================
    cube_2d = st.session_state.get("seismic_cube_2d", None)
    cube_3d = st.session_state.get("seismic_cube_3d", None)

    cube = None
    dimension = None

    if cube_3d is not None:
        cube = cube_3d
        header = st.session_state.get("seismic_header", {})
        dimension = "3D"

    elif cube_2d is not None:
        cube = cube_2d
        cube = cube[np.newaxis, :, :]
        dimension = "2D"

    if cube is None:
        st.info("📂 Please load seismic cube first to use Seismic Attribute")

        st.markdown("""
        ### Available after loading seismic:

        • Amplitude Attributes  
        • Complex Trace Attributes  
        • Dip & Azimuth  
        • Edge Detection  
        • Export Attribute  

        ---
        """)
        return

    st.session_state["seismic_cube"] = cube
    st.caption(f"Detected: {dimension}")

    is_2d_data = (dimension == "2D")

    # ==========================================
    # MAIN TAB
    # ==========================================
    tab_attr, tab_custom, tab_view = st.tabs(["Seismic Attribute", "Custom Attribute", "Attribute Viewer"])

    # =========================================================
    # TAB 1 — ATTRIBUTE GENERATION
    # =========================================================
    with tab_attr:
        st.markdown("### Attribute Setup")

        mode = st.radio("Mode", ["Auto","Advanced"], horizontal=True)
        col1, col2 = st.columns(2)

        with col1:
            attribute_class = st.selectbox(
                "Attribute Class",
                ["Amplitude","Complex Trace","Dip Azimuth","Edge Detection"]
            )

        ATTRIBUTE_MAP = {
            "Amplitude": ["First Derivative","Second Derivative","RMS Amplitude","Gradient Magnitude","Reflection Intensity"],
            "Complex Trace": ["Envelope","Instantaneous Phase","Cosine Instantaneous Phase","Amplitude Acceleration",
                              "Relative Amplitude Change","Instantaneous Frequency","Instantaneous Bandwidth",
                              "Dominant Frequency","Sweetness","Quality Factor","Response Phase",
                              "Response Frequency","Response Amplitude","Apparent Polarity"],
            "Dip Azimuth": ["Gradient Dip","GST 3D Dip","GST 3D Azimuth"],
            "Edge Detection": ["Semblance","Chaos","Curvature"]
        }

        with col2:
            attribute_type = st.selectbox("Attribute Type", ATTRIBUTE_MAP[attribute_class])

        # =====================================
        # ADVANCED PARAMETERS ONLY
        # =====================================
        if mode == "Advanced":

            st.markdown("### Core Parameters")
            colA, colB, colC = st.columns(3)

            with colA:
                kernel = st.selectbox("Kernel Size", [(3,3,9),(5,5,11),(7,7,15)])
            with colB:
                sample_rate = st.number_input("Sample Rate (ms)", 1.0, 8.0, 4.0)
            with colC:
                dip_factor = st.slider("Dip Factor", 1, 20, 10)

            st.markdown("### Resolution")
            colD, colE = st.columns(2)

            with colD:
                smoothing_size = st.slider("Smoothing", 1, 15, 3)
            with colE:
                window_length = st.slider("Window Length", 3, 31, 9)

            st.markdown("### Optional Controls")
            use_spectral = st.checkbox("Spectral tuning")
            use_coherence = st.checkbox("Coherence tuning")
            use_curvature = st.checkbox("Curvature tuning")

            spectral_whitening = False
            frequency_smoothing = False
            bandwidth_weighting = False

            trace_distance_weighting = False
            semblance_power = 1
            structure_tensor_smoothing = False

            curvature_smoothing_radius = 3
            dip_prefilter = False

            if use_spectral:
                spectral_whitening = st.checkbox("Spectral Whitening")
                frequency_smoothing = st.checkbox("Frequency Smoothing", True)
                bandwidth_weighting = st.checkbox("Bandwidth Weighting")

            if use_coherence:
                trace_distance_weighting = st.checkbox("Trace Distance Weighting", True)
                semblance_power = st.slider("Semblance Power", 1, 4, 1)
                structure_tensor_smoothing = st.checkbox("Structure Tensor Smoothing", True)

            if use_curvature:
                curvature_smoothing_radius = st.slider("Curvature smoothing", 1, 10, 3)
                dip_prefilter = st.checkbox("Dip prefilter", True)

        else:
            # =====================================
            # AUTO MODE (IMPROVED)
            # =====================================
            kernel = (3, 3, 9)          # standar seismic window
            sample_rate = 4             # default safe

            # -----------------------------
            # Resolution
            # -----------------------------
            smoothing_size = 2          # ↓ lebih kecil (lebih detail)
            window_length = 9

            # -----------------------------
            # Spectral (AUTO = conservative)
            # -----------------------------
            spectral_whitening = False
            frequency_smoothing = True   # penting untuk noise control
            bandwidth_weighting = False

            # -----------------------------
            # Coherence / structure (IMPORTANT)
            # -----------------------------
            trace_distance_weighting = True
            semblance_power = 1
            structure_tensor_smoothing = True

            # -----------------------------
            # Curvature / dip (stabil mode)
            # -----------------------------
            curvature_smoothing_radius = 2   # ↓ dari 3 → lebih detail
            dip_prefilter = True

            dip_factor = 8  # ↓ dari 10 → lebih stable, less aggressive

        # =====================================
        # RUN
        # =====================================
        col_run1, col_run2 = st.columns([3,1])

        with col_run1:
            run_clicked = st.button("▶ Run Attribute")
        with col_run2:
            custom_name = st.text_input("Name","")

        if run_clicked:

            with st.spinner("Computing attribute..."):
                attr_out = compute_attribute(
                    cube,
                    attribute_class,
                    attribute_type,
                    kernel=kernel,
                    sample_rate=sample_rate,
                    dip_factor=dip_factor,
                    smoothing_size=smoothing_size,
                    window_length=window_length,
                    spectral_whitening=spectral_whitening,
                    frequency_smoothing=frequency_smoothing,
                    bandwidth_weighting=bandwidth_weighting,
                    trace_distance_weighting=trace_distance_weighting,
                    semblance_power=semblance_power,
                    structure_tensor_smoothing=structure_tensor_smoothing,
                    curvature_smoothing_radius=curvature_smoothing_radius,
                    dip_prefilter=dip_prefilter
                )

            attr_result = attr_out["data"]
            attr_name = custom_name or f"{attribute_class} - {attribute_type}"

            st.session_state["attr_results"][attr_name] = {"data": attr_result}
            st.success(f"Saved → {attr_name}")

            # =====================================
            # DEBUG CARD
            # =====================================
            st.markdown("### Attribute Summary")

            render_cards({
                "Class": attribute_class,
                "Type": attribute_type,
                "Kernel": kernel,
                "Shape": attr_out["shape"],
                "Min": f"{attr_out['min']:.4f}",
                "Max": f"{attr_out['max']:.4f}",
                "Mean": f"{attr_out['mean']:.4f}"
            }, cols_per_row=4)
            
            with st.expander("Parameters Details"):
                st.markdown("### PARAMETERS DETAILS")
                render_cards(attr_out["params"])

    # =========================================================
    # TAB 2 — CUSTOM ATTRIBUTE
    # =========================================================
    with tab_custom:
        render_custom_attribute_tab()

    # =========================================================
    # TAB 3 — ATTRIBUTE VIEWER
    # =========================================================
    with tab_view:

        attr_dict = st.session_state.get("attr_results", {})

        if not attr_dict:
            st.info("No attribute yet")
            return

        colA, colB, colC = st.columns([3,1,1])

        with colA:
            selected_attr = st.selectbox("Select Attribute", list(attr_dict.keys()))

        with colB:
            if st.button("🗑", key="del_attr"):
                del st.session_state["attr_results"][selected_attr]
                st.rerun()

        with colC:
            if st.button("❌", key="clear_attr"):
                st.session_state["attr_results"] = {}
                st.rerun()

        attr_cube = attr_dict[selected_attr]["data"]

        # ===============================
        # SUB TAB VIEWER
        # ===============================
        tab3d, tab2d = st.tabs(["3D", "2D"])

        # ===============================
        # 3D VIEW
        # ===============================
        with tab3d:

            if is_2d_data:
                st.warning("3D not available for 2D seismic")
            else:
                header = st.session_state.get("seismic_header", {})
                interactive_3d_viewer(
                    cube=attr_cube,
                    header=header,
                    key_prefix="attr3d"
                )

                filename = st.text_input("File name", "Attribute.sgy")

                if st.button("Prepare SEGY"):
                    temp_path = export_volume_sgy(attr_cube, filename)
                    st.session_state["attr_segy_path"] = temp_path
                    st.session_state["attr_segy_filename"] = filename

                if st.session_state.get("attr_segy_path"):
                    with open(st.session_state["attr_segy_path"], "rb") as f:
                        st.download_button("Download SEGY", f, file_name=filename)

        # ===============================
        # 2D VIEW
        # ===============================
        with tab2d:

            colormap = st.selectbox("Colormap",
                ["RdBu","Viridis","Cividis","Plasma","Magma","Inferno","Turbo"]
            )

            inline_numbers = None
            crossline_numbers = None
            dt = 4.0

            if attr_cube.ndim == 3:
                n_il, n_xl, n_t = attr_cube.shape
                header = st.session_state.get("seismic_header", {})
                inline_numbers = header.get("inlines", list(range(n_il)))
                crossline_numbers = header.get("crosslines", list(range(n_xl)))
                dt = header.get("sample_interval_ms", 4.0)

                slice_type = st.radio("Slice Type", ["Inline","Crossline","Time"], horizontal=True)

                if slice_type == "Inline":
                    val = st.select_slider("Inline", inline_numbers)
                    idx = inline_numbers.index(val)

                elif slice_type == "Crossline":
                    val = st.select_slider("Crossline", crossline_numbers)
                    idx = crossline_numbers.index(val)

                else:
                    idx = st.slider("Time", 0, n_t-1, n_t//2)

            else:
                slice_type = "Line"
                idx = 0

            interactive_2d_attr_viewer(
                attr_cube,
                header={
                    "inlines": inline_numbers,
                    "crosslines": crossline_numbers,
                    "sample_interval_ms": dt
                },
                cmap=colormap,
                slice_type=slice_type,
                slice_index=idx
            )

            if st.button("Prepare 2D Download"):
                temp_path, filename = export_2d_slice(
                    attr_cube, slice_type, idx, "npy"
                )
                with open(temp_path, "rb") as f:
                    st.download_button("Download", f, file_name=filename)