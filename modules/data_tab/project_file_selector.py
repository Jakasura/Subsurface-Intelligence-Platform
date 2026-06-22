# modules/loaders/project_file_selector.py

import streamlit as st
import pandas as pd

from pathlib import Path
from io import BytesIO, StringIO
import segyio
import numpy as np
import os


from utils.state_manager import load_las_to_state
from utils.render_cards import render_cards
from .horizon_upload import (
    load_horizon_file,
    detect_horizon_dimension,
    DEFAULT_HORIZON_COLORS
)

from .well_uploader import (
    read_las_with_fallback,
    get_well_value,
    detect_depth_column,
    read_table_file,
    parse_excel_headers,
    build_curves_from_dataframe,
    clean_well_info_value,
    replace_null_values,
    build_curve_summary_from_editor
)

from .traj_upload_v2 import load_trajectory_data

def load_well_preview(path):

    ext = Path(path).suffix.lower()

    # ==========================
    # LAS
    # ==========================
    if ext == ".las":

        with open(path, "rb") as f:
            raw = f.read()

        buf = BytesIO(raw)
        buf.name = Path(path).name

        las, used_encoding = (read_las_with_fallback(buf))
        df = las.df().reset_index(drop=False)
        df = replace_null_values(df)

        if len(df.columns):
            df.rename(
                columns={
                    df.columns[0]: "DEPTH"
                },
                inplace=True
            )

        df = (
            df.loc[
                :,
                ~df.columns.duplicated()
            ]
            .copy()
        )
        curves_df = pd.DataFrame([
            {
                "Mnemonic": c.mnemonic,
                "Unit": c.unit,
                "Description": c.descr
            }
            for c in las.curves
        ])

        metadata = {
            "Well Name": clean_well_info_value(
                get_well_value(las, "WELL")
            ),
            "Company": clean_well_info_value(
                get_well_value(las, "COMP")
            ),
            "Field": clean_well_info_value(
                get_well_value(las, "FLD")
            ),
            "Location": clean_well_info_value(
                get_well_value(las, "LOC")
            ),
            "Country": clean_well_info_value(
                get_well_value(las, "CTRY")
            ),
            "Latitude": clean_well_info_value(
                get_well_value(las, "LATI")
            ),
            "Longitude": clean_well_info_value(
                get_well_value(las, "LONG")
            )
        }
        return (
            df,
            curves_df,
            metadata,
            las,
            used_encoding
        )

    # ==========================
    # CSV / XLSX
    # ==========================
    with open(path, "rb") as f:
        raw = BytesIO(f.read())
    raw.name = Path(path).name
    df = read_table_file(raw)

    (
        df,
        curve_unit_map,
        curve_desc_map
    ) = parse_excel_headers(df)

    curves_df = build_curves_from_dataframe(
        df,
        curve_unit_map,
        curve_desc_map
    )

    metadata = {
        "Well Name":
            Path(path).stem,
        "Company":"",
        "Field":"",
        "Location":"",
        "Country":"",
        "Latitude":"",
        "Longitude":""
    }

    return (
        df,
        curves_df,
        metadata,
        None,
        "excel"
    )

