import streamlit as st
import numpy as np


def select_volume_ui(channel_name, key_prefix):

    st.markdown(f"### {channel_name} channel")

    source = st.selectbox(
        "Input Source",
        ["Seismic", "Attribute", "Spectral"],
        key=f"{key_prefix}_source"
    )

    vol = None
    name = None

    # =====================================
    # SEISMIC
    # =====================================
    if source == "Seismic":

        vol = st.session_state.get("seismic_cube")
        name = "Seismic"

        st.caption("Using main seismic cube")

    # =====================================
    # ATTRIBUTE
    # =====================================
    elif source == "Attribute":

        attr_dict = st.session_state.get("attr_results", {})

        if not attr_dict:
            st.warning("No attributes found")
            return None

        name = st.selectbox(
            "Attribute",
            list(attr_dict.keys()),
            key=f"{key_prefix}_attr"
        )

        vol = attr_dict[name]["data"]

    # =====================================
    # SPECTRAL
    # =====================================
    else:

        spec_dict = st.session_state.get("spectral_results", {})

        if not spec_dict:
            st.warning("No spectral volumes found")
            return None

        name = st.selectbox(
            "Spectral volume",
            list(spec_dict.keys()),
            key=f"{key_prefix}_spec"
        )

        vol = spec_dict[name]["data"]

    # =====================================
    # INFO PANEL
    # =====================================
    if vol is not None:

        vmin = float(np.nanmin(vol))
        vmax = float(np.nanmax(vol))

        st.caption(
            f"{source} → {name} | shape={vol.shape} | "
            f"min={vmin:.3f} | max={vmax:.3f}"
        )

        return {
            "name": name,
            "source": source,
            "data": vol,
            "shape": vol.shape
        }

    return None