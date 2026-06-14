import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from modules.frm.subtab_calc import subtab_calc
from utils.state_manager import get_masked_df, merge_df, set_result, get_result, get_grouped_curve_options, set_unit
from modules.log_display.ui.depth_window_ui import render_depth_window_ui

# ======================================
# Facies & Fluid Indicator
# ======================================
def render_facies_fluid_tab(df):
    st.markdown("### Facies & Fluid Indicator Settings")

    options = get_grouped_curve_options()

    master_df = get_masked_df()
    all_cols = master_df.columns.tolist()

    if not options:
        st.warning("No columns available.")
        return master_df

    # 🔥 LOAD STATE (persistent UI)
    last = get_result("frm", "facies_ui", {})

    vp_col = st.selectbox(
        "VP Curve", ["None"] + options,
        index=(["None"] + options).index(last.get("vp_col", "None") if last.get("vp_col") in options else "None")
    )
    vs_col = st.selectbox(
        "VS Curve", ["None"] + options,
        index=(["None"] + options).index(last.get("vs_col", "None") if last.get("vs_col") in options else "None")
    )
    rho_col = st.selectbox(
        "Density Curve", ["None"] + options,
        index=(["None"] + options).index(last.get("rho_col", "None") if last.get("rho_col") in options else "None")
    )

    method = st.radio(
        "Method",
        ["Rule-Based VP/VS", "AI/SI Ratio"],
        index=["Rule-Based VP/VS", "AI/SI Ratio"].index(last.get("method", "Rule-Based VP/VS"))
    )

    run_clicked = st.button("Generate Facies / Fluid")
    reset_clicked = st.button("Reset Facies / Fluid")

    # 🔥 SAVE UI STATE
    set_result("frm", "facies_ui", {
        "vp_col": vp_col,
        "vs_col": vs_col,
        "rho_col": rho_col,
        "method": method
    })

    # RESET
    if reset_clicked:
        for col in ["Facies", "Fluid"]:
            if col in master_df.columns:
                master_df = master_df.drop(columns=[col])
        merge_df(master_df, source="frm_facies_reset", overwrite=True)
        st.success("Facies reset")
        return get_masked_df()

    # RUN
    if run_clicked and vp_col != "None" and vs_col != "None" and rho_col != "None":
        vp = pd.to_numeric(master_df[vp_col], errors="coerce")
        vs = pd.to_numeric(master_df[vs_col], errors="coerce")
        rho = pd.to_numeric(master_df[rho_col], errors="coerce")

        facies = pd.Series(index=master_df.index, dtype="object")
        fluid = pd.Series(index=master_df.index, dtype="object")

        if method == "Rule-Based VP/VS":
            ratio = vp / vs
            facies[ratio < 1.7] = "Shale"
            facies[(ratio >= 1.7) & (ratio < 2.0)] = "Mixed"
            facies[ratio >= 2.0] = "Sand"

            fluid[rho < 2.3] = "Gas"
            fluid[(rho >= 2.3) & (rho < 2.5)] = "Oil"
            fluid[rho >= 2.5] = "Brine"
        else:
            ai = vp * rho
            si = vs * rho
            ratio = ai / si

            facies[ratio < 1.8] = "Shale"
            facies[(ratio >= 1.8) & (ratio < 2.2)] = "Mixed"
            facies[ratio >= 2.2] = "Sand"

            fluid[ratio < 1.8] = "Gas"
            fluid[(ratio >= 1.8) & (ratio < 2.2)] = "Oil"
            fluid[ratio >= 2.2] = "Brine"

        out_df = pd.DataFrame({
            "Facies": facies,
            "Fluid": fluid
        })

        merge_df(out_df, source="frm_facies", overwrite=True)

        set_unit("Facies", "category")
        set_unit("Fluid", "category")
        st.write(get_result("frm", "facies_units"))
        st.success("Facies & Fluid generated")
        st.dataframe(out_df, use_container_width=True)

    return get_masked_df()


