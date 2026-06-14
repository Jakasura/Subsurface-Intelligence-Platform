import streamlit as st
import numpy as np
import plotly.graph_objects as go
import pandas as pd

from utils.state_manager import get_masked_df, add_column, set_result
from .geomech_core import breakout_pressure, tensile_pressure, pressure_to_mudweight_ppg, fracture_mw_ppg, horizontal_stress
from modules.log_display.ui.depth_window_ui import render_depth_window_ui
from .debug.debug_mud_window import debug_mud_window
# ==================================================
# MUD WINDOW
# ==================================================
def render_mud_window():
    st.subheader("Mud Window & Wellbore Stability")
    st.caption("⚠️ Indicative only – not for drilling design")
    df = get_masked_df()  # ✅ FIX
    if df is None or df.empty:
        st.warning("Geomechanics dataset is empty.")
        return

    # ================================
    # 🪟 DEPTH WINDOW (NEW INTEGRATION)
    # ================================
    # depth_window_cfg = render_depth_window_ui(df["Depth_m"].values, prefix="mud_window")

    # depth = df["Depth_m"]


    # Pastikan semua data geomech tersedia
    required_cols = {"Depth_m", "Sv_MPa", "PorePressure_MPa", "UCS_MPa", "Poisson_Ratio", "Shmin_MPa", "Shmax_MPa"}
    if required_cols.issubset(df.columns):
        depth_window_cfg = render_depth_window_ui(df["Depth_m"].values, prefix="mud_window")

        depth = df["Depth_m"]

        nu = np.clip(df["Poisson_Ratio"], 0.15, 0.35)
        shmin = horizontal_stress(df["Sv_MPa"], df["PorePressure_MPa"], nu)

        # df["CollapsePressure_MPa"] = breakout_pressure(
        #     df["UCS_MPa"], shmin, df["PorePressure_MPa"]
        # )

        df["CollapsePressure_MPa"] = breakout_pressure(
            df["UCS_MPa"], 
            df["Shmin_MPa"], 
            df["Shmax_MPa"], 
            df["PorePressure_MPa"]
        )

        # df["FracturePressure_MPa"] = tensile_pressure(
        #     df["PorePressure_MPa"], df["Sv_MPa"], k=0.9
        # )

        df["FracturePressure_MPa"] = tensile_pressure(
            df["PorePressure_MPa"], df["Shmin_MPa"],  df["Shmax_MPa"]
        )

        df["MW_Collapse_ppg"] = pressure_to_mudweight_ppg(
            df["CollapsePressure_MPa"], df["Depth_m"]
        )

        df["MW_Fracture_ppg"] = fracture_mw_ppg(
            df["PorePressure_MPa"],
            df["Shmin_MPa"],
            df["Shmax_MPa"],
            df["Depth_m"]
        )

        # ================================
        # PLOT
        # ================================
        fig = go.Figure()

        # ============================
        # CLEAN SORT FIRST
        # ============================
        df_clean = df.sort_values("Depth_m").copy()

        x1 = df_clean["CollapsePressure_MPa"].to_numpy()
        x2 = df_clean["FracturePressure_MPa"].to_numpy()
        y  = df_clean["Depth_m"].to_numpy()

        mask = np.isfinite(x1) & np.isfinite(x2) & np.isfinite(y)

        x1, x2, y = x1[mask], x2[mask], y[mask]

        if len(x1) < 2:
            st.warning("Not enough data for mud window shading")
            return

        # ============================
        # DETECT DEPTH GAPS
        # ============================
        dy = np.diff(y)
        gap_threshold = np.nanmedian(dy) * 3  # robust adaptive threshold

        segments = np.where(dy > gap_threshold)[0] + 1
        split_idx = np.r_[0, segments, len(y)]

        # ============================
        # BUILD MULTI-POLYGON SHADING
        # ============================
        for i in range(len(split_idx) - 1):
            a = split_idx[i]
            b = split_idx[i + 1]

            if b - a < 2:
                continue

            x1_seg = x1[a:b]
            x2_seg = x2[a:b]
            y_seg  = y[a:b]

            # remove any remaining invalids safely
            m = np.isfinite(x1_seg) & np.isfinite(x2_seg)
            x1_seg, x2_seg, y_seg = x1_seg[m], x2_seg[m], y_seg[m]

            if len(x1_seg) < 2:
                continue

            x_poly = np.concatenate([x1_seg, x2_seg[::-1]])
            y_poly = np.concatenate([y_seg, y_seg[::-1]])

            fig.add_trace(go.Scatter(
                x=x_poly,
                y=y_poly,
                fill="toself",
                fillcolor="rgba(0,200,0,0.25)",
                line=dict(width=0),
                mode="lines",
                name="Mud Window" if i == 0 else None,
                showlegend=(i == 0),
                hoverinfo="skip"
            ))

        # Collapse
        fig.add_trace(go.Scatter(
            x=df["CollapsePressure_MPa"],
            y=df["Depth_m"],
            name="Collapse Pressure",
            line=dict(color="red"),
            hovertemplate="Depth: %{y:.0f} m<br>Collapse Pressure: %{x:.2f} MPa"
        ))

        # Fracture
        fig.add_trace(go.Scatter(
            x=df["FracturePressure_MPa"],
            y=df["Depth_m"],
            name="Fracture Pressure",
            line=dict(color="blue"),
            hovertemplate="Depth: %{y:.0f} m<br>Fracture Pressure: %{x:.2f} MPa"
        ))

        # Overburden
        fig.add_trace(go.Scatter(
            x=df["Sv_MPa"],
            y=df["Depth_m"],
            name="Overburden Sv",
            line=dict(color="cyan", dash="dash"),
            hovertemplate="Depth: %{y:.0f} m<br>Overburden Sv: %{x:.2f} MPa"
        ))


        fig.add_trace(go.Scatter(
            x=df["MW_Collapse_ppg"] * 1.5,
            y=df["Depth_m"],
            name="MW Collapse (ppg)",
            line=dict(color="orange", dash="dot"),
            hovertemplate="Depth: %{y} m<br>MW Collapse: %{x:.2f} ppg"
        ))

        fig.add_trace(go.Scatter(
            x=df["MW_Fracture_ppg"] * 1.5,
            y=df["Depth_m"],
            name="MW Fracture (ppg)",
            line=dict(color="purple", dash="dot"),
            hovertemplate="Depth: %{y} m<br>MW Fracture: %{x:.2f} ppg"
        ))

        # ================================
        # 🪟 APPLY DEPTH WINDOW (IMPORTANT PART)
        # ================================
        if depth_window_cfg["enabled"]:
            top = float(depth_window_cfg["top"])
            bottom = float(depth_window_cfg["bottom"])

            fig.update_yaxes(
                range=[bottom, top],   # reversed axis logic
                title="Depth (m)",
                showgrid=True
            )
        else:
            fig.update_yaxes(
                autorange="reversed",
                title="Depth (m)",
                showgrid=True
            )

        fig.update_layout(
            height=720,
            xaxis=dict(title="Pressure (MPa) / Mud Weight (scaled)"),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            dragmode="pan"   # penting untuk “scroll feel”
        )

        st.plotly_chart(fig, use_container_width=True)

        add_column("CollapsePressure_MPa", df["CollapsePressure_MPa"].values, source="geomechanics", overwrite=True, unit="MPa")
        add_column("FracturePressure_MPa", df["FracturePressure_MPa"].values, source="geomechanics", overwrite=True, unit="MPa")
        add_column("MW_Collapse_ppg", df["MW_Collapse_ppg"].values, source="geomechanics", overwrite=True, unit="ppg")
        add_column("MW_Fracture_ppg", df["MW_Fracture_ppg"].values, source="geomechanics", overwrite=True, unit="ppg")

        set_result("geomechanics", "mud_window", {
            "collapse": df["CollapsePressure_MPa"],
            "fracture": df["FracturePressure_MPa"]
        })

        set_result("geomechanics", "mud_units", {
            "CollapsePressure_MPa": "MPa",
            "FracturePressure_MPa": "MPa",
            "MW_Collapse_ppg": "ppg",
            "MW_Fracture_ppg": "ppg"
        })

        debug_mud_window(
            depth_m=df["Depth_m"].values,
            sv=df["Sv_MPa"].values,
            pp=df["PorePressure_MPa"].values,
            ucs=df["UCS_MPa"].values,
            collapse=df["CollapsePressure_MPa"].values,
            fracture=df["FracturePressure_MPa"].values,
            mw_collapse=df["MW_Collapse_ppg"].values,
            mw_fracture=df["MW_Fracture_ppg"].values,
            shmin=df["Shmin_MPa"].values,
            shmax=df["Shmax_MPa"].values
        )

        # ================================
        # Mud Window QC
        # ================================
        mw_window = np.nanmean(df["MW_Fracture_ppg"] - df["MW_Collapse_ppg"])
        if mw_window < 1.0:
            st.warning("⚠️ Very narrow mud window (< 1 ppg)")
        else:
            st.success(f"✅ Mud window OK (~{mw_window:.2f} ppg)")
        st.divider()
        # ================================
        # PREVIEW TABLE – Gabungan Rock Properties + Stress + Mud Window
        # ================================
        preview_mud = df[[
            "Sv_MPa", "PorePressure_MPa", "UCS_MPa", "Poisson_Ratio",
            "CollapsePressure_MPa", "FracturePressure_MPa",
            "MW_Collapse_ppg", "MW_Fracture_ppg"
        ]].copy()

        # Bisa ubah nama kolom lebih friendly
        preview_mud.rename(columns={
            "Sv_MPa": "Overburden Sv (MPa)",
            "PorePressure_MPa": "Pore Pressure (MPa)",
            "UCS_MPa": "UCS (MPa)",
            "Poisson_Ratio": "Poisson Ratio",
            "CollapsePressure_MPa": "Collapse Pressure (MPa)",
            "FracturePressure_MPa": "Fracture Pressure (MPa)",
            "MW_Collapse_ppg": "MW Collapse (ppg)",
            "MW_Fracture_ppg": "MW Fracture (ppg)"
        }, inplace=True)

        st.subheader("Preview Table – Mud Window & Rock Properties")
        st.dataframe(preview_mud, use_container_width=True, height=420)

        st.subheader("Preview Table – Statistics Summary")
        debug_df = pd.DataFrame({
            "Depth": df["Depth_m"],
            "UCS": df["UCS_MPa"],
            "Shmin": df["Shmin_MPa"],
            "Shmax": df["Shmax_MPa"],
            "Pp": df["PorePressure_MPa"],
            "Collapse": df["CollapsePressure_MPa"]
        })

        st.dataframe(debug_df.describe())

    else:
        st.info("Run Rock Properties & Stress first.")