import numpy as np
import streamlit as st

from ..spectral_utils import select_frequency_slice
from .viewer import interactive_2d_viewer_rgb, interactive_single_channel_rgb, show_seismic_gray


# =========================================================
# helpers
# =========================================================
def closest_freq(target, freqs):
    freqs = np.asarray(freqs)
    return float(freqs[np.argmin(np.abs(freqs - target))])


def normalize_global_3d(r, g, b):
    stack = np.stack([r, g, b])
    p = np.percentile(stack, 99)
    if p == 0:
        return r, g, b
    return r / p, g / p, b / p

def normalize_rgb_cube(rgb):
    rgb = np.asarray(rgb)

    out = np.zeros_like(rgb)

    for i in range(3):
        ch = rgb[..., i]
        p = np.percentile(ch, 99)

        if p < 1e-8:
            p = 1.0

        out[..., i] = ch / p

    return np.clip(out, 0, 1)

def normalize_rgb_v3(rgb, mode="hybrid"):
    """
    Seismic RGB normalization v3
    - energy preserving
    - geobody stable
    - STFT consistent
    """

    rgb = np.asarray(rgb, dtype=np.float32)

    if mode == "per_channel":
        # -----------------------------------
        # MODE 1: per-channel (old but stable)
        # -----------------------------------
        out = np.zeros_like(rgb)

        for i in range(3):
            ch = rgb[..., i]
            p99 = np.percentile(ch, 99)

            if p99 < 1e-8:
                p99 = 1.0

            out[..., i] = ch / p99

        return np.clip(out, 0, 1)

    # =========================================
    # MODE 2: HYBRID (RECOMMENDED - NEW)
    # =========================================

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    # step 1: per-channel stabilization (anti-dominance)
    r99 = np.percentile(r, 99)
    g99 = np.percentile(g, 99)
    b99 = np.percentile(b, 99)

    r99 = max(r99, 1e-8)
    g99 = max(g99, 1e-8)
    b99 = max(b99, 1e-8)

    r = r / r99
    g = g / g99
    b = b / b99

    # step 2: energy map (preserve geology intensity)
    energy = np.sqrt(r**2 + g**2 + b**2)

    e99 = np.percentile(energy, 99)
    e99 = max(e99, 1e-8)

    energy_norm = energy / e99

    # step 3: soft compression (important for geobody)
    alpha = 0.7
    energy_norm = np.tanh(alpha * energy_norm)

    # step 4: re-balance channels
    out = np.zeros_like(rgb)
    out[..., 0] = r * energy_norm
    out[..., 1] = g * energy_norm
    out[..., 2] = b * energy_norm

    return np.clip(out, 0, 1)

