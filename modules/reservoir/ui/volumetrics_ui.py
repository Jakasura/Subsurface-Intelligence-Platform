import streamlit as st
from modules.reservoir.core.volumetrics import calculate_oiip
from utils.render_cards import render_cards


def render_volumetrics_ui():

    st.subheader("🪨 Deterministic Volumetrics")

    df_mc = st.session_state.get("mc_df")
    scenarios = df_mc["scenario"].unique().tolist() if df_mc is not None else []

    # =========================
    # MODE SWITCH
    # =========================
    use_mc = st.checkbox("Use Monte Carlo Mean per Scenario")

    inputs = {}

    # =====================================================
    # MODE 1: MC MODE (SHOW SCENARIO SELECTOR)
    # =====================================================
    if use_mc:

        selected_scenarios = st.multiselect(
            "Select Scenario(s)",
            scenarios,
            default=scenarios if scenarios else []
        )

        if not selected_scenarios:
            st.warning("Select at least one scenario")
            return

        if df_mc is None or df_mc.empty:
            st.warning("No Monte Carlo data available")
            return

        for sc in selected_scenarios:

            df_sc = df_mc[df_mc["scenario"] == sc]

            if df_sc.empty:
                continue

            inputs[sc] = {
                "area": df_sc["area"].mean() if "area" in df_sc.columns else 650,
                "thickness": df_sc["thickness"].mean() if "thickness" in df_sc.columns else 10,
                "porosity": df_sc["porosity"].mean() if "porosity" in df_sc.columns else 0.15,
                "sw": df_sc["sw"].mean() if "sw" in df_sc.columns else 0.25,
                "ntg": df_sc["ntg"].mean() if "ntg" in df_sc.columns else 0.7,
                "bo": df_sc["bo"].mean() if "bo" in df_sc.columns else 1.2,
            }

        st.info("Using Monte Carlo Mean Values")

    # =====================================================
    # MODE 2: MANUAL MODE (DEFAULT)
    # =====================================================
    else:

        st.info("Manual input mode active")

        # ?? hanya 1 set input global (bukan per scenario MC)
        col1, col2 = st.columns(2)

        with col1:
            area = st.number_input("Area", value=650)
            thickness = st.number_input("Thickness", value=10)
            porosity = st.number_input("Porosity", value=0.15)
            sw = st.number_input("Sw", value=0.25)

        with col2:
            ntg = st.number_input("NTG", value=0.7)
            bo = st.number_input("Bo", value=1.2)

        # pakai "GLOBAL SCENARIO"
        inputs["Manual"] = {
            "area": area,
            "thickness": thickness,
            "porosity": porosity,
            "sw": sw,
            "ntg": ntg,
            "bo": bo,
        }

    # =========================
    # CALCULATE BUTTON
    # =========================
    if st.button("🪨 Calculate OIIP"):

        results = []

        for sc, v in inputs.items():

            oiip = calculate_oiip(
                v["area"],
                v["thickness"],
                v["porosity"],
                v["sw"],
                v["ntg"],
                v["bo"],
            )

            results.append({
                "Scenario": sc,
                "OIIP": oiip
            })

        st.subheader("?? Results")

        render_cards(
            {r["Scenario"]: f"{r['OIIP']:,.0f}" for r in results},
            cols_per_row=3
        )