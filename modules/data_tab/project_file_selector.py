# modules/loaders/project_file_selector.py

import streamlit as st
import pandas as pd

from pathlib import Path
from io import BytesIO, StringIO
import segyio
import numpy as np


from utils.state_manager import load_las_to_state
from utils.render_cards import render_cards

# reuse existing loaders
from .las_upload_v2 import (
    read_las_with_fallback,
    get_well_value
)

from .traj_upload_v2 import (
    load_trajectory_data
)


def _load_las_from_path(path):

    """
    replicate behaviour of LAS uploader tab
    """

    with open(path, "rb") as f:
        raw = f.read()
    uploaded_like = BytesIO(raw)
    uploaded_like.name = Path(path).name
    las, used_encoding = read_las_with_fallback(uploaded_like)
    df_full = las.df().reset_index(drop=False)

    # ensure depth column name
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
            "Min": df_full[c.mnemonic].min()
            if c.mnemonic in df_full.columns else None,
            "Max": df_full[c.mnemonic].max()
            if c.mnemonic in df_full.columns else None,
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

    # ============================
    # SAVE TO STATE
    # ============================
    load_las_to_state(
        df=df_full,
        las_obj=las,
        file_name=Path(path).name,
        encoding=used_encoding,
        well_info=well_info_data,
        curves_df=curves_df,
        depth_col="DEPT",
        source="project_folder",
        curve_unit_map=curve_unit_map,
    )
    return well_info_data, curves_df



