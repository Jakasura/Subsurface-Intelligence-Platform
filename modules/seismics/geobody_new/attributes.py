import numpy as np
import streamlit as st
from utils.render_cards import render_cards


def get_input_volume(source="Attribute"):
    vol = None

    with st.container():
        st.markdown("### 🧠 Input Volume Loader")

        # =====================================
        # ATTRIBUTE SOURCE
        # =====================================
        if source == "Attribute":
            attr_dict = st.session_state.get("attr_results", {})
            if not attr_dict:
                st.warning("⚠️ No attribute available in session_state['attr_results']")
                return None

            attr_name = st.selectbox(
                "Select Attribute",
                list(attr_dict.keys()),
                key="geo_attr_select"
            )
            vol = attr_dict[attr_name].get("data", None)

            with st.expander("🔍 Debug Info (Attribute)", expanded=False):
                st.write("Selected Attribute:", attr_name)
                st.write("Available Attributes:", list(attr_dict.keys()))

                if vol is not None:
                    st.write("Type:", type(vol))
                    st.write("Shape:", getattr(vol, "shape", None))
                    try:
                        st.write("Min:", float(np.nanmin(vol)))
                        st.write("Max:", float(np.nanmax(vol)))
                        st.write("Mean:", float(np.nanmean(vol)))
                        st.write("NaN Count:", int(np.isnan(vol).sum()))
                    except Exception as e:
                        st.error(f"Stat computation error: {e}")
                else:
                    st.error("Volume data is None")

            if vol is not None:
                st.markdown("### Volume Info")
                vol_min = np.nanmin(vol) if not np.isnan(vol).all() else None
                vol_max = np.nanmax(vol) if not np.isnan(vol).all() else None

                render_cards(
                    {
                        "Shape": str(vol.shape),
                        "Min": f"{vol_min:.3f}" if vol_min is not None else "-",
                        "Max": f"{vol_max:.3f}" if vol_max is not None else "-"
                    },
                    cols_per_row=3
                )

        # =====================================
        # SEISMIC SOURCE
        # =====================================
        elif source == "Seismic":
            vol = st.session_state.get("seismic_cube")

            with st.expander("🔍 Debug Info (Seismic)", expanded=False):
                if vol is None:
                    st.error("Seismic cube is None")
                else:
                    st.write("Shape:", getattr(vol, "shape", None))
                    st.write("Min:", float(np.nanmin(vol)))
                    st.write("Max:", float(np.nanmax(vol)))
                    st.write("Mean:", float(np.nanmean(vol)))

            if vol is not None:
                st.markdown("### Volume Info")
                vol_min = np.nanmin(vol) if not np.isnan(vol).all() else None
                vol_max = np.nanmax(vol) if not np.isnan(vol).all() else None

                render_cards(
                    {
                        "Shape": str(vol.shape),
                        "Min": f"{vol_min:.3f}" if vol_min is not None else "-",
                        "Max": f"{vol_max:.3f}" if vol_max is not None else "-"
                    },
                    cols_per_row=3
                )

        # =====================================
        # SPECTRAL RGB
        # =====================================
        elif source == "Spectral":

            rgb_state = st.session_state.get("rgb_quick") or st.session_state.get("rgb_stft")

            if rgb_state is None:
                st.warning("⚠️ Spectral RGB not available")
                return None

            cube = rgb_state["cube"]

            if rgb_state is None:
                st.warning("⚠️ Spectral RGB not available")
                return None

            mode_type = rgb_state.get("mode", "unknown")

            mode = st.selectbox(
                "RGB Mode",
                ["Luminance (Recommended)", "R", "G", "B"],
                key="geo_spec_rgb_mode"
            )

            if mode == "R":
                vol = rgb_state["r"]

            elif mode == "G":
                vol = rgb_state["g"]

            elif mode == "B":
                vol = rgb_state["b"]

            else:
                vol = rgb_state.get("rgb_scalar", None)

            with st.expander("🔍 Debug Info (Spectral RGB)", expanded=False):

                st.write("Source mode:", mode_type)

                freqs = rgb_state.get("freqs_selected")
                if freqs:
                    st.write(
                        f"Freq → R:{freqs[0]:.1f}Hz "
                        f"G:{freqs[1]:.1f}Hz "
                        f"B:{freqs[2]:.1f}Hz"
                    )

                if vol is not None:
                    st.write("Shape:", vol.shape)
                    st.write("Min:", float(np.nanmin(vol)))
                    st.write("Max:", float(np.nanmax(vol)))
                    st.write("Mean:", float(np.nanmean(vol)))

            if vol is not None:
                st.markdown("### Volume Info (Spectral RGB)")

                render_cards(
                    {
                        "Mode": mode_type,
                        "Channel": mode,
                        "Shape": str(vol.shape),
                        "Min": f"{np.nanmin(vol):.3f}",
                        "Max": f"{np.nanmax(vol):.3f}"
                    },
                    cols_per_row=4
                )

        # =====================================
        # ATTRIBUTE RGB BLEND
        # =====================================
        elif source == "RGB Blend":
            rgb_state = st.session_state.get("rgb_attr_blend")
            if not rgb_state or rgb_state["cube"] is None:
                st.warning("⚠️ RGB attribute blend not found. Generate RGB first.")
                return None

            mode = st.selectbox(
                "RGB Mode",
                ["Luminance (Recommended)", "R", "G", "B"],
                key="geo_attr_rgb_mode"
            )

            r = rgb_state["channels"]["r"]
            g = rgb_state["channels"]["g"]
            b = rgb_state["channels"]["b"]

            if mode == "R":
                vol = r
            elif mode == "G":
                vol = g
            elif mode == "B":
                vol = b
            else:
                vol = 0.299 * r + 0.587 * g + 0.114 * b

            with st.expander("🔍 Debug Info (Attribute RGB)", expanded=False):
                st.write("Mode:", mode)
                st.write("Sources:")
                st.write("R:", rgb_state["meta"]["r_name"])
                st.write("G:", rgb_state["meta"]["g_name"])
                st.write("B:", rgb_state["meta"]["b_name"])
                st.write("Shape:", vol.shape)
                st.write("Min:", float(np.nanmin(vol)))
                st.write("Max:", float(np.nanmax(vol)))
                st.write("Mean:", float(np.nanmean(vol)))

            st.markdown("### Volume Info (RGB Attribute Blend)")
            render_cards(
                {
                    "Mode": mode,
                    "Shape": str(vol.shape),
                    "Min": f"{np.nanmin(vol):.3f}",
                    "Max": f"{np.nanmax(vol):.3f}"
                },
                cols_per_row=4
            )

        # =====================================
        # UNKNOWN
        # =====================================
        else:
            st.error(f"Unknown source: {source}")
            return None

        # =====================================
        # VALIDATION
        # =====================================
        if vol is None:
            st.warning("⚠️ Volume is None")
            return None

        if not hasattr(vol, "ndim") or vol.ndim != 3:
            st.error(
                f"Invalid volume dimension → expected 3D, got {getattr(vol,'ndim',None)}"
            )
            return None

        return np.asarray(vol)


def preprocess_attribute(attr, smooth_sigma=0, use_abs=False):
    if attr is None:
        return None

    if use_abs:
        attr = np.abs(attr)

    if smooth_sigma > 0:
        from scipy.ndimage import gaussian_filter
        attr = gaussian_filter(attr, sigma=smooth_sigma)

    return attr