def show_rgb_blend_quick(result, key_prefix="rgb_quick"):

    import numpy as np
    import streamlit as st
    from ..spectral_utils import select_frequency_slice
    from .viewer import interactive_2d_viewer_rgb, interactive_single_channel_rgb

    # =========================================================
    # helpers (SAMA DENGAN FULL)
    # =========================================================
    def closest_freq(target, freqs):
        freqs = np.asarray(freqs)
        return float(freqs[np.argmin(np.abs(freqs - target))])

    def normalize_global_3d(r, g, b):
        stack = np.stack([r, g, b])
        p = np.percentile(stack, 99)
        if p == 0:
            return r, g, b
        return r / p, g / p, b / p

    # =========================================================
    # INPUT STATE
    # =========================================================
    cube = result["cube"]
    freqs = np.asarray(result["freqs"])

    inlines = np.asarray(result["inlines"])
    xlines  = np.asarray(result["crosslines"])
    times   = np.asarray(result["time"])

    # =========================================================
    # FREQ UI (SAMA DENGAN FULL VERSION)
    # =========================================================
    default_rgb = [
        closest_freq(10, freqs),
        closest_freq(25, freqs),
        closest_freq(45, freqs)
    ]

    rgb_freqs = st.multiselect(
        "RGB Blend Frequencies",
        options=freqs.tolist(),
        default=default_rgb,
        key=f"{key_prefix}_freqs"
    )

    if len(rgb_freqs) != 3:
        st.info("Select exactly 3 frequencies")
        return

    f_r, f_g, f_b = sorted(rgb_freqs)

    # =========================================================
    # EXTRACTION (FIX: pakai engine FULL STYLE)
    # =========================================================
    def extract(f):
        return np.squeeze(
            np.abs(select_frequency_slice(cube, freqs, f))
        )

    r = extract(f_r)
    g = extract(f_g)
    b = extract(f_b)
    
    rgb = np.stack([r, g, b], axis=-1)
    rgb = normalize_rgb_v3(rgb)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    # =========================================================
    # RGB CUBE FINAL
    # =========================================================
    rgb_vol = np.stack([r, g, b], axis=-1)

    rgb_r = rgb_vol[..., 0]
    rgb_g = rgb_vol[..., 1]
    rgb_b = rgb_vol[..., 2]

    rgb_scalar = 0.299 * rgb_r + 0.587 * rgb_g + 0.114 * rgb_b

    view_header = {
        "inlines": inlines,
        "crosslines": xlines,
        "times": times
    }

    rgb_quick_pack = {
        # ================= CORE DATA =================
        "cube": rgb_vol,
        "channels": {
            "r": rgb_r,
            "g": rgb_g,
            "b": rgb_b
        },
        "scalar": rgb_scalar,

        # ================= GEOMETRY =================
        "header": view_header,

        # ================= META =================
        "freqs": freqs,
        "freqs_selected": (f_r, f_g, f_b),
        "mode": "quick"
    }

    # =========================================================
    # SINGLE SOURCE OF TRUTH (INI INTI FIX)
    # =========================================================
    st.session_state["rgb_quick"] = rgb_quick_pack

    st.session_state["rgb_quick_cube"] = rgb_vol
    st.session_state["rgb_header"] = view_header
    st.session_state["rgb_cube"] = rgb_vol
    st.session_state["rgb_scalar"] = rgb_scalar
    st.session_state["rgb_r"] = rgb_r
    st.session_state["rgb_g"] = rgb_g
    st.session_state["rgb_b"] = rgb_b

    # =========================================================
    # GEOMETRY SAFETY (SAMA DENGAN FULL)
    # =========================================================
    n_il, n_xl, n_t = rgb_vol.shape[:3]

    if len(inlines) != n_il:
        raise ValueError("Inline size mismatch")

    if len(xlines) != n_xl:
        raise ValueError("Crossline size mismatch")

    if len(times) != n_t:
        raise ValueError("Time size mismatch")

    view_header = {
        "inlines": inlines,
        "crosslines": xlines,
        "times": times
    }

    # =========================================================
    # VIEWER
    # =========================================================
    interactive_2d_viewer_rgb(
        rgb_vol,
        header=view_header,
        key_prefix=f"{key_prefix}_rgb"
    )

    # =========================================================
    # INFO
    # =========================================================
    st.success("🎨 Quick RGB ready (FULL COMPATIBLE)")
    st.caption(f"R:{f_r:.1f} Hz | G:{f_g:.1f} Hz | B:{f_b:.1f} Hz")

    # =========================================================
    # DEBUG
    # =========================================================
    with st.expander("DEBUG RGB volume"):
        st.write(f"shape: {rgb_vol.shape}")
        st.write(f"freqs: {len(freqs)}")

    # =========================================================
    # CHANNEL VIEW
    # =========================================================
    with st.expander("Individual RGB channels"):
        interactive_single_channel_rgb(r, color="red", header=view_header, key_prefix=f"{key_prefix}_r")
        interactive_single_channel_rgb(g, color="green", header=view_header, key_prefix=f"{key_prefix}_g")
        interactive_single_channel_rgb(b, color="blue", header=view_header, key_prefix=f"{key_prefix}_b")


