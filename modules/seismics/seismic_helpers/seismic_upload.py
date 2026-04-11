import streamlit as st
import numpy as np
import pandas as pd
import tempfile
import segyio
from collections import defaultdict

from .seismic_io import load_seismic_file


def render_segy_upload_tab():

    st.subheader("Upload SEG-Y File")

    uploaded_file = st.file_uploader(
        "Upload SEG-Y File",
        type=["sgy", "segy"]
    )

    if uploaded_file is None:
        return

    # ---------------------------------------
    # Save file
    # ---------------------------------------
    uploaded_file.seek(0)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".sgy") as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name

    st.session_state["segy_path"] = tmp_path

    # ---------------------------------------
    # Header preview
    # ---------------------------------------
    try:
        with segyio.open(tmp_path, "r", strict=False) as f:
            raw_header = f.header[0]
            header_preview = {
                str(segyio.TraceField(k)).split(".")[-1]: raw_header[k]
                for k in raw_header.keys()
            }
    
        st.subheader("Trace Header Preview")
        df_header = pd.DataFrame([
            {"Field": k, "Value": v}
            for k, v in header_preview.items()
        ])

        st.dataframe(df_header, use_container_width=True, hide_index=True)



    #     st.subheader("Trace Header Preview")
    #     st.json(header_preview)

    except Exception as e:
        st.error(f"Header preview failed: {e}")
        return

    st.markdown("---")

    # =================================================
    # 2D Geometry
    # =================================================
    st.subheader("2D Geometry Settings")

    header_options = ["Trace Number"] + list(header_preview.keys())

    selected_x = st.selectbox("Select X-axis for 2D plot", header_options)

    st.text("Y-axis = Sample Index / Time (auto from sample)")

    col1, col2 = st.columns(2)

    with col1:
        start_trace = st.number_input("Start Trace Number", min_value=1, value=1)
        end_trace = st.number_input("End Trace Number", min_value=1, value=10000)

    with col2:
        start_sample = st.number_input("Start Sample / Time", min_value=0, value=0)
        end_sample = st.number_input("End Sample / Time", min_value=1, value=10000)

    st.markdown("---")

    # =================================================
    # 3D Geometry
    # =================================================
    st.subheader("3D Geometry Settings")

    trace_fields = [
        name for name in dir(segyio.TraceField)
        if not name.startswith("_")
        and isinstance(getattr(segyio.TraceField, name), int)
    ]

    col1, col2 = st.columns(2)

    with col1:
        selected_inline = st.selectbox(
            "Inline Field",
            trace_fields,
            index=trace_fields.index("INLINE_3D") if "INLINE_3D" in trace_fields else 0
        )

    with col2:
        selected_crossline = st.selectbox(
            "Crossline Field",
            trace_fields,
            index=trace_fields.index("CROSSLINE_3D") if "CROSSLINE_3D" in trace_fields else 0
        )

    st.markdown("---")

    # =================================================
    # LOAD 2D
    # =================================================
    if st.button("🚀 Load 2D Seismic"):

        try:
            with segyio.open(tmp_path, "r", strict=False) as f:

                trace_numbers = list(range(start_trace - 1, min(end_trace, f.tracecount)))
                sample_numbers = np.arange(start_sample, min(end_sample, f.samples.size))
                time_axis = f.samples[sample_numbers]

                if selected_x == "Trace Number":
                    x_values = np.array(trace_numbers)
                else:
                    field = getattr(segyio.TraceField, selected_x)
                    x_values = np.array([f.header[i][field] for i in trace_numbers])

                cube_2d = np.array([
                    f.trace[i][sample_numbers] for i in trace_numbers
                ])

                # Save state
                st.session_state["seismic_cube_2d"] = cube_2d
                st.session_state["x_values_2d"] = x_values
                st.session_state["y_values_2d"] = time_axis

                st.session_state["seismic_cube"] = cube_2d
                st.session_state["seismic_header"] = {}

            st.success(f"✅ 2D loaded: {cube_2d.shape}")

        except Exception as e:
            st.error(f"Failed load 2D: {e}")

    # =================================================
    # LOAD 3D
    # =================================================
    if st.button("🚀 Load 3D Seismic"):

        try:
            inline_field = getattr(segyio.TraceField, selected_inline)
            crossline_field = getattr(segyio.TraceField, selected_crossline)

            cube_3d, header_3d = load_seismic_file(
                tmp_path,
                inline_field=inline_field,
                crossline_field=crossline_field
            )

            st.session_state["seismic_cube_3d"] = cube_3d
            st.session_state["seismic_cube"] = cube_3d
            st.session_state["seismic_header"] = header_3d

            st.success(f"✅ 3D loaded: {cube_3d.shape}")

        except Exception as e:
            st.error(f"Failed load 3D: {e}")