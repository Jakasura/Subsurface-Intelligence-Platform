import streamlit as st
import numpy as np
import pandas as pd
import tempfile
import segyio
from collections import defaultdict
import os

from modules.seismics.seismic_helpers.seismic_io import load_seismic_file
from .seismic_cloud_loader import render_cloud_segy_uploader
from utils.render_cards import render_cards

# ================================
# Helper (NEW)
# ================================
def get_filename(uploaded_file):
    """Return safe filename for both path (str) and file object"""
    if isinstance(uploaded_file, str):
        return os.path.basename(uploaded_file)
    return getattr(uploaded_file, "name", "unknown_file")

# ================================
def render_segy_upload_tab():
    st.subheader("Upload SEG-Y File")

    source = st.radio(
        "Source",
        ["Local Upload", "Google Drive / Cloud"],
        horizontal=True,
        key="segy_source"
    )

    # initialize
    uploaded_file = None

    if source == "Local Upload":

        uploaded_files = st.file_uploader(
            "Upload SEG-Y File",
            type=["sgy", "segy"],
            accept_multiple_files=False
        )

        if uploaded_files:
            uploaded_file = uploaded_files

    else:

        cloud_files = render_cloud_segy_uploader(key_prefix="segy_cloud")

        if cloud_files:  # pastikan tidak None
            uploaded_file = cloud_files[0]

    if uploaded_file is None:
        st.info("No file uploaded yet")
        return

    # ================================
    # save temp file
    # ================================
    if "segy_path" not in st.session_state:
        st.session_state["segy_path"] = None

    if isinstance(uploaded_file, str):
        tmp_path = uploaded_file
    else:
        if st.session_state["segy_path"] is None:
            uploaded_file.seek(0)
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".sgy"
            ) as tmp:
                tmp.write(uploaded_file.read())
                tmp_path = tmp.name
            st.session_state["segy_path"] = tmp_path
        else:
            tmp_path = st.session_state["segy_path"]

    st.session_state["segy_path"] = tmp_path
    st.success(f"Downloaded file: {uploaded_file.name}")

    # ============================================
    # HEADER PREVIEW
    # ============================================
    header_preview = {}
    header_ok = False

    try:

        with segyio.open(tmp_path, "r", strict=False, ignore_geometry=True) as f:
            # ============================================
            # 🔥 TIME SAMPLING INFO (IMPORTANT)
            # ============================================
            try:
                dt_microsec = f.bin[segyio.BinField.Interval]  # microseconds
                dt_ms = dt_microsec / 1000.0
                dt_sec = dt_microsec * 1e-6
                fs = 1.0 / dt_sec if dt_sec > 0 else 0

                st.session_state["dt"] = dt_sec
                st.session_state["dt_ms"] = dt_ms
                st.session_state["fs"] = fs

                # ============================================
                # 🔥 TIME SAMPLING INFO (CARD VERSION)
                # ============================================
                nyquist = fs / 2 if fs > 0 else 0

                st.subheader("⏱️ Time Sampling Info")

                metrics = {
                    "Sample Interval": f"{dt_microsec} µs",
                    "Sample Interval (ms)": f"{dt_ms:.3f} ms",
                    "Sampling Rate": f"{fs:.1f} Hz",
                    "Nyquist Frequency": f"{nyquist:.1f} Hz"
                }

                render_cards(metrics, cols_per_row=4)
                st.caption(
                    f"Time unit: milliseconds (ms) | dt = {dt_ms:.3f} ms | Max valid freq ≈ {nyquist:.1f} Hz"
                )
            except Exception as e:
                st.warning(f"⚠️ Failed reading sample interval: {e}")
            raw_header = None

            for i in range(min(5, f.tracecount)):

                try:

                    raw_header = f.header[i]
                    break

                except:

                    continue

            if raw_header is not None:

                header_preview = {

                    str(segyio.TraceField(k)).split(".")[-1]: raw_header[k]

                    for k in raw_header.keys()

                }

                header_ok = True

    except Exception as e:

        st.warning(f"⚠️ Header preview failed: {e}")
        st.info("Fallback mode enabled")

    # ============================================
    # HEADER TABLE
    # ============================================
    if header_ok:
        st.subheader("Trace Header Preview")

        df_header = pd.DataFrame([
            {"Field": k, "Value": v}
            for k, v in header_preview.items()
        ])

        st.dataframe(df_header, use_container_width=True, hide_index=True)
    else:
        st.warning("Header not readable. You can still load seismic data.")

    st.markdown("---")

    # =================================================
    # 2D Geometry
    # =================================================
    st.subheader("2D Geometry Settings")

    header_options = ["Trace Number"]
    if header_ok:
        header_options += list(header_preview.keys())

    selected_x = st.selectbox("Select X-axis for 2D plot", header_options)

    dt_ms = st.session_state.get("dt_ms", None)

    if dt_ms:
        st.text(f"Y-axis = Time (ms) | dt = {dt_ms:.3f} ms")
    else:
        st.text("Y-axis = Sample Index / Time (unknown unit)")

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
            with segyio.open(tmp_path, "r", strict=False, ignore_geometry=True) as f:

                if f.tracecount == 0:
                    st.error("No traces found in file.")
                    return

                trace_numbers = list(range(start_trace - 1, min(end_trace, f.tracecount)))
                sample_numbers = np.arange(start_sample, min(end_sample, f.samples.size))
                # gunakan dt dari binary header
                dt = st.session_state.get("dt", None)

                if dt is not None:
                    time_axis = sample_numbers * dt  # dalam detik
                    time_axis = time_axis * 1000     # convert ke ms (lebih umum di seismic)
                else:
                    time_axis = f.samples[sample_numbers]  # fallback

                # X axis
                if selected_x == "Trace Number" or not header_ok:
                    x_values = np.array(trace_numbers)
                else:
                    try:
                        field = getattr(segyio.TraceField, selected_x)
                        x_values = np.array([f.header[i][field] for i in trace_numbers])
                    except:
                        st.warning("Failed reading header field. Fallback to Trace Number.")
                        x_values = np.array(trace_numbers)

                # cube (handle possible inconsistent trace length)
                traces = []
                for i in trace_numbers:
                    try:
                        tr = f.trace[i]
                        traces.append(tr[sample_numbers])
                    except:
                        continue

                cube_2d = np.array(traces)

                # Save state
                st.session_state["seismic_cube_2d"] = cube_2d
                st.session_state["x_values_2d"] = x_values
                st.session_state["y_values_2d"] = time_axis

                st.session_state["seismic_cube"] = cube_2d
                st.session_state["seismic_header"] = {}

            st.success(f"✅ 2D loaded successfully: {cube_2d.shape}")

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

            st.success(f"✅ 3D loaded successfully: {cube_3d.shape}")

        except Exception as e:
            st.error(f"Failed load 3D: {e}")

    file_size_mb = os.path.getsize(tmp_path) / 1e6
    st.write(f"📦 File size: {file_size_mb:.2f} MB")