# ======================================
# Multi-Well Batch Processing
# ======================================
def render_multiwell_batch_tab(
    well_dfs,
    vp_col,
    vs_col,
    rho_col,
    selected_outputs,
    prefix="frm_batch"
):
    st.markdown("### 🌍 Multi-Well Batch Processing")

    well_names = list(well_dfs.keys())

    selected_wells = st.multiselect(
        "Select wells",
        well_names,
        default=well_names
    )

    run_batch = st.button("🚀 Run Batch FRM")

    # 🔥 STATE
    batch_state = get_result("frm", "batch_state", {
        "run": False,
        "result_df": None
    })

    if run_batch:
        batch_state["run"] = True

    if not batch_state["run"]:
        return well_dfs

    if not vp_col or not vs_col or not rho_col:
        st.error("Missing VP/VS/RHO")
        return well_dfs

    all_results = []

    progress = st.progress(0)
    total = len(selected_wells)

    for i, well in enumerate(selected_wells):
        df = well_dfs[well].copy()

        df_out, _ = subtab_calc(
            df=df,
            vp_col=vp_col,
            vs_col=vs_col,
            rho_col=rho_col,
            selected_outputs=selected_outputs,
            overwrite_existing=True
        )

        # 🔥 tambahkan identitas well
        df_out["WELL_NAME"] = well

        all_results.append(df_out)

        progress.progress((i + 1) / total)

    # 🔥 combine semua well
    combined_df = pd.concat(all_results, ignore_index=True)

    # 🔥 simpan ke state
    batch_state["result_df"] = combined_df

    # 🔥 OPTIONAL: merge ke global (lebih aman pakai prefix)
    merge_df(
        combined_df,
        source=prefix,
        overwrite=True
    )

    st.success(f"✅ Batch completed ({len(selected_wells)} wells)")

    # ==================================================
    # PREVIEW
    # ==================================================
    st.markdown("### 📊 Combined Result")

    st.dataframe(
        combined_df,
        use_container_width=True
    )

    return well_dfs
    
# ======================================
# Forward Modeling / Synthetic Seismic
# ======================================
def render_forward_modeling_ui(df):
    st.markdown("### Forward Modeling / Synthetic Seismic Settings")

    master_df = get_masked_df()
    all_cols = master_df.columns.tolist()
    options = get_grouped_curve_options()
    if not options:
        st.warning("No numeric columns available for Forward Modeling.")
        return None

    vp_col = st.selectbox("VP Curve", ["None"] + options, key="fw_vp_col")
    vs_col = st.selectbox("VS Curve", ["None"] + options, key="fw_vs_col")
    rho_col = st.selectbox("Density Curve", ["None"] + options, key="fw_rho_col")
    depth_col = st.selectbox("Depth Column", ["None"] + all_cols, key="fw_depth_col")

    use_facies = st.checkbox("Use Facies / Fluid Indicator", value=False, key="fw_use_facies")
    if use_facies:
        facies_col = st.selectbox("Facies Column", ["None"] + options, key="fw_facies_col")
        fluid_col = st.selectbox("Fluid Column", ["None"] + options, key="fw_fluid_col")
    else:
        facies_col = fluid_col = None

    st.markdown("### 🎛️ Wavelet Settings")

    wavelet_type = st.selectbox(
        "Wavelet Type",
        ["Ricker"],
        key="fw_wavelet_type"
    )

    dominant_freq = st.slider(
        "Dominant Frequency (Hz)",
        5, 80, 25,
        key="fw_wavelet_freq"
    )

    wavelet_length = st.slider(
        "Wavelet Length (sec)",
        0.04, 0.3, 0.128,
        step=0.01,
        key="fw_wavelet_length"
    )

    run_clicked = st.button("Run Forward Modeling", key="fw_run_btn")
    reset_clicked = st.button("Reset Forward Modeling", key="fw_reset_btn")

    return {
        "vp_col": None if vp_col == "None" else vp_col,
        "vs_col": None if vs_col == "None" else vs_col,
        "rho_col": None if rho_col == "None" else rho_col,
        "depth_col": None if depth_col == "None" else depth_col,

        "use_facies": use_facies,
        "facies_col": None if facies_col == "None" else facies_col,
        "fluid_col": None if fluid_col == "None" else fluid_col,

        "run_clicked": run_clicked,
        "reset_clicked": reset_clicked,

        # 🔥 ADD THIS
        "wavelet_freq": st.session_state.get("fw_wavelet_freq", 25),
        "wavelet_length": st.session_state.get("fw_wavelet_length", 0.128),
        "wavelet_type": st.session_state.get("fw_wavelet_type", "Ricker")
    }


