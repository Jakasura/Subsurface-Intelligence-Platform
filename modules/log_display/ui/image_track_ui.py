import streamlit as st
import copy

from ..utils.render_image_excel_csv_uploader import (
    render_image_excel_csv_uploader,
    df_to_image_log
)

# =========================================
# DEFAULT GRADIENTS
# =========================================
DENSITY_GRADIENT = {
    "metadata": {"name": "Density"},
    "resource": {
        "gradients": [
            {"position": 0, "color": "#FFFFFF"},
            {"position": 0.25, "color": "#ffff00"},
            {"position": 0.5, "color": "#e09e05"},
            {"position": 0.75, "color": "#b30d0d"},
            {"position": 1, "color": "#380800"}
        ],
        "minValue": 1.75,
        "maxValue": 2.95
    }
}

RESISTIVITY_GRADIENT = {
    "metadata": {"name": "Resistivity"},
    "resource": {
        "gradients": [
            {"position": 0, "color": "#380800"},
            {"position": 0.5, "color": "#d16d07"},
            {"position": 0.75, "color": "#ffff4c"},
            {"position": 1, "color": "#FFFFFF"}
        ],
        "minValue": 0.2,
        "maxValue": 200
    }
}

# =========================================
# MAIN UI
# =========================================
def render_image_track_ui(track_dict: dict, t: str):

    # =========================
    # INIT STATE
    # =========================
    track_dict.setdefault("image_items", [])

    if "image_tracks" not in st.session_state:
        st.session_state.image_tracks = {
            "data": None,
            "items": [],
            "source": None,
            "file_name": None
        }

    # =====================================
    # 📂 DATA SOURCE (EXPANDER)
    # =====================================
    with st.expander("📂 Image Data Source", expanded=True):
        result = render_image_excel_csv_uploader(track_dict, t)

    # =====================================
    # ⚙️ IMAGE PROPERTIES (EXPANDER)
    # =====================================
    with st.expander("⚙️ Image Log Properties", expanded=True):

        col1, col2 = st.columns(2)

        with col1:
            left = st.number_input("Left Value", value=2.2, key=f"left_{t}")

        with col2:
            right = st.number_input("Right Value", value=2.75, key=f"right_{t}")

        # 🔥 VALIDATION
        if left == right:
            st.warning("Left and Right value cannot be the same")

        if left > right:
            left, right = right, left  # auto swap

        orientation = st.selectbox(
            "Orientation",
            ["Normal", "Reverse", "Shift"],
            key=f"orient_{t}"
        )

        shift = st.slider("Shift", -10, 10, 0, key=f"shift_{t}")

        colormap_choice = st.selectbox(
            "Gradient Map",
            ["Density", "Resistivity", "Viridis", "Hot", "Seismic"],
            key=f"cmap_{t}"
        )

    # =========================
    # SAVE CONFIG
    # =========================
    track_dict.update({
        "left_value": left,
        "right_value": right,
        "orientation": orientation.lower(),
        "shift": shift if orientation.lower() == "shift" else 0,
    })

    # =====================================
    # 🎨 COLOR MAP (LOGIC)
    # =====================================
    cmap_choice = colormap_choice.lower()

    if cmap_choice == "density":

        cmap = copy.deepcopy(DENSITY_GRADIENT)
        cmap["resource"]["minValue"] = left
        cmap["resource"]["maxValue"] = right

        track_dict["colormap"] = cmap

    elif cmap_choice == "resistivity":

        cmap = copy.deepcopy(RESISTIVITY_GRADIENT)
        cmap["resource"]["minValue"] = left
        cmap["resource"]["maxValue"] = right

        track_dict["colormap"] = cmap

    else:
        track_dict["colormap"] = cmap_choice

    # =====================================
    # 🔗 SYNC ITEMS
    # =====================================
    items = result.get("image_items", [])
    st.session_state.image_tracks["items"] = items

    track_dict["image_items"] = items
    track_dict["type"] = "image"

    # =====================================
    # 🧠 BUILD IMAGE LOG (EXPANDER)
    # =====================================
    with st.expander("🧠 Image Processing", expanded=False):

        df = st.session_state.get("image_table_df")

        if df is not None and not df.empty:

            try:
                image_log = df_to_image_log(df)

                track_dict["image_log"] = image_log
                st.session_state[f"image_log_{t}"] = image_log

                # 🔥 SYNC GLOBAL TRACK UI
                if "tracks_ui" in st.session_state:
                    for tr in st.session_state["tracks_ui"]:
                        if tr.get("name") == track_dict.get("name"):
                            tr["image_log"] = image_log

                st.success("Image log successfully parsed")

            except Exception as e:
                st.error(f"Image parsing error: {e}")

        else:
            st.warning("⚠️ Please upload image CSV/Excel first")

    # =====================================
    # 🐞 DEBUG PANEL (EXPANDER)
    # =====================================
    with st.expander("🐞 Image Debug", expanded=False):
        st.write("Track keys:", list(track_dict.keys()))
        st.write("Colormap:", track_dict.get("colormap"))
        st.write("Left / Right:", left, right)
        st.write("Orientation:", track_dict.get("orientation"))
        st.write("Shift:", track_dict.get("shift"))
        st.write("Has image_log:", "image_log" in track_dict)

    return track_dict