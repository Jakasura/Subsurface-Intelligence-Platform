import numpy as np
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

KEY = "welltie"

# =====================================================
# REFLECTIVITY
# =====================================================
def compute_reflectivity(ai):
    ai = np.asarray(ai)
    refl = (ai[1:] - ai[:-1]) / (ai[1:] + ai[:-1])
    refl = np.insert(refl, 0, 0)
    return refl

# =====================================================
# SYNTHETIC
# =====================================================
def compute_synthetic(reflectivity, wavelet):
    synthetic = np.convolve(reflectivity, wavelet, mode="same")
    return synthetic

# =====================================================
# SYNTHETIC WITH SHIFT & STRETCH
# =====================================================
def apply_shift_stretch(synthetic, shift=0, stretch=1.0):
    x_old = np.arange(len(synthetic))
    x_new = x_old * stretch
    synthetic_stretch = np.interp(x_old, x_new, synthetic, left=0, right=0)
    synthetic_shift = np.roll(synthetic_stretch, shift)
    return synthetic_shift

# =====================================================
# CORRELATION
# =====================================================
def compute_correlation(seismic, synthetic):
    return np.corrcoef(seismic, synthetic)[0,1]

# =====================================================
# OPTIMIZE SHIFT
# =====================================================
def optimize_shift(seismic, synthetic, max_shift=100):
    shifts = np.arange(-max_shift, max_shift)
    corrs = []
    for s in shifts:
        syn = np.roll(synthetic, s)
        corrs.append(compute_correlation(seismic, syn))
    best_shift = shifts[np.argmax(corrs)]
    return best_shift, shifts, corrs

# =====================================================
# CORRELATION HEATMAP
# =====================================================
def correlation_heatmap(seismic, synthetic):
    shifts = np.arange(-50,50)
    stretch = np.linspace(0.8,1.2,40)
    grid = np.zeros((len(stretch), len(shifts)))
    for i, stc in enumerate(stretch):
        syn_stretch = apply_shift_stretch(synthetic, shift=0, stretch=stc)
        for j, sh in enumerate(shifts):
            syn = np.roll(syn_stretch, sh)
            grid[i,j] = compute_correlation(seismic, syn)
    return shifts, stretch, grid

# =====================================================
# WAVELET ESTIMATION FROM WELL
# =====================================================
def estimate_wavelet(seismic, reflectivity, length=128):
    wavelet = np.correlate(seismic, reflectivity, mode="same")
    center = len(wavelet)//2
    wavelet = wavelet[center-length//2:center+length//2]
    return wavelet

# =====================================================
# MATCHING FILTER
# =====================================================
def matching_filter(seismic, synthetic, length=64):
    filt = np.correlate(seismic, synthetic, mode="same")
    center = len(filt)//2
    filt = filt[center-length//2:center+length//2]
    return filt

# =====================================================
# PLOT
# =====================================================
def plot_welltie(depth, seismic, synthetic):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=seismic, y=depth, name="Seismic", line=dict(color="black")))
    fig.add_trace(go.Scatter(x=synthetic, y=depth, name="Synthetic", line=dict(color="red")))
    fig.update_layout(title="Well Tie", yaxis=dict(autorange="reversed"), height=700)
    st.plotly_chart(fig, use_container_width=True)

# =====================================================
# MAIN TAB
# =====================================================
def render_welltie_tab(seismic_trace, depth, vp, rho, wavelet):
    ai = vp * rho
    refl = compute_reflectivity(ai)
    synthetic = compute_synthetic(refl, wavelet)

    # INTERACTIVE SHIFT
    shift = st.slider("Interactive Shift", -100, 100, 0, key=KEY+"_shift")
    stretch = st.slider("Stretch / Squeeze", 0.8, 1.2, 1.0, key=KEY+"_stretch")
    synthetic_adj = apply_shift_stretch(synthetic, shift, stretch)
    corr = compute_correlation(seismic_trace, synthetic_adj)
    st.success(f"Correlation : {corr:.3f}")
    plot_welltie(depth, seismic_trace, synthetic_adj)

    # OPTIMIZE SHIFT
    if st.button("Optimize Bulk Shift", key=KEY+"_opt"):
        best, shifts, corrs = optimize_shift(seismic_trace, synthetic)
        st.success(f"Best Shift : {best}")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=shifts, y=corrs))
        st.plotly_chart(fig, use_container_width=True)

    # HEATMAP
    if st.button("Correlation Heatmap", key=KEY+"_heat"):
        shifts, stretch, grid = correlation_heatmap(seismic_trace, synthetic)
        fig = go.Figure(data=go.Heatmap(x=shifts, y=stretch, z=grid))
        st.plotly_chart(fig, use_container_width=True)

    # WAVELET ESTIMATION
    if st.button("Estimate Wavelet from Well", key=KEY+"_wavelet"):
        est = estimate_wavelet(seismic_trace, refl)
        fig = go.Figure()
        fig.add_trace(go.Scatter(y=est))
        st.plotly_chart(fig, use_container_width=True)

    # MATCHING FILTER
    if st.button("Matching Filter", key=KEY+"_match"):
        mf = matching_filter(seismic_trace, synthetic_adj)
        fig = go.Figure()
        fig.add_trace(go.Scatter(y=mf))
        st.plotly_chart(fig, use_container_width=True)

    # EXPORT
    df = pd.DataFrame({"depth": depth, "seismic": seismic_trace, "synthetic": synthetic_adj})
    st.download_button("Export Well Tie CSV", df.to_csv(index=False), "welltie.csv", key=KEY+"_export")