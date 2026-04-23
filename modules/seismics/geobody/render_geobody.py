import streamlit as st
import numpy as np
from modules.seismics.geobody.geobody_core import extract_geobody
from modules.seismics.seismic_helpers.seismic_viewer import interactive_3d_geobody_viewer

def render_geobody():

    st.subheader("🧊 Geobody Extraction")

    # ---------------------------
    # INIT STATE (SAFE)
    # ---------------------------
    for key in ["geobody_mask", "geobody_label", "geobody_sizes", "geobody_largest"]:
        if key not in st.session_state:
            st.session_state[key] = None

    # ---------------------------
    # INPUT SOURCE
    # ---------------------------
    source = st.selectbox("Input Source", ["Seismic", "Attribute"])

    cube = st.session_state.get("attr_result") if source == "Attribute" \
        else st.session_state.get("seismic_cube")

    if cube is None:
        st.warning("No cube available")
        return

    # ---------------------------
    # UI CONTROL
    # ---------------------------
    col1, col2, col3 = st.columns(3)

    mode = col1.selectbox("Mode", ["above", "below", "range"])
    connectivity = col2.selectbox("Connectivity", [1, 2, 3])
    min_size = col3.number_input("Min Size", 10, 100000, 100)

    # Threshold
    if mode == "range":
        low = st.slider("Low Threshold", float(np.min(cube)), float(np.max(cube)), float(np.min(cube)))
        high = st.slider("High Threshold", float(np.min(cube)), float(np.max(cube)), float(np.max(cube)))
        threshold = None
    else:
        threshold = st.slider("Threshold", float(np.min(cube)), float(np.max(cube)), 0.0)
        low, high = None, None

    apply_morphology = st.checkbox("Apply Morphology Filter", value=True)
    highlight_largest = st.checkbox("Highlight Largest Body", value=True)

    col_run, col_reset = st.columns(2)
    run = col_run.button("🚀 Extract Geobody")
    reset = col_reset.button("🧹 Reset")

    # ---------------------------
    # RESET
    # ---------------------------
    if reset:
        for key in ["geobody_mask", "geobody_label", "geobody_sizes", "geobody_largest"]:
            st.session_state[key] = None
        st.success("Reset done")
        return

    # ---------------------------
    # PROCESS
    # ---------------------------
    if run:
        with st.spinner("Extracting..."):

            mask, labeled, sizes = extract_geobody(
                cube,
                mode=mode,
                threshold=threshold,
                threshold_low=low,
                threshold_high=high,
                min_size=min_size,
                connectivity=connectivity,
                apply_morphology=apply_morphology
            )

            # largest body
            largest = None
            if sizes is not None and len(sizes) > 0:
                largest_label = np.argmax(sizes) + 1
                largest = (labeled == largest_label)

            st.session_state["geobody_mask"] = mask
            st.session_state["geobody_label"] = labeled
            st.session_state["geobody_sizes"] = sizes
            st.session_state["geobody_largest"] = largest

            st.success(f"{len(sizes) if sizes is not None else 0} bodies detected")

    # ---------------------------
    # SAFE LOAD STATE
    # ---------------------------
    mask = st.session_state.get("geobody_mask")
    labeled = st.session_state.get("geobody_label")
    sizes = st.session_state.get("geobody_sizes")
    largest = st.session_state.get("geobody_largest")

    if mask is None or labeled is None or sizes is None:
        st.info("Run geobody extraction first")
        return

    # ---------------------------
    # VISUALIZATION
    # ---------------------------
    st.markdown("### 🎯 Visualization")

    slice_type = st.radio("Slice Type", ["Inline", "Crossline", "Time"], horizontal=True)

    if slice_type == "Inline":
        idx = st.slider("Inline", 0, mask.shape[0]-1, mask.shape[0]//2)
        img = mask[idx, :, :]

    elif slice_type == "Crossline":
        idx = st.slider("Crossline", 0, mask.shape[1]-1, mask.shape[1]//2)
        img = mask[:, idx, :]

    else:
        idx = st.slider("Time", 0, mask.shape[2]-1, mask.shape[2]//2)
        img = mask[:, :, idx]

    st.image(img, caption="Geobody Slice")

    # ---------------------------
    # LARGEST BODY (🔥)
    # ---------------------------
    if highlight_largest and largest is not None:
        st.markdown("### ⭐ Largest Geobody")

        if slice_type == "Inline":
            preview = largest[idx, :, :]
        elif slice_type == "Crossline":
            preview = largest[:, idx, :]
        else:
            preview = largest[:, :, idx]

        st.image(preview, caption="Largest Body")

        st.metric("Largest Body Volume", int(np.sum(largest)))

    # ---------------------------
    # LABEL SELECTION
    # ---------------------------
    if sizes is not None and len(sizes) > 0:

        st.markdown("### 🔍 Select Geobody")

        label_id = st.slider("Label ID", 1, len(sizes), 1)

        selected = (labeled == label_id)

        if slice_type == "Inline":
            preview = selected[idx, :, :]
        elif slice_type == "Crossline":
            preview = selected[:, idx, :]
        else:
            preview = selected[:, :, idx]

        st.image(preview, caption="Selected Body")

        volume = np.sum(selected)
        st.metric("Voxel Count", int(volume))

    # ---------------------------
    # 3D VIEW (🔥 NEW)
    # ---------------------------
    st.markdown("### 🌍 3D Geobody Viewer")

    show_3d = st.checkbox("Enable 3D Viewer", value=True)

    if show_3d:

        header = st.session_state.get("seismic_header", {})

        interactive_3d_geobody_viewer(
            cube=cube,
            mask=mask,
            header=header,
            key_prefix="geobody_3d"
        )