def load_project_well_to_state(
    path,
    edited_curve_df,
    metadata
):
    ext = Path(path).suffix.lower()
    if ext == ".las":
        with open(path,"rb") as f:
            raw = f.read()
        buf = BytesIO(raw)
        buf.name = Path(path).name
        las, encoding = read_las_with_fallback(buf)
        df = las.df().reset_index(drop=False)
        df = replace_null_values(df)
        if len(df.columns):
            df.rename(
                columns={
                    df.columns[0]:"DEPTH"
                },
                inplace=True
            )
        df = df.loc[
            :,
            ~df.columns.duplicated()
        ].copy()
    else:
        with open(path,"rb") as f:
            raw = BytesIO(f.read())
        raw.name = Path(path).name
        df = read_table_file(raw)
        df = replace_null_values(df)
        df, unit_map, desc_map = parse_excel_headers(df)
        las = None
        encoding="excel"

    rename_map={}
    for _,row in edited_curve_df.iterrows():
        old=row["Original Curve"]
        new=row["Curve"]

        if (old != new and old in df.columns):
            rename_map[old]=new

    if rename_map:
        df=df.rename(columns=rename_map)

    depth_col = detect_depth_column(df)

    if depth_col and depth_col != "DEPTH":
        df = df.rename(
            columns={
                depth_col: "DEPTH"
            }
        )

    # remove duplicate columns
    df = df.loc[:, ~df.columns.duplicated()].copy()

    keep_curves = (
        edited_curve_df.loc[
            edited_curve_df["Include"],
            "Curve"
        ]
        .tolist()
    )

    # DEPTH wajib ikut
    if "DEPTH" not in keep_curves:
        keep_curves.insert(0, "DEPTH")

    df=df[
        [
            c for c in keep_curves
            if c in df.columns
        ]
    ].copy()

    if "DEPTH" in df.columns:
        df = df.loc[:, ~df.columns.duplicated()].copy()
        df["DEPTH"] = pd.to_numeric(
            df["DEPTH"],
            errors="coerce"
        )
        df = df.dropna(subset=["DEPTH"])
        df = df.sort_values("DEPTH")
        df = df.set_index(
            "DEPTH",
            drop=False
        )

    curve_unit_map={}
    for _,row in edited_curve_df.iterrows():
        curve_unit_map[
            str(row["Curve"]).upper()
        ] = row["Unit"]

    edited_curve_df["Description"] = (
        edited_curve_df["Description"]
        .fillna("")
        .astype(str)
        .replace(
            {
                "nan":"",
                "None":""
            }
        )
        .str.strip()
    )
    curves_final=pd.DataFrame({
        "Mnemonic":
            edited_curve_df.loc[
                edited_curve_df["Include"],
                "Curve"
            ],

        "Unit":
            edited_curve_df.loc[
                edited_curve_df["Include"],
                "Unit"
            ],

        "Description":
            edited_curve_df.loc[
                edited_curve_df["Include"],
                "Description"
            ]

    })

    # =====================================================
    # STATE
    # =====================================================
    load_las_to_state(
        df=df,
        las_obj=las,
        file_name=Path(path).name,
        encoding=encoding,
        well_info=metadata,
        curves_df=curves_final,
        depth_col="DEPTH",
        source="project_folder",
        curve_unit_map=curve_unit_map
    )

    return df, curves_final