def ricker_wavelet(length=0.128, dt=0.004, freq=25):
    t = np.arange(-length/2, length/2, dt)
    pi2f2 = (np.pi**2) * (freq**2)
    w = (1 - 2*pi2f2*(t**2)) * np.exp(-pi2f2*(t**2))
    return w

def compute_synthetic_seismic(df, vp_col, vs_col, rho_col,
                              depth_col,
                              wavelet_type="Ricker",
                              freq=25,
                              length=0.128):

    out = df.copy()

    # SORT BY DEPTH (IMPORTANT)
    out = out.sort_values(by=depth_col).reset_index(drop=True)

    vp = pd.to_numeric(out[vp_col], errors="coerce")
    vs = pd.to_numeric(out[vs_col], errors="coerce")
    rho = pd.to_numeric(out[rho_col], errors="coerce")

    # CLEAN
    vs = vs.replace(0, np.nan)

    prefix = "FWD_MOD_"

    out[prefix + "AI"] = vp * rho
    out[prefix + "SI"] = vs * rho

    ratio = vp / (vs + 1e-6)
    out[prefix + "VPVS"] = ratio

    r2 = ratio**2
    out[prefix + "PR"] = (r2 - 2) / (2 * (r2 - 1 + 1e-6))

    ai = out[prefix + "AI"]
    ai_next = ai.shift(-1)

    out[prefix + "RC"] = (ai_next - ai) / (ai_next + ai + 1e-6)
    out[prefix + "RC"] = out[prefix + "RC"].fillna(0)

    wavelet = ricker_wavelet(length=length, freq=freq)
    synthetic = np.convolve(out[prefix + "RC"], wavelet, mode="same")

    out[prefix + "Synthetic"] = synthetic

    return out

def add_wiggle_trace(fig, x, y, row, col, name="Synthetic", color="black"):
    x = np.nan_to_num(x)

    scale = (np.nanmax(np.abs(x)) + 1e-6)

    x_norm = x / scale

    # WIGGLE LINE
    fig.add_trace(
        go.Scatter(
            x=x_norm,
            y=y,
            mode="lines",
            line=dict(color=color, width=1),
            name=name,
            hovertemplate=f"{name}<br>Depth:%{{y}}<br>Value:%{{x}}<extra></extra>"
        ),
        row=row, col=col
    )

    # FILL POSITIVE (BLACK)
    fig.add_trace(
        go.Scatter(
            x=np.where(x_norm >= 0, x_norm, 0),
            y=y,
            fill="tozerox",
            mode="none",
            fillcolor="black",
            showlegend=False
        ),
        row=row, col=col
    )

    # FILL NEGATIVE (WHITE)
    fig.add_trace(
        go.Scatter(
            x=np.where(x_norm <= 0, x_norm, 0),
            y=y,
            fill="tozerox",
            mode="none",
            fillcolor="white",
            showlegend=False
        ),
        row=row, col=col
    )

