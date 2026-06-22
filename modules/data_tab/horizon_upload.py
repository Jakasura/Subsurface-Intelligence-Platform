import streamlit as st
import pandas as pd
import os
import io

from .horizon_cloud_loader import render_cloud_horizon_uploader

DEFAULT_HORIZON_COLORS = [

    "#E6194B",
    "#3CB44B",
    "#FFE119",
    "#4363D8",
    "#F58231",
    "#911EB4",
    "#46F0F0",
    "#F032E6",
    "#BCF60C",
    "#FABEBE",

    "#008080",
    "#E6BEFF",
    "#9A6324",
    "#FFFAC8",
    "#800000",
    "#AAFFC3",
    "#808000",
    "#FFD8B1",
    "#000075",
    "#808080",

    "#FF6B6B",
    "#4ECDC4",
    "#45B7D1",
    "#96CEB4",
    "#FFEEAD",
    "#D4A5A5",
    "#9B59B6",
    "#3498DB",
    "#1ABC9C",
    "#F39C12",

    "#E74C3C",
    "#2ECC71",
    "#34495E",
    "#16A085",
    "#27AE60",
    "#2980B9",
    "#8E44AD",
    "#D35400",
    "#C0392B",
    "#7F8C8D",
]

def detect_horizon_dimension(df):

    required = [
        "INLINE",
        "CROSSLINE",
        "TWT_MS"
    ]

    if not all(c in df.columns for c in required):
        return "UNKNOWN"

    n_il = df["INLINE"].nunique()
    n_xl = df["CROSSLINE"].nunique()

    n_points = len(df)
    if n_il <= 1 or n_xl <= 1:
        return "2D"

    if n_points < 5 * min(n_il, n_xl):
        return "2D"

    return "3D"

# ==========================================
# Horizon Parser
# ==========================================
def load_horizon_file(file):

    if file is None:
        return None

    file.seek(0)
    try:

        content = file.read().decode("utf-8", errors="ignore")
        lines = [
            l.strip()
            for l in content.splitlines()
            if l.strip()
        ]

        header_idx = None
        for i, line in enumerate(lines):
            upper = line.upper()
            if (
                "INLINE" in upper
                and (
                    "CROSSLINE" in upper
                    or "XLINE" in upper
                    or "CR" in upper
                )
            ):
                header_idx = i
                break

        if header_idx is None:
            raise ValueError(
                "Cannot find INLINE/CROSSLINE header"
            )

        text = "\n".join(lines[header_idx:])
        df = pd.read_csv(
            io.StringIO(text),
            sep=r"\s+|,|;",
            engine="python"
        )

        df.columns = (df.columns
            .str.strip()
            .str.upper()
        )

        rename_map = {
            "XLINE": "CROSSLINE",
            "CR": "CROSSLINE",
            "SSLINE": "CROSSLINE",
            "TIME": "TWT_MS",
            "TWT": "TWT_MS"
        }

        df = df.rename(columns=rename_map)
        for col in [
            "INLINE",
            "CROSSLINE",
            "TWT_MS"
        ]:

            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        return df

    except Exception as e:
        st.error(f"Failed reading {file.name}: {e}")

        return None

# ==========================================
# UI
# ==========================================
def render_horizon_upload():
    st.subheader("Upload Horizon")
    source = st.radio(
        "Source",
        [
            "Local Upload",
            "Google Drive / Cloud"
        ],
        horizontal=True,
        key="horizon_source"
    )

    horizon_files = None

    # LOCAL
    if source == "Local Upload":
        horizon_files = st.file_uploader(
            "Upload Horizon File(s)",
            type=[
                "csv",
                "txt",
                "dat",
                "xyz"
            ],
            accept_multiple_files=True,
            key="horizon_local"
        )
    else:
        horizon_files = render_cloud_horizon_uploader()

    if not horizon_files:
        st.info("No horizon uploaded")
        return
    
    if st.button(
        "📂 Load Horizon Files",
        use_container_width=True
    ):

        horizon_pending = {}
        for i, file in enumerate(horizon_files):

            df = load_horizon_file(file)

            if df is None:
                continue

            filename = os.path.splitext(
                file.name
            )[0]

            dimension = detect_horizon_dimension(df)

            horizon_pending[filename] = {
                "data": df,
                "display_name": filename,
                "color": DEFAULT_HORIZON_COLORS[
                    i % len(DEFAULT_HORIZON_COLORS)
                ],
                "dimension": dimension
            }

        st.session_state["horizon_pending"] = (horizon_pending)
    horizon_pending = st.session_state.get("horizon_pending", {})
    if not horizon_pending:
        return

    st.success(f"{len(horizon_pending)} horizon ready")
    st.subheader("✏️ Edit Horizon Name")
    editor_df = pd.DataFrame([

        {
            "File": key,
            "Name": item["display_name"],
            "Dimension": item.get(
                "dimension",
                "3D"
            ),
            "Color": item["color"]
        }

        for key, item in horizon_pending.items()

    ])


    edited_table = st.data_editor(
        editor_df,
        hide_index=True,
        use_container_width=True,
        key="horizon_editor",
        column_config={
            "File": st.column_config.TextColumn(disabled=True),
            "Name": st.column_config.TextColumn(),
            "Dimension": st.column_config.SelectboxColumn(
                options=[
                    "2D",
                    "3D"
                ]
            ),
            "Color": st.column_config.TextColumn()
        }

    )
    for _, row in edited_table.iterrows():
        key = row["File"]
        horizon_pending[key]["display_name"] = (row["Name"])
        horizon_pending[key]["color"] = (row["Color"])
        horizon_pending[key]["dimension"] = (row["Dimension"])

    st.markdown("### 🎨 Horizon Colors")
    for key, item in horizon_pending.items():
        item["color"] = st.color_picker(
            item["display_name"],
            value=item["color"],
            key=f"horizon_color_{key}"
        )

    # PREVIEW
    with st.expander("🗺️ Horizon Preview", expanded=False):
        preview_names = [
            item["display_name"]
            for item in horizon_pending.values()
        ]

        selected_horizon = st.selectbox("Preview Horizon", preview_names)
        selected_info = None

        for item in horizon_pending.values():
            if item["display_name"] == selected_horizon:
                selected_info = item
                break

        if selected_info:

            df = selected_info["data"]
            st.info(
                f"Detected Horizon Type: "
                f"{selected_info.get('dimension','UNKNOWN')}"
            )
            st.dataframe(df.head(), use_container_width=True)
            st.color_picker(
                "Preview Color",
                value=selected_info["color"],
                disabled=True
            )

    st.divider()

    if st.button(
        "📥 Import Horizon to Project",
        type="primary"
    ):

        project_horizons_2d = st.session_state.get("horizon_2d_data", {})
        project_horizons_3d = st.session_state.get("horizon_3d_data", {})

        for item in horizon_pending.values():
            target = (
                project_horizons_2d
                if item.get("dimension") == "2D"
                else project_horizons_3d
            )

            target[item["display_name"]] = {
                "data": item["data"],
                "color": item["color"],
                "dimension": item["dimension"]
            }

        st.session_state["horizon_2d_data"] = project_horizons_2d
        st.session_state["horizon_3d_data"] = project_horizons_3d
        st.success(
            f"{len(project_horizons_2d)} 2D horizons + "
            f"{len(project_horizons_3d)} 3D horizons imported"
        )
        del st.session_state["horizon_pending"]