def render_file_selector(scan_result):
    st.markdown("---")
    st.markdown("### 🧠 Select files to load")

    # =======================
    # Build dataframe from scan_result
    # =======================
    rows = []
    for dtype, files in scan_result.items():
        for f in files:
            rows.append({
                "file": f.name,
                "path": str(f),
                "type": dtype
            })
    df = pd.DataFrame(rows)
    if df.empty:
        st.warning("No supported files detected")
        return

    col1, col2 = st.columns(2)

    # =====================
    # LAS
    # =====================
    las_files = df[df.type == "las"]
    with col1.expander("🪵 LAS Files", expanded=True):
        selected_las = st.radio(
            "Choose LAS",
            ["None"] + las_files.file.tolist()
        )

    # =====================
    # Trajectory
    # =====================
    traj_files = df[df.type=="trajectory"]
    with col1.expander("📈 Trajectory Files"):
        selected_traj = st.multiselect(
            "Select trajectory files",
            traj_files.file.tolist()
        )

    # =====================
    # Seismic
    # =====================
    seismic_files = df[df.type == "seismic"]
    with col1.expander("🌐 Seismic Files"):
        selected_seismic = st.radio(
            "Choose seismic cube",
            ["None"] + seismic_files.file.tolist(),
            key="seismic_radio"
        )

        seismic_type = None
        if selected_seismic != "None":
            prev_type = st.session_state.get("seismic_type", "2D")
            seismic_type = st.radio(
                "Seismic Type",
                ["2D", "3D"],
                index=0 if prev_type=="2D" else 1,
                key="seismic_type_radio"
            )

            with st.expander("Seismic Parameters", expanded=False):
                if seismic_type == "2D":
                    selected_x = st.text_input("X-axis field / Trace Number", value="Trace Number", key="seismic_2d_x")
                    col1p, col2p = st.columns(2)
                    with col1p:
                        start_trace = st.number_input("Start Trace Number", min_value=1, value=1, key="start_trace")
                        end_trace = st.number_input("End Trace Number", min_value=1, value=1000, key="end_trace")
                    with col2p:
                        start_sample = st.number_input("Start Sample / Time", min_value=0, value=0, key="start_sample")
                        end_sample = st.number_input("End Sample / Time", min_value=1, value=1000, key="end_sample")
                elif seismic_type == "3D":
                    trace_fields = [name for name in dir(segyio.TraceField)
                                    if not name.startswith("_") and isinstance(getattr(segyio.TraceField, name), int)]
                    col1p, col2p = st.columns(2)
                    with col1p:
                        selected_inline = st.selectbox(
                            "Inline Field",
                            trace_fields,
                            index=trace_fields.index("INLINE_3D") if "INLINE_3D" in trace_fields else 0,
                            key="seismic_inline"
                        )
                    with col2p:
                        selected_crossline = st.selectbox(
                            "Crossline Field",
                            trace_fields,
                            index=trace_fields.index("CROSSLINE_3D") if "CROSSLINE_3D" in trace_fields else 0,
                            key="seismic_crossline"
                        )

    # =====================
    # Horizon
    # =====================
    horizon_files = df[df.type=="horizon"]
    with col1.expander("🟫 Horizon Files"):
        selected_horizon = st.multiselect(
            "Select horizon files",
            horizon_files.file.tolist()
        )

    # =====================
    # Fault
    # =====================
    fault_files = df[df.type=="fault"]
    with col1.expander("🔺 Fault Files"):
        selected_fault = st.multiselect(
            "Select fault files",
            fault_files.file.tolist()
        )

    st.markdown("---")
    # =====================
    # Load Selected Files Button
    # =====================
    if st.button("🚀 Load Selected Files"):
        # ---------------------
        # LAS
        # ---------------------
        if selected_las != "None":
            path = las_files[las_files.file==selected_las].path.values[0]
            well_info, curves_df = _load_las_from_path(path)
            st.success(f"LAS loaded: {well_info.get('Well Name','Unknown')}")
            if not curves_df.empty:
                st.dataframe(curves_df, height=250, use_container_width=True)

        # ---------------------
        # Trajectory
        # ---------------------
        if selected_traj:
            traj_paths = [traj_files[traj_files.file==f].path.values[0] for f in selected_traj]
            traj_dict = {}
            for p in traj_paths:
                try:
                    # read file as binary
                    with open(p, "rb") as f:
                        raw = f.read()

                    buf = BytesIO(raw)
                    buf.name = Path(p).name  # IMPORTANT: supaya .name tersedia

                    result = load_trajectory_data(buf)

                    if result is None:
                        continue

                    # handle single or multi return
                    if isinstance(result, dict):
                        traj_dict.update(result)
                    else:
                        name = Path(p).stem
                        traj_dict[name] = result

                except Exception as e:
                    st.warning(f"{Path(p).stem} failed: {e}")
            if traj_dict:
                if len(traj_dict)==1:
                    st.session_state["trajectory_df"] = list(traj_dict.values())[0]
                else:
                    st.session_state["trajectory_df"] = traj_dict
                preview_list = [d.head().assign(well_name=name) for name,d in traj_dict.items()]
                preview_df = pd.concat(preview_list, ignore_index=True)
                st.dataframe(preview_df, use_container_width=True)
                st.caption("Detected wells: "+", ".join(traj_dict.keys()))
            else:
                st.warning("No valid trajectory files")

        # ---------------------
        # Horizon
        # ---------------------
        if selected_horizon:
            horizon_paths = [horizon_files[horizon_files.file==f].path.values[0] for f in selected_horizon]
            dfs = [pd.read_csv(p) for p in horizon_paths]
            st.session_state["horizon_df"] = dfs
            for i, df_h in enumerate(dfs):
                st.dataframe(df_h.head(), use_container_width=True)
            st.success(f"{len(dfs)} horizon loaded")

        # ---------------------
        # Fault
        # ---------------------
        if selected_fault:
            fault_paths = [fault_files[fault_files.file==f].path.values[0] for f in selected_fault]
            dfs = [pd.read_csv(p) for p in fault_paths]
            st.session_state["fault_df"] = dfs
            for i, df_f in enumerate(dfs):
                st.dataframe(df_f.head(), use_container_width=True)
            st.success(f"{len(dfs)} fault loaded")

        # ---------------------
        # Seismic
        # ---------------------
        if selected_seismic != "None":
            selected_seismic_path = seismic_files[seismic_files.file==selected_seismic].path.values[0]
            st.session_state["segy_path"] = selected_seismic_path
            st.session_state["seismic_type"] = seismic_type
            try:
                with segyio.open(selected_seismic_path, "r", strict=False, ignore_geometry=True) as f:

                    # ============================================
                    # 🔥 TIME SAMPLING INFO (CONSISTENT WITH UPLOAD TAB)
                    # ============================================
                    try:
                        dt_microsec = f.bin[segyio.BinField.Interval]
                        dt_ms = dt_microsec / 1000.0
                        dt_sec = dt_microsec * 1e-6
                        fs = 1.0 / dt_sec if dt_sec > 0 else 0
                        nyquist = fs / 2 if fs > 0 else 0

                        # save ke state (penting buat spectral!)
                        st.session_state["dt"] = dt_sec
                        st.session_state["dt_ms"] = dt_ms
                        st.session_state["fs"] = fs
                        st.session_state["nyquist"] = nyquist

                        st.subheader("⏱️ Time Sampling Info")

                        metrics = {
                            "Sample Interval": f"{dt_microsec} µs",
                            "Sample Interval (ms)": f"{dt_ms:.3f} ms",
                            "Sampling Rate": f"{fs:.1f} Hz",
                            "Nyquist Frequency": f"{nyquist:.1f} Hz"
                        }

                        render_cards(metrics, cols_per_row=4)

                        st.caption(
                            f"Time unit: milliseconds (ms) | dt = {dt_ms:.3f} ms | Max freq ≈ {nyquist:.1f} Hz"
                        )

                    except Exception as e:
                        st.warning(f"⚠️ Failed reading sampling info: {e}")
                        
                    if seismic_type == "2D":
                        trace_numbers = list(range(start_trace-1, min(end_trace, f.tracecount)))
                        sample_numbers = np.arange(start_sample, min(end_sample, f.samples.size))
                        cube_2d = np.array([f.trace[i][sample_numbers] for i in trace_numbers])
                        dt = st.session_state.get("dt", None)

                        if dt is not None:
                            time_axis = sample_numbers * dt * 1000  # ms
                        else:
                            time_axis = f.samples[sample_numbers]

                        st.session_state["y_values_2d"] = time_axis
                        st.session_state["seismic_cube_2d"] = cube_2d
                        st.session_state["seismic_cube"] = cube_2d
                        st.write(f"2D Cube shape: {cube_2d.shape}")
                    elif seismic_type == "3D":
                        inline_field = getattr(segyio.TraceField, selected_inline)
                        crossline_field = getattr(segyio.TraceField, selected_crossline)
                        from modules.seismics.seismic_helpers.seismic_io import load_seismic_file
                        cube_3d, header_3d = load_seismic_file(
                            selected_seismic_path,
                            inline_field=inline_field,
                            crossline_field=crossline_field
                        )
                        st.session_state["seismic_cube_3d"] = cube_3d
                        st.session_state["seismic_cube"] = cube_3d
                        st.session_state["seismic_header"] = header_3d
                        st.write(f"3D Cube shape: {cube_3d.shape}")
            except Exception as e:
                st.error(f"Failed to load seismic cube: {e}")

        st.info("Files loaded using standard loaders")