def plot_forward_modeling_tracks(df, depth_col, vp_col, vs_col, rho_col):
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    p = "FWD_MOD_"

    plot_df = df.copy()
    plot_df[depth_col] = pd.to_numeric(plot_df[depth_col], errors="coerce")

    depth_values = plot_df[depth_col]

    # =========================
    # DEPTH WINDOW (INTERACTIVE)
    # =========================
    depth_window_cfg = render_depth_window_ui(depth_values.values, prefix="frm_track")

    # =========================
    # TRACK SELECTION
    # =========================
    track_map = {
        "Elastic Logs": [vp_col, vs_col, rho_col],
        "Impedance": [p + "AI"],
        "Reflection Coef": [p + "RC"],
        "Synthetic": [p + "Synthetic"],
    }

    active_tracks = {k: v for k, v in track_map.items() if any(c in plot_df.columns for c in v)}

    selected_tracks = st.multiselect(
        "Select FRM Tracks",
        options=list(active_tracks.keys()),
        default=list(active_tracks.keys()),
        key="frm_tracks"
    )

    if not selected_tracks:
        st.info("No tracks selected")
        return

    fig = make_subplots(
        rows=1,
        cols=len(selected_tracks),
        shared_yaxes=True,
        horizontal_spacing=0.03,
        subplot_titles=selected_tracks
    )

    # =========================
    # PLOT EACH TRACK
    # =========================
    for i, track in enumerate(selected_tracks, start=1):
        curves = active_tracks[track]

        if track == "Elastic Logs":
            for c in curves:
                if c in plot_df.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=plot_df[c],
                            y=depth_values,
                            mode="lines",
                            name=c,
                            hovertemplate=f"{c}<br>Depth:%{{y}}<br>Value:%{{x}}<extra></extra>"
                        ),
                        row=1, col=i
                    )

        elif track == "Impedance":
            c = curves[0]
            fig.add_trace(
                go.Scatter(
                    x=plot_df[c],
                    y=depth_values,
                    mode="lines",
                    name="AI",
                    line=dict(color="black"),
                    hovertemplate="AI<br>Depth:%{y}<br>Value:%{x}<extra></extra>"
                ),
                row=1, col=i
            )

        elif track == "Reflection Coef":
            c = curves[0]
            fig.add_trace(
                go.Scatter(
                    x=plot_df[c],
                    y=depth_values,
                    mode="lines",
                    name="RC",
                    line=dict(color="blue"),
                    hovertemplate="RC<br>Depth:%{y}<br>Value:%{x}<extra></extra>"
                ),
                row=1, col=i
            )

            fig.add_vline(x=0, line_width=1, line_color="black", row=1, col=i)

        elif track == "Synthetic":
            c = curves[0]

            add_wiggle_trace(
                fig,
                plot_df[p + "Synthetic"],
                depth_values,
                row=1,
                col=i,
                name="Synthetic"
            )

    # =========================
    # DEPTH WINDOW APPLY
    # =========================
    if depth_window_cfg["enabled"]:
        fig.update_yaxes(
            range=[depth_window_cfg["bottom"], depth_window_cfg["top"]],
            autorange=False
        )
    else:
        fig.update_yaxes(autorange="reversed")

    # =========================
    # FINAL LAYOUT
    # =========================
    fig.update_layout(
        height=850,
        margin=dict(l=20, r=20, t=50, b=60),
        dragmode="pan",
        showlegend=False
    )

    st.plotly_chart(fig, use_container_width=True)