def _load_las_from_path(path):
    with open(path, "rb") as f:
        raw = f.read()
    uploaded_like = BytesIO(raw)
    uploaded_like.name = Path(path).name
    las, used_encoding = read_las_with_fallback(uploaded_like)
    df_full = las.df().reset_index(drop=False)
    df_full = replace_null_values(df_full)

    # ensure depth column name
    if len(df_full.columns) > 0:
        df_full.rename(columns={df_full.columns[0]: "DEPTH"}, inplace=True)
    df_full = df_full.loc[:, ~df_full.columns.duplicated()].copy()

    # ============================
    # WELL INFO
    # ============================
    well_info_data = {
        "Well Name": clean_well_info_value(
            get_well_value(las, "WELL")
        ),
        "Company": clean_well_info_value(
            get_well_value(las, "COMP")
        ),
        "Field": clean_well_info_value(
            get_well_value(las, "FLD")
        ),
        "Location": clean_well_info_value(
            get_well_value(las, "LOC")
        ),
        "Country": clean_well_info_value(
            get_well_value(las, "CTRY")
        ),
        "Date": clean_well_info_value(
            get_well_value(las, "DATE")
        ),
        "Latitude": clean_well_info_value(
            get_well_value(las, "LATI")
        ),
        "Longitude": clean_well_info_value(
            get_well_value(las, "LONG")
        ),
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
    if "project_horizon_detect" not in st.session_state:
        st.session_state["project_horizon_detect"] = {}

    col1, col2 = st.columns(2)
    # =====================
    # Well
    # =====================
    well_files = df[df.type=="well"]
    with col1.expander("🛢️ Well Data", expanded=True):
        selected_well = st.radio(
            "Choose Well",
            ["None"] + well_files.file.tolist(),
            key="project_well_selector"
        )
        preview_df = pd.DataFrame()

        curves_df = pd.DataFrame(
            columns=[
                "Mnemonic",
                "Unit",
                "Description"
            ]
        )
        metadata = {
            "Well Name": "",
            "Company": "",
            "Field": "",
            "Location": "",
            "Country": "",
            "Latitude": "",
            "Longitude": ""
        }

        selected_path = None
        encoding = None

        if selected_well != "None":
            selected_path = (
                well_files[
                    well_files.file == selected_well
                ]
                .path
                .values[0]
            )
            (
                preview_df,
                curves_df,
                metadata,
                las_obj,
                encoding
            ) = load_well_preview(selected_path)

        st.markdown("### Well Metadata")

        meta_col1, meta_col2, meta_col3 = st.columns(3)
        with meta_col1:
            well_name = st.text_input(
                "Well Name",
                value=metadata.get("Well Name", ""),
                key=f"well_name_{selected_well}"
            )

        with meta_col2:
            company = st.text_input(
                "Company",
                value=metadata.get("Company", ""),
                key=f"company_{selected_well}"
            )

        with meta_col3:
            field = st.text_input(
                "Field",
                value=metadata.get("Field",""),
                key=f"field_{selected_well}"
            )

        col4,col5 = st.columns(2)
        with col4:
            latitude = st.text_input(
                "Latitude",
                value=metadata.get("Latitude", ""),
                key=f"lat_{selected_well}"
            )

        with col5:
            longitude = st.text_input(
                "Longitude",
                value=metadata.get("Longitude", ""),
                key=f"lon_{selected_well}"
            )

        location = st.text_input(
            "Location",
            value=metadata.get("Location", ""),
            key=f"loc_{selected_well}"
        )

        country = st.text_input(
            "Country",
            value=metadata.get("Country", ""),
            key=f"country_{selected_well}"
        )

        curve_summary_df = pd.DataFrame()
        edited_curve_df = pd.DataFrame()

        if not curves_df.empty:
            curve_editor_df = pd.DataFrame({
                "Include": True,
                "Original Curve":
                    curves_df["Mnemonic"].astype(str),
                "Curve":
                    curves_df["Mnemonic"].astype(str),
                "Unit":
                    curves_df["Unit"]
                    .fillna("")
                    .astype(str),
                "Description":
                    curves_df["Description"]
                    .fillna("")
                    .astype(str)
            })

            edited_curve_df = st.data_editor(
                curve_editor_df,
                column_config={
                    "Original Curve":
                        st.column_config.TextColumn(
                            disabled=True
                        )
                },
                use_container_width=True,
                hide_index=True,
                num_rows="fixed",
                key=f"curve_editor_{selected_well}"
            )

            curve_summary_df = build_curve_summary_from_editor(
                preview_df,
                edited_curve_df
            )
        with st.expander("👁 Data Preview"):
            if not preview_df.empty:
                st.dataframe(preview_df.head(100), use_container_width=True)
            else:
                st.info("Select well file first")

        with st.expander("📊 Curve Summary"):
            if not curve_summary_df.empty:
                st.dataframe(curve_summary_df, use_container_width=True)
            else:
                st.info("No curve summary available")

        st.session_state["project_well_config"] = {
            "path": selected_path,
            "encoding": encoding,
            "metadata": {
                "Well Name": clean_well_info_value(well_name),
                "Company": clean_well_info_value(company),
                "Field": clean_well_info_value(field),
                "Location": clean_well_info_value(location),
                "Country": clean_well_info_value(country),
                "Latitude": clean_well_info_value(latitude),
                "Longitude": clean_well_info_value(longitude)
            },
            "curve_editor": edited_curve_df
        }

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

        if selected_horizon:
            st.markdown("### Horizon Settings")
            horizon_config = {}
            for i, hfile in enumerate(selected_horizon):
                path = (horizon_files[ horizon_files.file == hfile]
                    .path
                    .values[0]
                )
                
                detected_dimension = (
                    st.session_state["project_horizon_detect"
                    ].get(path)
                )
                if detected_dimension is None:
                    try:
                        with open(path, "rb") as f:
                            raw = BytesIO(f.read())

                        raw.name = Path(path).name
                        df_h_preview = (load_horizon_file(raw))
                        if df_h_preview is not None:
                            detected_dimension = (detect_horizon_dimension(df_h_preview))
                        else:
                            detected_dimension = "3D"
                    except Exception:
                        detected_dimension = "3D"
                    st.session_state["project_horizon_detect"][path] = detected_dimension
                default_name = Path(hfile).stem
                col_a, col_b, col_c = (st.columns([3,1,1]))

                with col_a:
                    display_name = st.text_input(
                        "Name",
                        value=default_name,
                        key=f"hname_{hfile}"
                    )

                    st.caption(f"🤖 Auto-detected: "f"{detected_dimension}")
                with col_b:
                    color = st.color_picker(
                        "Color",
                        value=DEFAULT_HORIZON_COLORS[
                            i % len(DEFAULT_HORIZON_COLORS)
                        ],
                        key=f"hcolor_{hfile}"
                    )

                with col_c:
                    dimension = st.selectbox(
                        "Type",
                        ["2D", "3D"],
                        index=(0 if detected_dimension == "2D" else 1),
                        help=(
                            "Automatically detected "
                            "from horizon geometry"
                        ),
                        key=f"hdim_{hfile}"
                    )

                horizon_config[hfile] = {
                    "display_name":display_name,
                    "color":color,
                    "dimension":dimension,
                    "auto_detected":detected_dimension
                }

            st.session_state["project_horizon_config"] = horizon_config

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
        # Well
        # ---------------------
        if selected_well != "None":
            well_path = (
                well_files[
                    well_files.file == selected_well
                ]
                .path
                .values[0]
            )

            config = st.session_state.get("project_well_config", {})
            edited_curve_df = config.get("curve_editor")
            metadata = config.get("metadata")
            if edited_curve_df is not None:
                df_loaded, curves_loaded = (
                    load_project_well_to_state(
                        well_path,
                        edited_curve_df,
                        metadata
                    )
                )

                st.success(f"✅ Well loaded: {selected_well}")
                st.dataframe(curves_loaded,use_container_width=True)
            else:
                st.warning("Curve editor configuration missing")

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
            project_horizons_2d = st.session_state.get("horizon_2d_data", {})
            project_horizons_3d = st.session_state.get("horizon_3d_data", {})

            loaded_count = 0
            for i, horizon_name in enumerate(selected_horizon):
                try:
                    path = horizon_files[
                        horizon_files.file == horizon_name
                    ].path.values[0]

                    with open(path, "rb") as f:
                        raw = BytesIO(f.read())
                    raw.name = Path(path).name
                    df_h = load_horizon_file(raw)
                    if df_h is None:
                        continue

                    cfg = horizon_config.get(horizon_name, {})
                    display_name = cfg.get("display_name", Path(path).stem)
                    dimension = cfg.get(
                        "dimension",
                        detect_horizon_dimension(
                            df_h
                        )
                    )
                    color = cfg.get(
                        "color",
                        DEFAULT_HORIZON_COLORS[
                            i % len(
                                DEFAULT_HORIZON_COLORS
                            )
                        ]
                    )

                    horizon_info = {
                        "data": df_h,
                        "color": color,
                        "dimension": dimension
                    }
                    if dimension == "2D":
                        project_horizons_2d[
                            display_name
                        ] = horizon_info
                    else:
                        project_horizons_3d[
                            display_name
                        ] = horizon_info

                    st.write(f"Loaded Horizon: "f"{display_name}")
                    st.dataframe(df_h.head(), use_container_width=True)
                    loaded_count += 1
                except Exception as e:
                    st.warning(f"{horizon_name} failed: {e}")

            st.session_state[
                "horizon_2d_data"
            ] = project_horizons_2d

            st.session_state[
                "horizon_3d_data"
            ] = project_horizons_3d

            st.success(
                f"{loaded_count} horizon loaded "
                f"({len(project_horizons_2d)} 2D + "
                f"{len(project_horizons_3d)} 3D)"
            )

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