def show_rgb_blend_stft_backup(result, key_prefix="rgb_stft"):
    import numpy as np
    from scipy.ndimage import gaussian_filter, sobel, laplace
    import streamlit as st

    spec = result

    freqs = np.asarray(spec.freqs)
    inlines = np.asarray(spec.inline)
    xlines  = np.asarray(spec.crossline)
    times   = np.asarray(spec.time)

    fmin, fmax = freqs.min(), freqs.max()

    def pick(f0):
        return int(np.argmin(np.abs(freqs - f0)))

    f_r = fmin + 0.25*(fmax - fmin)
    f_g = fmin + 0.50*(fmax - fmin)
    f_b = fmin + 0.75*(fmax - fmin)

    idx_r, idx_g, idx_b = pick(f_r), pick(f_g), pick(f_b)

    if len(freqs) > 3:
        col1, col2, col3 = st.columns(3)
        with col1:
            f_r = st.selectbox("🔴 Red", freqs.tolist(), index=idx_r, key=f"{key_prefix}_r")
        with col2:
            f_g = st.selectbox("🟢 Green", freqs.tolist(), index=idx_g, key=f"{key_prefix}_g")
        with col3:
            f_b = st.selectbox("🔵 Blue", freqs.tolist(), index=idx_b, key=f"{key_prefix}_b")
    else:
        f_r, f_g, f_b = freqs[:3]

    # =========================
    # LATENT ENERGY FIELD
    # =========================
    data = np.abs(spec.data)

    def gaussian(f, f0, s):
        return np.exp(-0.5*((f-f0)/s)**2)

    # =========================
    # 🔥 TRUE BAND SEPARATION (CRITICAL)
    # =========================
    band = (fmax - fmin)

    sigma_r = 0.04 * band
    sigma_g = 0.035 * band
    sigma_b = 0.03 * band

    # tambahan: shift sedikit supaya tidak overlap simetris
    f_r = f_r - 0.05 * band
    f_b = f_b + 0.05 * band

    wr = gaussian(freqs, f_r, sigma_r)
    wg = gaussian(freqs, f_g, sigma_g)
    wb = gaussian(freqs, f_b, sigma_b)

    wr /= wr.sum()+1e-8
    wg /= wg.sum()+1e-8
    wb /= wb.sum()+1e-8

    Er = np.sum(data * wr, axis=-1)
    Eg = np.sum(data * wg, axis=-1)
    Eb = np.sum(data * wb, axis=-1)

    # =========================
    # LOG ENERGY
    # =========================
    eps = 1e-8

    E = np.stack([
        np.log(Er + eps),
        np.log(Eg + eps),
        np.log(Eb + eps)
    ], axis=-1)

    # =========================
    # ✅ FIX 1: GLOBAL NORMALIZATION
    # =========================
    E_mean = np.mean(E, axis=(0,1,2), keepdims=True)
    E_std  = np.std(E, axis=(0,1,2), keepdims=True)

    X = (E - E_mean) / (E_std + 1e-8)

    # =========================
    # ✅ FIX 2: TRUE PCA WHITENING
    # =========================
    flat = X.reshape(-1, 3)

    C = np.cov(flat, rowvar=False)
    U, S, _ = np.linalg.svd(C)

    W = U @ np.diag(1.0 / np.sqrt(S + 1e-8)) @ U.T

    Y = flat @ W
    Y = Y.reshape(X.shape)

    r, g, b = Y[...,0], Y[...,1], Y[...,2]

    # =========================
    # 🔥 CHANNEL REPULSION (ANTI-CORRELATION BOOST)
    # =========================
    r = r - 0.15*(g + b)/2
    g = g - 0.15*(r + b)/2
    b = b - 0.15*(r + g)/2

    # =========================
    # NORMALIZATION (GLOBAL)
    # =========================
    rgb = np.stack([r,g,b], axis=-1)

    p1, p99 = np.percentile(rgb, [1, 99])
    rgb = (rgb - p1) / (p99 - p1 + 1e-8)
    rgb = np.clip(rgb, 0, 1)

    r, g, b = rgb[...,0], rgb[...,1], rgb[...,2]

    # =========================
    # INTENSITY
    # =========================
    def norm(x):
        p1, p99 = np.percentile(x, [1, 99])
        return (x - p1)/(p99 - p1 + 1e-8)

    intensity = np.log(Er**2 + Eg**2 + Eb**2 + eps)
    intensity = norm(intensity)

    # =========================
    # STRUCTURE ENHANCEMENT
    # =========================
    def enhance(x):
        sm = gaussian_filter(x, 1.0)
        return x + 0.6*(x-sm)

    r = enhance(r)
    g = enhance(g)
    b = enhance(b)

    # =========================
    # FAULT ATTRIBUTE
    # =========================
    base = gaussian_filter(intensity, 1.0)

    edge = sobel(base, axis=0)**2 + sobel(base, axis=1)**2
    curv = np.abs(laplace(base))

    edge = norm(edge)
    curv = norm(curv)

    fault = 0.65*edge + 0.35*curv

    # =========================
    # ✅ FIX 4: SINGLE INJECTION ONLY
    # =========================
    rgb = np.stack([r,g,b], axis=-1)
    rgb = rgb + fault[...,None] * 0.15

    r, g, b = rgb[...,0], rgb[...,1], rgb[...,2]

    # =========================
    # ✅ FIX 5: CHANNEL BALANCING
    # =========================
    def balance(ch):
        p5, p95 = np.percentile(ch, [5, 95])
        return (ch - p5) / (p95 - p5 + 1e-8)

    r = balance(r)
    g = balance(g)
    b = balance(b)

    # =========================
    # 🎯 COLOR CENTERING (VERY IMPORTANT)
    # =========================
    rgb = np.stack([r, g, b], axis=-1)

    mean_rgb = np.mean(rgb, axis=(0,1,2), keepdims=True)
    rgb = rgb - mean_rgb + 0.5   # center ke mid-gray

    rgb = np.clip(rgb, 0, 1)

    r, g, b = rgb[...,0], rgb[...,1], rgb[...,2]

    # =========================
    # FINAL COMPOSITION
    # =========================
    rgb = np.stack([r, g, b], axis=-1)

    # =========================
    # 🔥 NONLINEAR DISPLAY (IMPROVED GEO-CONTRAST)
    # =========================

    # center intensity → biar balance terang/gelap
    int_centered = intensity - np.mean(intensity)

    # adaptive gain (lebih responsif dari versi kamu)
    rgb = rgb * (1.0 + 0.35 * int_centered[..., None])

    # log compression (tetap)
    rgb = np.log1p(3.0 * np.clip(rgb, 0, None)) / np.log1p(3.0)

    # gamma
    rgb = np.power(np.clip(rgb, 0, 1), 0.9)

    # =========================
    # 🎯 FINAL COLOR CENTERING (WAJIB)
    # =========================
    mean_rgb = np.mean(rgb, axis=(0,1,2), keepdims=True)
    rgb = rgb - mean_rgb + 0.5
    rgb = np.clip(rgb, 0, 1)

    # 🔥 SINKRONISASI FINAL (WAJIB BANGET)
    r, g, b = rgb[...,0], rgb[...,1], rgb[...,2]

    # =========================
    # SAVE STATE
    # =========================
    st.session_state["rgb_stft"] = {
        "cube": rgb,
        "r": r,
        "g": g,
        "b": b,
        "header": {
            "inlines": inlines,
            "crosslines": xlines,
            "times": times
        },
        "freqs_selected": (f_r, f_g, f_b),
        "mode": "stft"
    }

    header = st.session_state["rgb_stft"]["header"]

    interactive_2d_viewer_rgb(rgb, header=header, key_prefix=key_prefix)

    with st.expander("Individual RGB channels (Paleo Grade v3 FIXED)"):
        show_seismic_gray(r, header=header, color="red", key_prefix=f"{key_prefix}_r")
        show_seismic_gray(g, header=header, color="green", key_prefix=f"{key_prefix}_g")
        show_seismic_gray(b, header=header, color="blue", key_prefix=f"{key_prefix}_b")

    # =========================
    # DEBUG
    # =========================
    st.write("R mean/std:", np.mean(r), np.std(r))
    st.write("G mean/std:", np.mean(g), np.std(g))
    st.write("B mean/std:", np.mean(b), np.std(b))

    st.write("Correlation R-G:", np.corrcoef(r.flatten(), g.flatten())[0,1])
    st.write("Correlation G-B:", np.corrcoef(g.flatten(), b.flatten())[0,1])
    st.write("Correlation R-B:", np.corrcoef(r.flatten(), b.flatten())[0,1])

    st.success("🪨 Paleo-grade RGB v4 (balanced & decorrelated)")