def render_forward_modeling_tab(df):
    master_df = get_masked_df()

    ui = render_forward_modeling_ui(master_df)
    if ui is None:
        return master_df

    # 🔥 STATE
    fw_state = get_result("frm", "fw_state", {"run": False})

    if ui["run_clicked"]:
        fw_state["run"] = True

    if ui["reset_clicked"]:
        fw_state["run"] = False

        # reset only derived FRM columns (NOT LAS)
        frm_cols = [
            "FRM_AI",
            "FRM_SI",
            "FRM_VPVS",
            "FRM_PR",
            "FRM_RC",
            "FRM_Synthetic"
        ]

        for col in frm_cols:
            if col in master_df.columns:
                master_df = master_df.drop(columns=[col])

        merge_df(master_df, source="frm_forward_reset", overwrite=True)

        set_result("frm", "fw_state", fw_state)
        st.success("Forward Modeling reset")
        return get_masked_df()

    # SAVE STATE
    set_result("frm", "fw_state", fw_state)

    if fw_state["run"]:

        # 🚨 VALIDASI INPUT
        if not ui["vp_col"] or not ui["vs_col"] or not ui["rho_col"]:
            st.warning("Please select VP, VS, and Density curves before running.")
            return get_masked_df()

        # 🚨 VALIDASI COLUMN ADA DI DF
        missing_cols = [
            c for c in [ui["vp_col"], ui["vs_col"], ui["rho_col"]]
            if c not in master_df.columns
        ]
        if missing_cols:
            st.error(f"Missing columns in dataframe: {missing_cols}")
            return get_masked_df()

        # ==============================
        # 🔥 FIX UTAMA: ISOLATE INPUT
        # ==============================
        input_df = master_df[[ui["vp_col"], ui["vs_col"], ui["rho_col"]]].copy()

        # attach depth if needed (safe)
        if ui["depth_col"] and ui["depth_col"] in master_df.columns:
            input_df[ui["depth_col"]] = master_df[ui["depth_col"]]

        # ==============================
        # COMPUTE (NO LAS CONTAMINATION)
        # ==============================
        out = compute_synthetic_seismic(
            master_df,
            vp_col=ui["vp_col"],
            vs_col=ui["vs_col"],
            rho_col=ui["rho_col"],
            depth_col=ui["depth_col"],
            freq=ui["wavelet_freq"],
            length=ui["wavelet_length"]
        )

        # ==============================
        # 🔥 ONLY KEEP GENERATED FEATURES
        # ==============================
        safe_out = out.copy()

        # ==============================
        # MERGE CLEAN OUTPUT
        # ==============================
        merge_df(safe_out, source="frm_forward", overwrite=True)
        set_unit("FRM_AI", "m/s*g/cc")
        set_unit("FRM_SI", "m/s*g/cc")
        set_unit("FRM_VPVS", "ratio")
        set_unit("FRM_PR", "ratio")
        set_unit("FRM_RC", "unitless")
        set_unit("FRM_Synthetic", "amplitude")

        prefix = "FWD_MOD_"

        set_unit(prefix + "AI", "m/s*g/cc")
        set_unit(prefix + "SI", "m/s*g/cc")
        set_unit(prefix + "VPVS", "ratio")
        set_unit(prefix + "PR", "ratio")
        set_unit(prefix + "RC", "unitless")
        set_unit(prefix + "Synthetic", "amplitude")

        # ==============================
        # PLOT (USE FULL RESULT)
        # ==============================
        plot_forward_modeling_tracks(
            out,
            ui["depth_col"],
            ui["vp_col"],
            ui["vs_col"],
            ui["rho_col"]
        )

    return get_masked_df()

# ======================================
# AVO Calculation Function
# ======================================

def safe_div(a, b, eps=1e-6):
    return a / (b + eps)

