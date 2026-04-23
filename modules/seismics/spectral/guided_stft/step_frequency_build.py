import streamlit as st
import time
from .stft_model_volume import STFTVolume
import numpy as np
from .step_spectrogram import compute_full_spectrogram

def build_stft_volume(cube, dt, config, selected_freqs, header=None):

    n_il, n_xl, n_t = cube.shape

    inline = np.asarray(header["inlines"]) if header and "inlines" in header else np.arange(n_il)
    crossline = np.asarray(header["crosslines"]) if header and "crosslines" in header else np.arange(n_xl)

    if header and "sample_interval_ms" in header:
        dt_ms = header["sample_interval_ms"]
        time = np.arange(n_t) * dt_ms
        dt_used = dt_ms / 1000.0
    else:
        time = np.arange(n_t) * dt * 1000
        dt_used = dt

    volume = np.zeros((n_il, n_xl, n_t, len(selected_freqs)), dtype=np.float32)

    for il in range(n_il):
        for xl in range(n_xl):

            trace = cube[il, xl, :]

            freqs, spec = compute_full_spectrogram(
                trace,
                dt_used,
                config,
                event_idx=None
            )

            # 🔥 FIX 4: SAFE INDEX MAPPING
            for i, f in enumerate(selected_freqs):
                f_idx = int(np.argmin(np.abs(freqs - f)))

                f_idx = np.clip(f_idx, 0, len(freqs)-1)

                volume[il, xl, :, i] = spec[f_idx, :]

    return STFTVolume(
        data=volume,
        inline=inline,
        crossline=crossline,
        time=time,
        freqs=np.array(selected_freqs)
    )

def step_frequency_build(cube, dt, config, header):

    if "stft_spec" not in st.session_state:
        st.warning("⚠️ Please run Spectrogram first")
        return

    st.markdown("### 🎯 Frequency Selection")

    freqs = st.session_state["stft_freqs"]

    selected_freqs = st.multiselect(
        "Select frequencies",
        options=[float(f) for f in freqs],
        default=list(freqs[:3]),
        key="stft_freq_pick"
    )

    # =========================
    # VALIDATION
    # =========================
    if len(selected_freqs) == 0:
        st.warning("⚠️ Please select at least one frequency")
        return

    selected_freqs = sorted(selected_freqs)

    if len(selected_freqs) > 3:
        st.warning("⚠️ Max 3 frequencies allowed (RGB)")
        selected_freqs = selected_freqs[:3]

    st.success(f"Selected: {selected_freqs}")

    st.markdown("---")

    col1, col2 = st.columns(2)

    # =========================
    # BUILD BUTTON
    # =========================
    with col1:
        if st.button("🚀 Build Volume", type="primary", use_container_width=True):

            try:
                with st.spinner("Building STFT spectral volume..."):

                    start_time = time.time()
                    st.session_state["stft_start_time"] = start_time

                    result = build_stft_volume(
                        cube,
                        dt,
                        config,
                        selected_freqs,
                        header
                    )
                    end_time = time.time()
                    duration = end_time - start_time

                    # =========================
                    # SAVE RESULT (AFTER COMPUTE)
                    # =========================
                    st.session_state["stft_result"] = result
                    st.session_state["stft_end_time"] = end_time
                    st.session_state["stft_duration"] = duration

                    st.success("✅ STFT Spectral volume generated!")
                    st.toast("STFT build completed 🚀")

            except Exception as e:
                st.error("❌ Error during STFT build")
                st.exception(e)

    # =========================
    # CLEAR
    # =========================
    with col2:
        if st.button("🧹 Clear Result", use_container_width=True):

            st.session_state.pop("stft_result", None)
            st.success("Cleared result")
            st.rerun()

    st.divider()

    # =========================
    # RESULT INFO
    # =========================
    result = st.session_state.get("stft_result")

    if result is not None:

        st.write("🧊 Spectral cube shape:", result.data.shape)
        st.write("🎯 Frequency count:", len(result.freqs))

        start_time = st.session_state.get("stft_start_time")
        end_time = st.session_state.get("stft_end_time")
        duration = st.session_state.get("stft_duration")

        if start_time:
            st.caption(f"🟢 Started at: {time.strftime('%H:%M:%S', time.localtime(start_time))}")

        if end_time:
            st.caption(f"🔴 Finished at: {time.strftime('%H:%M:%S', time.localtime(end_time))}")

        if duration:
            st.caption(f"⏱️ Computation time: {duration:.2f} seconds")

        st.success("🟢 STFT spectral result ready!")