def show_rgb_blend_stft(result, key_prefix="rgb_stft"):
    import numpy as np
    from scipy.ndimage import gaussian_filter, sobel, laplace
    import streamlit as st

    spec = result

    freqs = np.asarray(spec.freqs)
    inlines = np.asarray(spec.inline)
    xlines  = np.asarray(spec.crossline)
    times   = np.asarray(spec.time)

    fmin, fmax = freqs.min(), freqs.max()
    band = (fmax - fmin)
    eps = 1e-8

    def gaussian(f, f0, s):
        return np.exp(-0.5*((f-f0)/s)**2)

    # -------------------------
    # BAND
    # -------------------------
    f_r = fmin + 0.25 * band
    f_g = fmin + 0.50 * band
    f_b = fmin + 0.75 * band

    sigma = 0.04 * band

    idx_r = int(np.argmin(np.abs(freqs - f_r)))
    idx_g = int(np.argmin(np.abs(freqs - f_g)))
    idx_b = int(np.argmin(np.abs(freqs - f_b)))

    if len(freqs) > 3:
        col1, col2, col3 = st.columns(3)
        with col1:
            f_r = st.selectbox("🔴 Red", freqs.tolist(), index=idx_r, key=f"{key_prefix}_r")
        with col2:
            f_g = st.selectbox("🟢 Green", freqs.tolist(), index=idx_g, key=f"{key_prefix}_g")
        with col3:
            f_b = st.selectbox("🔵 Blue", freqs.tolist(), index=idx_b, key=f"{key_prefix}_b")
    else:
        f_r, f_g, f_b = freqs[:3]

    data = np.abs(spec.data)

    # -------------------------
    # ENERGY
    # -------------------------
    wr = gaussian(freqs, f_r, sigma); wr /= wr.sum()+eps
    wg = gaussian(freqs, f_g, sigma); wg /= wg.sum()+eps
    wb = gaussian(freqs, f_b, sigma); wb /= wb.sum()+eps

    Er = np.sum(data * wr, axis=-1)
    Eg = np.sum(data * wg, axis=-1)
    Eb = np.sum(data * wb, axis=-1)

    # -------------------------
    # LOG + NORMALIZE ONCE
    # -------------------------
    X = np.stack([np.log1p(Er), np.log1p(Eg), np.log1p(Eb)], axis=-1)
    X = (X - X.mean()) / (X.std() + eps)

    # -------------------------
    # PCA WHITENING
    # -------------------------
    flat = X.reshape(-1, 3)
    C = np.cov(flat, rowvar=False)
    U, S, _ = np.linalg.svd(C)

    W = U @ np.diag(1.0 / np.sqrt(S + eps)) @ U.T
    Y = (flat @ W).reshape(X.shape)

    r, g, b = Y[...,0], Y[...,1], Y[...,2]

    # -------------------------
    # SINGLE STRUCTURE FIELD
    # -------------------------
    base = gaussian_filter(r + g + b, 1.0)
    base = (base - base.mean()) / (base.std() + eps)

    dx = sobel(base, axis=0)
    dy = sobel(base, axis=1)

    dx = dx / (dx.std() + eps)
    dy = dy / (dy.std() + eps)

    # ORTHOGONAL injection (KEY FIX)
    r += 0.05 * dx
    g += 0.05 * dy
    b -= 0.05 * (dx + dy)

    # -------------------------
    # FINAL ONLY ONCE
    # -------------------------
    rgb = np.stack([r,g,b], axis=-1)

    rgb = (rgb - rgb.mean()) / (rgb.std() + eps)
    rgb = np.tanh(rgb)

    rgb = (rgb + 1) * 0.5
    rgb = np.clip(rgb, 0, 1)

    r, g, b = rgb[...,0], rgb[...,1], rgb[...,2]

    # -------------------------
    # SAVE
    # -------------------------
    st.session_state["rgb_stft"] = {
        "cube": rgb,
        "r": r, "g": g, "b": b,
        "header": {
            "inlines": inlines,
            "crosslines": xlines,
            "times": times
        },
        "freqs_selected": (f_r, f_g, f_b),
        "mode": "stft"
    }

    header = st.session_state["rgb_stft"]["header"]

    interactive_2d_viewer_rgb(rgb, header=header, key_prefix=key_prefix)

    with st.expander("Individual RGB channels"):
        show_seismic_gray(r, header=header, color="red", key_prefix=f"{key_prefix}_r")
        show_seismic_gray(g, header=header, color="green", key_prefix=f"{key_prefix}_g")
        show_seismic_gray(b, header=header, color="blue", key_prefix=f"{key_prefix}_b")

    st.write("R mean/std:", np.mean(r), np.std(r))
    st.write("G mean/std:", np.mean(g), np.std(g))
    st.write("B mean/std:", np.mean(b), np.std(b))

    st.write("Correlation R-G:", np.corrcoef(r.flatten(), g.flatten())[0,1])
    st.write("Correlation G-B:", np.corrcoef(g.flatten(), b.flatten())[0,1])
    st.write("Correlation R-B:", np.corrcoef(r.flatten(), b.flatten())[0,1])

    st.success("🪨 CLEAN STFT v7 (no drift pipeline)")