def compute_avo(vp, vs, rho, method):
    vp1, vp2 = vp, vp.shift(-1)
    vs1, vs2 = vs, vs.shift(-1)
    rho1, rho2 = rho, rho.shift(-1)

    vp_avg = (vp1 + vp2) / 2
    vs_avg = (vs1 + vs2) / 2
    rho_avg = (rho1 + rho2) / 2

    dvp = vp2 - vp1
    dvs = vs2 - vs1
    drho = rho2 - rho1

    if method == "Shuey 2-term":
        A = 0.5 * (safe_div(dvp, vp_avg) + safe_div(drho, rho_avg))

        B = (
            0.5 * safe_div(dvp, vp_avg)
            - 2 * safe_div(vs_avg**2, vp_avg**2)
            * (safe_div(drho, rho_avg) + 2 * safe_div(dvs, vs_avg))
        )

    elif method == "Shuey 3-term":
        A = 0.5 * (safe_div(dvp, vp_avg) + safe_div(drho, rho_avg))

        B = (
            0.5 * safe_div(dvp, vp_avg)
            - 2 * safe_div(vs_avg**2, vp_avg**2)
            * (safe_div(drho, rho_avg) + 2 * safe_div(dvs, vs_avg))
        )

        C = 0.5 * safe_div(dvp, vp_avg)

    elif method == "Aki-Richards":
        A = 0.5 * (safe_div(dvp, vp_avg) + safe_div(drho, rho_avg))

        B = (
            safe_div(dvp, vp_avg)
            - 4 * safe_div(vs_avg**2, vp_avg**2) * safe_div(dvs, vs_avg)
            - 2 * safe_div(vs_avg**2, vp_avg**2) * safe_div(drho, rho_avg)
        )

    else:
        raise ValueError("Unknown AVO method")

    A = A.fillna(0)
    B = B.fillna(0)

    if method == "Shuey 3-term":
        C = C.fillna(0)
        return A, B, C
    else:
        return A, B, None

@st.cache_data
def compute_avo_cached(vp, vs, rho, method):
    return compute_avo(vp.copy(), vs.copy(), rho.copy(), method)

