import streamlit as st
import pandas as pd
from modules.reservoir.core.volumetrics import calculate_oiip, calculate_giip
from utils.render_cards import render_cards, render_volumetrics_cards


def render_volumetrics_ui():

    st.subheader("🪨 Deterministic Volumetrics (Multi-Fluid System)")

    df_mc = st.session_state.get("mc_df")
    scenarios = df_mc["scenario"].unique().tolist() if df_mc is not None else []

    use_mc = st.checkbox("Use Monte Carlo Mean per Scenario")

    inputs = {}

    # =====================================================
    # MODE 1: MC MODE
    # =====================================================
    if use_mc:

        if df_mc is None or df_mc.empty:
            st.warning("No Monte Carlo data available")
            return

        selected_scenarios = st.multiselect(
            "Select Scenario(s)",
            scenarios,
            default=scenarios
        )

        if not selected_scenarios:
            st.warning("Select at least one scenario")
            return

        for sc in selected_scenarios:

            df_sc = df_mc[df_mc["scenario"] == sc]
            if df_sc.empty:
                continue

            fluid_system = df_sc["fluid_system"].iloc[0] if "fluid_system" in df_sc.columns else "oil"

            inputs[sc] = {
                "fluid_system": fluid_system,

                "area": df_sc["area"].mean(),
                "thickness": df_sc["thickness"].mean(),
                "porosity": df_sc["porosity"].mean(),
                "sw": df_sc["sw"].mean(),
                "ntg": df_sc["ntg"].mean(),

                "bo": df_sc["bo"].mean() if "bo" in df_sc.columns else None,
                "bg": df_sc["bg"].mean() if "bg" in df_sc.columns else None,
            }

        st.info("Using Monte Carlo Mean Values")

    # =====================================================
    # MODE 2: MANUAL
    # =====================================================
    else:

        st.info("Manual input mode active")

        col1, col2 = st.columns(2)

        with col1:
            fluid_system = st.selectbox(
                "Fluid System",
                ["oil", "gas", "gas_oil"]
            )

            area = st.number_input("Area", value=650)
            thickness = st.number_input("Thickness", value=10)
            porosity = st.number_input("Porosity", value=0.15)
            sw = st.number_input("Sw", value=0.25)

        with col2:
            ntg = st.number_input("NTG", value=0.7)

            bo = st.number_input("Bo", value=1.2) if fluid_system in ["oil", "gas_oil"] else None
            bg = st.number_input("Bg", value=0.005) if fluid_system in ["gas", "gas_oil"] else None

        inputs["Manual"] = {
            "fluid_system": fluid_system,
            "area": area,
            "thickness": thickness,
            "porosity": porosity,
            "sw": sw,
            "ntg": ntg,
            "bo": bo,
            "bg": bg,
        }

    # =====================================================
    # CALCULATION
    # =====================================================
    if st.button("🪨 Calculate Volumetrics"):

        results = []

        for sc, v in inputs.items():

            fluid = v["fluid_system"]

            oiip = calculate_oiip(
                v["area"], v["thickness"], v["porosity"],
                v["sw"], v["ntg"], v["bo"] if v.get("bo") else 1
            )

            giip = calculate_giip(
                v["area"], v["thickness"], v["porosity"],
                v["sw"], v["ntg"], v["bg"] if v.get("bg") else 1
            )

            # =========================
            # FLUID LOGIC
            # =========================
            if fluid == "oil":
                total = oiip
            elif fluid == "gas":
                total = giip
            else:
                total = oiip + giip

            results.append({
                "Scenario": sc,
                "Fluid": fluid,
                "OIIP": oiip if fluid in ["oil", "gas_oil"] else None,
                "GIIP": giip if fluid in ["gas", "gas_oil"] else None,
                "Total Inplace": total
            })

        st.subheader("📊 Results")

        all_cards = {}

        for r in results:

            scenario_name = r["Scenario"]
            fluid = r["Fluid"]

            cards = {}

            # =========================
            # RAW NUMERIC ONLY (IMPORTANT)
            # =========================
            if fluid in ["oil", "gas_oil"]:
                if r.get("OIIP") is not None:
                    cards["OIIP (STB)"] = float(r["OIIP"])

            if fluid in ["gas", "gas_oil"]:
                if r.get("GIIP") is not None:
                    cards["GIIP (MSCF)"] = float(r["GIIP"])

            if r.get("Total Inplace") is not None:
                cards["TOTAL INPLACE"] = float(r["Total Inplace"])

            all_cards[scenario_name] = cards


        render_volumetrics_cards(all_cards, cols_per_row=3)