# ======================================
# AVO Analysis (Well-Based)
# ======================================
def render_avo_tab(df):
    st.markdown("### 📐 AVO Analysis (Well-Based)")

    master_df = get_masked_df()
    options = get_grouped_curve_options()

    if not options:
        st.warning("No numeric columns available.")
        return master_df

    # ======================================
    # 🔥 LOAD STATE
    # ======================================
    last = get_result("frm", "avo_ui", {})

    avo_method = st.selectbox(
        "AVO Method",
        ["Shuey 2-term", "Shuey 3-term", "Aki-Richards"],
        index=["Shuey 2-term", "Shuey 3-term", "Aki-Richards"].index(
            last.get("avo_method", "Shuey 2-term")
        ),
        key="avo_method"
    )

    vp_col = st.selectbox(
        "VP Curve",
        ["None"] + options,
        index=(["None"] + options).index(last.get("vp_col", "None") if last.get("vp_col") in options else "None"),
        key="avo_vp_col"
    )

    vs_col = st.selectbox(
        "VS Curve",
        ["None"] + options,
        index=(["None"] + options).index(last.get("vs_col", "None") if last.get("vs_col") in options else "None"),
        key="avo_vs_col"
    )

    rho_col = st.selectbox(
        "Density Curve",
        ["None"] + options,
        index=(["None"] + options).index(last.get("rho_col", "None") if last.get("rho_col") in options else "None"),
        key="avo_rho_col"
    )

    # ======================================
    # 🔥 AUTO DETECT DEPTH
    # ======================================
    default_depth = "None"
    for c in master_df.columns:
        if c.upper() in ["DEPTH", "DEPT", "MD", "TVD"]:
            default_depth = c
            break

    depth_col = st.selectbox(
        "Depth Column (optional)",
        ["None"] + master_df.columns.tolist(),
        index=(["None"] + master_df.columns.tolist()).index(
            last.get("depth_col", default_depth)
            if last.get("depth_col", default_depth) in master_df.columns
            else "None"
        ),
        key="avo_depth_col"
    )

    angle_max = st.slider(
        "Max Angle (deg)",
        10, 50,
        value=last.get("angle_max", 30),
        key="avo_angle"
    )

    n_angles = st.slider("Number of Angles", 5, 50, 20)

    run_clicked = st.button("Run AVO Analysis", key="avo_run")
    reset_clicked = st.button("Reset AVO", key="avo_reset")

    # ======================================
    # 🔥 SAVE STATE
    # ======================================
    set_result("frm", "avo_ui", {
        "vp_col": vp_col,
        "vs_col": vs_col,
        "rho_col": rho_col,
        "angle_max": angle_max,
        "depth_col": depth_col,
        "avo_method": avo_method
    })

    # ======================================
    # 🔥 STATE RUN (PERSISTENT)
    # ======================================
    avo_state = get_result("frm", "avo_state", {"run": False})

    if run_clicked:
        avo_state["run"] = True
    set_result("frm", "avo_state", avo_state)
    # ======================================
    # RESET
    # ======================================
    if reset_clicked:
        avo_state["run"] = False
        set_result("frm", "avo_state", avo_state)
        avo_cols = ["AVO_Intercept", "AVO_Gradient", "AVO_Class"]

        for col in avo_cols:
            if col in master_df.columns:
                master_df = master_df.drop(columns=[col])

        merge_df(master_df, source="frm_avo_reset", overwrite=True)
        st.success("AVO reset")
        return get_masked_df()

    # ======================================
    # RUN
    # ======================================
    if avo_state["run"]:

        if vp_col == "None" or vs_col == "None" or rho_col == "None":
            st.warning("Select VP, VS, and Density first.")
            return master_df

        vp = pd.to_numeric(master_df[vp_col], errors="coerce")
        vs = pd.to_numeric(master_df[vs_col], errors="coerce")
        rho = pd.to_numeric(master_df[rho_col], errors="coerce")

        # ======================================
        # 🔥 CALCULATION
        # ======================================
        A, B, C = compute_avo_cached(vp, vs, rho, avo_method)
        # ======================================
        # 🔥 AVO CURVE
        # ======================================
        R = []
        theta = np.linspace(0, np.radians(angle_max), n_angles)
        for t in theta:
            if avo_method == "Shuey 3-term" and C is not None:
                R_theta = A + B * np.sin(t)**2 + C * (np.tan(t)**2 - np.sin(t)**2)
            else:
                R_theta = A + B * np.sin(t)**2

            R.append(R_theta)

        R = np.array(R)

        # ======================================
        # 🔥 AVO CLASS
        # ======================================
        avo_class = pd.Series("Undefined", index=master_df.index, dtype="object")

        avo_class[(A > 0) & (B < 0)] = "Class I"
        avo_class[(A > 0) & (B > 0)] = "Class IIp"
        avo_class[(A < 0) & (B < 0)] = "Class III"
        avo_class[(A < 0) & (B > 0)] = "Class IV"


        # ======================================
        # OUTPUT
        # ======================================
        col_prefix = avo_method.replace(" ", "_")

        out_df = pd.DataFrame({
            f"{col_prefix}_Intercept": A,
            f"{col_prefix}_Gradient": B,
            "AVO_Class": avo_class
        })

        # ======================================
        # 🔥 DEPTH INDEX
        # ======================================
        if depth_col != "None" and depth_col in master_df.columns:
            depth = pd.to_numeric(master_df[depth_col], errors="coerce")
            out_df.index = depth
            out_df.index.name = "Depth"
            y_axis = depth
        else:
            y_axis = np.arange(len(out_df))

        merge_df(out_df, source="frm_avo", overwrite=True)

        # ======================================
        # 🔥 REGISTER UNITS KE GLOBAL STATE
        # ======================================
        set_unit(f"{col_prefix}_Intercept", "unitless")
        set_unit(f"{col_prefix}_Gradient", "unitless")
        set_unit("AVO_Class", "category")

        st.success("AVO attributes generated")

        # ======================================
        # 🔵 CROSSPLOT
        # ======================================
        st.markdown("### 🔵 AVO Crossplot")

        color_map_options = [
            "Viridis",
            "RdBu",
            "Jet",
            "Rainbow",
            "Portland",
            "Cividis",
            "Plasma",
            "Inferno",
            "Magma",
            "Turbo"
        ]

        col1, col2 = st.columns(2)

        with col1:
            color_col = st.selectbox(
                "Color By",
                ["Auto (Facies/A)"] + options,
                key="avo_color_by"
            )

        with col2:
            selected_cmap = st.selectbox(
                "Color Scale",
                color_map_options,
                index=color_map_options.index("RdBu"),
                key="avo_colorscale"
            )
        if color_col == "Auto (Facies/A)":
            if "Facies" in master_df.columns:
                color_data = master_df["Facies"].astype("category").cat.codes
            else:
                color_data = A
        else:
            color_data = master_df[color_col]

        colorscale = selected_cmap

        fig = go.Figure()

        fig.add_trace(
            go.Scattergl(
                x=A,
                y=B,
                mode="markers",
                marker=dict(
                    size=5,
                    color=color_data,
                    colorscale=colorscale,
                    showscale=True
                ),
                name="AVO Points"
            )
        )

        fig.update_layout(
            title=f"AVO Crossplot ({avo_method})",
            xaxis_title="Intercept (A)",
            yaxis_title="Gradient (B)",
            height=600
        )

        st.plotly_chart(fig, use_container_width=True)
        # ======================================
        # QC SUMMARY
        # ======================================
        st.markdown("### 🧪 QC Summary")

        # ======================================
        # 🔥 QC METRICS DATA
        # ======================================
        total = len(master_df)

        metrics_data = {
            "Valid VP": vp.notna().sum(),
            "Valid VS": vs.notna().sum(),
            "Valid Rho": rho.notna().sum(),
            "Missing VP": vp.isna().sum(),
            "Missing VS": vs.isna().sum(),
            "Missing Rho": rho.isna().sum(),
            "Data Coverage (%)": (
                (vp.notna() & vs.notna() & rho.notna()).sum() / total * 100
                if total > 0 else 0
            )
        }

        # ======================================
        # 🔥 CARD STYLE (SAMA STYLE APP KAMU)
        # ======================================
        card_style = """
            background: linear-gradient(180deg, #0b1220, #060a18);
            border-radius: 16px;
            border: 1px solid rgba(249,115,22,0.35);
            text-align: center;
            padding: 20px;
            box-shadow: 2px 2px 8px rgba(0,0,0,0.2);
        """

        # ======================================
        # 🔥 DISPLAY CARDS
        # ======================================
        cols_per_row = 3
        metrics_list = list(metrics_data.items())

        for i in range(0, len(metrics_list), cols_per_row):
            row_metrics = metrics_list[i:i+cols_per_row]
            cols = st.columns(len(row_metrics), gap="large")

            for col, (title, value) in zip(cols, row_metrics):
                if isinstance(value, float):
                    display_value = f"{value:.1f}"
                else:
                    display_value = f"{int(value)}"

                with col:
                    st.markdown(
                        f"""
                        <div style="{card_style}">
                            <div style="font-size:14px; font-weight:600; color:#f97316;">
                                {title}
                            </div>
                            <div style="font-size:26px; font-weight:700; color:#e5e7eb; margin-top:5px;">
                                {display_value}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

        # ======================================
        # 📊 AVO CURVE
        # ======================================
        st.markdown("### 📊 AVO Curve (Sample)")

        fig = go.Figure()

        for i in range(0, len(theta), 2):
            fig.add_trace(
                go.Scatter(
                    x=R[i],
                    y=y_axis,
                    mode="lines",
                    name=f"{np.degrees(theta[i]):.0f}°"
                )
            )

        fig.update_yaxes(autorange="reversed")
        fig.update_layout(
            title=f"AVO Curves ({avo_method})",
            xaxis_title="Reflection Coefficient",
            yaxis_title="Depth",
            height=600
        )
        st.plotly_chart(fig, use_container_width=True)

        # ======================================
        # 📋 PREVIEW
        # ======================================
        st.markdown("### 📋 Result Preview")
        st.dataframe(out_df, use_container_width=True)
    st.info(f"Using AVO Method: {avo_method}")
    return get_masked_df()
