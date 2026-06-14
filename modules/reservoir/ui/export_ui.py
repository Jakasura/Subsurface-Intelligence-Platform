import streamlit as st
import pandas as pd
from io import BytesIO
import numpy as np
from utils.state_manager import get_result, get_masked_df

from modules.reservoir.core.export_images import export_figures_zip

from io import BytesIO
import streamlit as st

from modules.reservoir.core.export_utils import (
    safe_num, 
    export_figures_pdf,
    build_scenario_intelligence,
    extract_engine_trace,
    get_metric_labels,
)

# =====================================================
# MAIN UI
# =====================================================
def render_export_ui():

    st.subheader("📤 Export & Reporting (Full System)")

    # =========================
    # PROJECT INFO
    # =========================
    st.markdown("### 🧾 Project Information")

    col1, col2 = st.columns(2)

    with col1:
        project_name = st.text_input("Project Name", "")
        field_name = st.text_input("Field Name", "")
        well_name = st.text_input("Well Name", "")

    with col2:
        analyst = st.text_input("Analyst Name", "")
        company = st.text_input("Company", "")
        notes = st.text_area("Notes")

    project_info_df = pd.DataFrame([{
        "Project Name": project_name,
        "Field": field_name,
        "Well": well_name,
        "Analyst": analyst,
        "Company": company,
        "Notes": notes,
        "Export Time": pd.Timestamp.now()
    }])

    # =========================
    # SESSION DATA
    # =========================
    mc_df = st.session_state.get("mc_df")
    scenarios = st.session_state.get("scenarios", [])
    mc_percentiles = st.session_state.get("mc_percentiles")

    rate = get_result("dca", "rate")
    t = get_result("dca", "time")
    cum = get_result("dca", "cum")

    cashflow = st.session_state.get("cashflow")
    dcf = st.session_state.get("dcf")
    econ_t = st.session_state.get("econ_t")

    df_log = get_masked_df()

    # =========================
    # SCENARIO SUMMARY
    # =========================
    scenario_summary = None

    if mc_df is not None and not mc_df.empty and scenarios:
        base = build_scenario_intelligence(mc_df, scenarios)
        trace = extract_engine_trace(scenarios)
        scenario_summary = base.merge(trace, on="Scenario", how="left")

    # =========================
    # ECONOMICS (FULL UI MATCH)
    # =========================
    data_map_final = {}

    df_econ = st.session_state.get("df_econ")
    if df_econ is None:

        # 1. Full economics table (recommended)
        if st.session_state.get("economics_table") is not None:
            df_econ = st.session_state.get("economics_table")

        # 2. Legacy fallback
        elif dcf is not None and econ_t is not None:

            # jika ndarray → convert minimal DataFrame
            if isinstance(dcf, np.ndarray):
                df_econ = pd.DataFrame({
                    "Time": econ_t,
                    "Discounted CF": dcf
                })
            else:
                df_econ = dcf

        elif cashflow is not None and econ_t is not None:

            if isinstance(cashflow, np.ndarray):
                df_econ = pd.DataFrame({
                    "Time": econ_t,
                    "Net Cashflow": cashflow
                })
            else:
                df_econ = cashflow

    # =====================================================
    # FINAL TYPE SAFETY
    # =====================================================
    if df_econ is None:
        df_econ = pd.DataFrame()

    # kalau masih ndarray → paksa convert
    if isinstance(df_econ, np.ndarray):
        df_econ = pd.DataFrame(df_econ)

    # kalau bukan DataFrame → fallback aman
    if not isinstance(df_econ, pd.DataFrame):
        df_econ = pd.DataFrame()

    # =========================
    # ECONOMICS SESSION SUMMARY
    # =========================
    econ_store = st.session_state.get("economics_store", {})

    econ_summary_all = []

    for idx, (case_id, econ_session) in enumerate(econ_store.items(), start=1):

        export_case_name_eco = f"ECON_CASE_{idx:02d}"

        df_econ = econ_session.get("economics_table")

        if df_econ is None or df_econ.empty:
            continue

        # ---------------------------------------------
        # CAPEX SUMMARY
        # ---------------------------------------------
        capex_schedule_export = econ_session.get("capex_schedule", [])

        capex_types = ", ".join([x.get("type", "") for x in capex_schedule_export])
        capex_years = ", ".join([str(x.get("year", 0)) for x in capex_schedule_export])
        capex_values = ", ".join([str(x.get("value", 0)) for x in capex_schedule_export])

        payout_time_export = (
            df_econ.loc[df_econ["Cumulative CF"] > 0, "Time"].min()
            if (df_econ["Cumulative CF"] > 0).any()
            else None
        )

        econ_summary_full_df = pd.DataFrame([{
            # =========================
            # CASE INFO
            # =========================
            "Economics Case": export_case_name_eco,
            "Selected DCA": econ_session.get("selected_dca", ""),
            "Source Type": econ_session.get("source_type", ""),
            "Time Setting": econ_session.get("time_mode", ""),

            # =========================
            # ECONOMIC ASSUMPTIONS
            # =========================
            "Oil Price ($/bbl)": econ_session.get("oil_price", 0),
            "OPEX ($/bbl)": econ_session.get("opex", 0),
            "Discount Rate": econ_session.get("discount", 0),

            # =========================
            # FISCAL TERMS
            # =========================
            "Working Interest": econ_session.get("WI", 0),
            "Net Revenue Interest": econ_session.get("NRI", 0),
            "Royalty": econ_session.get("royalty", 0),
            "Tax Rate": econ_session.get("tax", 0),

            # =========================
            # OPTIONS
            # =========================
            "Economic Limit": econ_session.get("economic_limit", False),
            "Sensitivity Enabled": econ_session.get("run_sensitivity", False),

            # =========================
            # CAPEX
            # =========================
            "CAPEX Events Count": len(capex_schedule_export),
            "CAPEX Event Types": capex_types,
            "CAPEX Event Years": capex_years,
            "CAPEX Event Values": capex_values,
            "Total CAPEX": econ_session.get("total_capex", 0),

            # =========================
            # FINAL RESULTS
            # =========================
            "Total Revenue": df_econ["Revenue"].sum(),
            "Total OPEX": df_econ["OPEX"].sum(),
            "Total Tax": df_econ["Tax"].sum(),
            "Pre-Tax Total": df_econ["Pre-Tax CF"].sum(),
            "Net Cashflow Total": df_econ["Net Cashflow"].sum(),
            "NPV": econ_session.get("npv", 0),
            "IRR": econ_session.get("irr", None),
            "Payout Time": payout_time_export,
            "EUR": econ_session.get("eur", 0),
            "Peak Rate": df_econ["Rate"].max(),
            "Max Cum CF": df_econ["Cumulative CF"].max(),
            "Max Cum DCF": df_econ["Cumulative DCF"].max(),
        }])

        # =====================================================
        # MAIN SUMMARY SHEET
        # =====================================================
        econ_summary_all.append(econ_summary_full_df)

        # =====================================================
        # PER SCENARIO SHEET
        # Each selected DCA gets own economics sheet
        # =====================================================
        data_map_final[export_case_name_eco] = df_econ.copy()

    if econ_summary_all:
        data_map_final["ECONOMIC_SUMMARY"] = pd.concat(econ_summary_all, ignore_index=True)

    # =========================================================
    # 🔥 META SUMMARY INJECTION (ADD AFTER DCA META)
    # =========================================================
    if "ECONOMIC_SUMMARY" in data_map_final:
        econ_meta = data_map_final["ECONOMIC_SUMMARY"].copy()
        econ_meta_vertical = []
        for _, row_econ in econ_meta.iterrows():
            econ_meta_vertical.extend([

                # =========================
                # CASE
                # =========================
                ["Economics Case", row_econ.get("Economics Case", "")],
                ["Selected DCA", row_econ.get("Selected DCA", "")],
                ["Source Type", row_econ.get("Source Type", "")],
                ["Time Setting", row_econ.get("Time Setting", "")],

                # =========================
                # ASSUMPTIONS
                # =========================
                ["Oil Price ($/bbl)", row_econ.get("Oil Price ($/bbl)", 0)],
                ["OPEX ($/bbl)", row_econ.get("OPEX ($/bbl)", 0)],
                ["Discount Rate", row_econ.get("Discount Rate", 0)],

                # =========================
                # FISCAL
                # =========================
                ["Working Interest", row_econ.get("Working Interest", 0)],
                ["Net Revenue Interest", row_econ.get("Net Revenue Interest", 0)],
                ["Royalty", row_econ.get("Royalty", 0)],
                ["Tax Rate", row_econ.get("Tax Rate", 0)],

                # =========================
                # OPTIONS
                # =========================
                ["Economic Limit", row_econ.get("Economic Limit", False)],
                ["Sensitivity Enabled", row_econ.get("Sensitivity Enabled", False)],

                # =========================
                # CAPEX
                # =========================
                ["CAPEX Events Count", row_econ.get("CAPEX Events Count", 0)],
                ["CAPEX Event Types", row_econ.get("CAPEX Event Types", "")],
                ["CAPEX Event Years", row_econ.get("CAPEX Event Years", "")],
                ["Total CAPEX", row_econ.get("Total CAPEX", 0)],

                # =========================
                # RESULTS
                # =========================
                ["Total Revenue", row_econ.get("Total Revenue", 0)],
                ["Total OPEX", row_econ.get("Total OPEX", 0)],
                ["Total Tax", row_econ.get("Total Tax", 0)],
                ["Pre-Tax Total", row_econ.get("Pre-Tax Total", 0)],
                ["Net Cashflow Total", row_econ.get("Net Cashflow Total", 0)],
                ["NPV", row_econ.get("NPV", 0)],
                ["IRR", row_econ.get("IRR", "")],
                ["Payout Time", row_econ.get("Payout Time", "")],
                ["EUR", row_econ.get("EUR", 0)],

                ["", ""]
            ])

        econ_meta_df = pd.DataFrame(
            econ_meta_vertical,
            columns=["Parameter", "Value"]
        )

    else:
        econ_meta_df = pd.DataFrame()

    # =========================
    # PROJECT INFO (VERTICAL)
    # =========================
    project_vertical = project_info_df.T.reset_index()
    project_vertical.columns = ["Parameter", "Value"]

    # =========================
    # SCENARIO TABLE
    # =========================
    if scenario_summary is not None:
        scenario_table = scenario_summary.copy()

        # safety fallback (IMPORTANT)
        if "QI_TOTAL_Mean" not in scenario_table.columns:
            scenario_table["QI_TOTAL_Mean"] = 0
        if "QI_OIL_Mean" not in scenario_table.columns:
            scenario_table["QI_OIL_Mean"] = 0
        if "QI_GAS_Mean" not in scenario_table.columns:
            scenario_table["QI_GAS_Mean"] = 0
    else:
        scenario_table = pd.DataFrame()

    # =========================
    # KPI GLOBAL (OIIP)
    # =========================
    p10 = mc_percentiles.get("P10") if mc_percentiles else None
    p50 = mc_percentiles.get("P50") if mc_percentiles else None
    p90 = mc_percentiles.get("P90") if mc_percentiles else None

    if p10 is None or p50 is None or p90 is None:
        p10 = scenario_summary["P10"].mean() if scenario_summary is not None else 0
        p50 = scenario_summary["P50"].mean() if scenario_summary is not None else 0
        p90 = scenario_summary["P90"].mean() if scenario_summary is not None else 0

    oiip_metrics = pd.DataFrame([
        ["P10", p10],
        ["P50", p50],
        ["P90", p90],
        ["Mean", p50]
    ], columns=["Parameter", "Value"])

    # =========================
    # QI METRICS
    # =========================
    if not scenario_table.empty:
        qi_series = scenario_table.get("QI_TOTAL_Mean", pd.Series([0]))
    else:
        qi_series = pd.Series([0])

    qi_metrics = pd.DataFrame([
        ["Average QI (Total)", qi_series.mean()],
        ["Max QI (Total)", scenario_table["QI_TOTAL_Max"].max() if "QI_TOTAL_Max" in scenario_table else 0],
        ["Min QI (Total)", scenario_table["QI_TOTAL_Min"].min() if "QI_TOTAL_Min" in scenario_table else 0],

        ["Avg QI Oil", scenario_table["QI_OIL_Mean"].mean() if "QI_OIL_Mean" in scenario_table else 0],
        ["Avg QI Gas", scenario_table["QI_GAS_Mean"].mean() if "QI_GAS_Mean" in scenario_table else 0],
    ], columns=["Parameter", "Value"])


    # =========================
    # MC
    # =========================
    if mc_df is not None and not mc_df.empty:

        # full raw
        data_map_final["MC_GLOBAL"] = mc_df

        # per scenario split
        for sc in mc_df["scenario"].unique():
            data_map_final[f"MC_{sc}"] = mc_df[mc_df["scenario"] == sc]

        # =========================
        # NEW: QI-ONLY VIEW (IMPORTANT)
        # =========================
        qi_cols = [
            "scenario",
            "qi_oil",
            "qi_gas",
            "qi_total",
            "oiip",
            "giip",
            "recoverable_total"
        ]

        qi_cols = [c for c in qi_cols if c in mc_df.columns]

        data_map_final["MC_QI_METRICS"] = mc_df[qi_cols]

    # =========================
    # DCA (UPGRADED EXPORT ARCHITECTURE)
    # =========================
    if "dca_store" in st.session_state and st.session_state["dca_store"]:

        dca_rows = []
        compare_df = None

        for idx, (case_id, case) in enumerate(
            st.session_state["dca_store"].items(),
            start=1
        ):

            export_case_name = f"DCA_CASE_{idx:02d}"

            # =================================================
            # SOURCE NORMALIZATION
            # =================================================
            raw_source = str(case.get("source", "Manual"))

            is_mc = raw_source in [
                "From Monte Carlo",
                "Monte Carlo",
                "mc"
            ]

            source_label = "Monte Carlo" if is_mc else "Manual"

            # =================================================
            # UNIVERSAL DCA SUMMARY SCHEMA
            # IMPORTANT:
            # Header harus match DCA UI
            # =================================================
            dca_rows.append({

                # =========================
                # CASE INFO
                # =========================
                "Case Name": export_case_name,
                "Original Case ID": case_id,
                "Source": source_label,

                # =========================
                # DCA UI INPUTS
                # =========================
                "Initial Rate (bbl/day)": case.get("qi", 0),
                "Decline Rate (/year)": case.get("di", 0),
                "Decline Model": case.get("model", ""),
                "b-factor": case.get("b_factor", None),
                "Forecast Period (years)": case.get("years", 0),
                "Time Resolution": case.get("n_points", 0),

                # =========================
                # MONTE CARLO CONTEXT
                # =========================
                "Scenario": case.get("scenario", ""),
                "QI Selection Mode": case.get("qi_mode", ""),
                "Source Distribution": source_label,

                # =========================
                # OUTPUTS
                # =========================
                "EUR (Estimated)": case.get("eur", 0),
                "Final Rate (bbl/day)": (
                    case["rate"][-1]
                    if "rate" in case and len(case["rate"]) > 0
                    else 0
                ),

                "Created At": case.get("created_at", "")
            })

            # =================================================
            # DETAIL SHEET
            # =================================================
            detail_df = pd.DataFrame({
                "Time (years)": case["time"],
                "Rate (bbl/day)": case["rate"],
                "Cumulative (bbl)": case["cum"]
            })

            data_map_final[export_case_name] = detail_df

            # =================================================
            # COMPARE SHEET
            # =================================================
            case_rate_df = pd.DataFrame({
                "Time (years)": case["time"],
                f"{export_case_name}_Rate": case["rate"]
            })

            if compare_df is None:
                compare_df = case_rate_df

            else:
                compare_df = pd.merge(
                    compare_df,
                    case_rate_df,
                    on="Time (years)",
                    how="outer"
                )

        # =================================================
        # FINAL DCA SUMMARY
        # =================================================
        dca_summary_df = pd.DataFrame(dca_rows)
        data_map_final["DCA_SUMMARY"] = dca_summary_df

        # =================================================
        # DCA COMPARE
        # =================================================
        if compare_df is not None and not compare_df.empty:
            compare_df = compare_df.sort_values(
                "Time (years)"
            ).reset_index(drop=True)

            data_map_final["DCA_COMPARE"] = compare_df

    # =====================================================
    # 🔥 META SUMMARY INJECTION (SAFE)
    # =====================================================
    if "DCA_SUMMARY" in data_map_final:

        dca_meta = data_map_final["DCA_SUMMARY"].copy()

        dca_meta_vertical = []

        for _, row_dca in dca_meta.iterrows():

            dca_meta_vertical.extend([
                ["DCA Case", row_dca.get("Case Name", "")],
                ["Original Case ID", row_dca.get("Original Case ID", "")],
                ["Source", row_dca.get("Source", "")],

                ["Initial Rate (bbl/day)", row_dca.get("Initial Rate (bbl/day)", 0)],
                ["Decline Rate (/year)", row_dca.get("Decline Rate (/year)", 0)],
                ["Decline Model", row_dca.get("Decline Model", "")],
                ["b-factor", row_dca.get("b-factor", "")],
                ["Forecast Period (years)", row_dca.get("Forecast Period (years)", 0)],
                ["Time Resolution", row_dca.get("Time Resolution", 0)],

                ["Scenario", row_dca.get("Scenario", "")],
                ["QI Selection Mode", row_dca.get("QI Selection Mode", "")],
                ["Source Distribution", row_dca.get("Source Distribution", "")],

                ["EUR (Estimated)", row_dca.get("EUR (Estimated)", 0)],
                ["Final Rate (bbl/day)", row_dca.get("Final Rate (bbl/day)", 0)],
                ["Created At", row_dca.get("Created At", "")],

                ["", ""],
            ])

        dca_meta_df = pd.DataFrame(
            dca_meta_vertical,
            columns=["Parameter", "Value"]
        )

    else:
        dca_meta_df = pd.DataFrame()

    # =====================================================
    # 🔥 UPDATE FINAL META SUMMARY
    # =====================================================
    meta_summary = pd.concat([
        project_vertical,
        scenario_table,
        oiip_metrics,
        qi_metrics,
        dca_meta_df,
        econ_meta_df
    ], ignore_index=True)

    data_map_final["META_SUMMARY"] = meta_summary

    # =========================
    # PRIORITY ORDER
    # =========================
    priority_order = []

    # 1. META FIRST
    if "META_SUMMARY" in data_map_final:
        priority_order.append("META_SUMMARY")

    # 2. SCENARIO / MC
    if "MC_GLOBAL" in data_map_final:
        priority_order.append("MC_GLOBAL")

    mc_scenario_keys = sorted(
        [
            k for k in data_map_final.keys()
            if k.startswith("MC_")
            and k not in ["MC_GLOBAL", "MC_QI_METRICS"]
        ]
    )

    priority_order.extend(mc_scenario_keys)

    if "MC_QI_METRICS" in data_map_final:
        priority_order.append("MC_QI_METRICS")


    # 3. DCA SUMMARY SECOND
    if "DCA_SUMMARY" in data_map_final:
        priority_order.append("DCA_SUMMARY")

    # 4. ALL DCA CASES (SORTED)
    dca_case_keys = sorted(
        [
            k for k in data_map_final.keys()
            if k.startswith("DCA_CASE_")
        ]
    )

    priority_order.extend(dca_case_keys)

    # 5. DCA COMPARE
    if "DCA_COMPARE" in data_map_final:
        priority_order.append("DCA_COMPARE")

    # 6. ECONOMICS
    if "ECONOMIC_SUMMARY" in data_map_final:
        priority_order.append("ECONOMIC_SUMMARY")

    econ_case_keys = sorted(
        [
            k for k in data_map_final.keys()
            if k.startswith("ECON_")
            and k not in ["ECONOMIC_SUMMARY", "ECON_CAPEX_SCHEDULE"]
        ]
    )

    priority_order.extend(econ_case_keys)

    # 7. PERCENTILES
    if "PERCENTILES" in data_map_final:
        priority_order.append("PERCENTILES")

    # 8. WELL LOG LAST
    if "WELL_LOG" in data_map_final:
        priority_order.append("WELL_LOG")

    # =========================
    # ADD ANY MISSED SHEETS (SAFE)
    # =========================
    remaining_keys = [
        k for k in data_map_final.keys()
        if k not in priority_order
    ]

    export_keys = priority_order + remaining_keys

    selected = st.multiselect(
        "Select Data to Export",
        export_keys,
        default=export_keys
    )

    if not selected:
        st.warning("No data selected")
        return

    # =====================================================
    # PREVIEW
    # =====================================================
    with st.expander("Preview Export Data", expanded=False):
        for name in selected:
            df = data_map_final.get(name)
            if df is not None:
                st.write(name)
                st.dataframe(df.head())

    # =========================
    # SPACING CONFIG
    # =========================
    BLOCK_GAP = 2      # antar data block

    def write_block(df_block, space=1, header=False):
        nonlocal row

        df_block.to_excel(
            writer,
            sheet_name="META_SUMMARY",
            startrow=row,
            index=False,
            header=header
        )

        row += len(df_block) + space

    # =====================================================
    # FILENAME CONFIG
    # ====================================================
    default_filename = "subsurface_intelligence_export.xlsx"

    export_filename = st.text_input(
        "📁 Export File Name",
        value=default_filename
    )

    # =============================
    # EXPORT
    # ====================================================
    # safety: pastikan extension ada
    if not export_filename.endswith(".xlsx"):
        export_filename += ".xlsx"

    if st.button("📥 Export Selected"):
        output = BytesIO()

        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:

            for name in selected:

                df = data_map_final.get(name)

                # =================================================
                # SPECIAL CASE: META_SUMMARY (REPORT STYLE)
                # =================================================
                if name == "META_SUMMARY":
                    LOGO_PATH = "assets/petrophysics_logo.png"
                    workbook = writer.book

                    title_format = workbook.add_format({
                        "bold": True,
                        "font_size": 20,
                        "align": "center",      # horizontal center
                        "valign": "vcenter"     # vertical center
                    })

                    subheader_format = workbook.add_format({
                        "bold": True,
                        "font_size": 16,
                        "align": "center",      # horizontal center
                        "valign": "vcenter"     # vertical center
                    })

                    header_metric_format = workbook.add_format({
                        "bold": True,
                        "font_size": 12,
                        "align": "left",      # horizontal center
                        "valign": "vcenter"     # vertical center
                    })

                    worksheet = workbook.add_worksheet("META_SUMMARY")
                    writer.sheets["META_SUMMARY"] = worksheet

                    worksheet.insert_image(
                        "A1",
                        LOGO_PATH,
                        {
                            "x_scale": 0.22,
                            "y_scale": 0.22,
                            "x_offset": 4.1,
                            "y_offset": 4.1
                        }
                    )

                    LOGO_HEIGHT_ROWS = 10
                    row = LOGO_HEIGHT_ROWS

                    # =========================
                    # SPLIT COMPONENTS (REBUILD CLEAN)
                    # =========================
                    worksheet.merge_range(
                        row, 0, row, 17,
                        f"Subsurface Intelligence Platform",
                        title_format
                    )
                    row += 2

                    project_vertical = project_info_df.T.reset_index()
                    project_vertical.columns = ["Parameter", "Value"]

                    scenario_table = scenario_summary if scenario_summary is not None else pd.DataFrame()

                    # =========================
                    # WRITE IN ORDER (CLEAN REPORT)
                    # =========================
                    worksheet.merge_range(
                        row, 0, row, 2,
                        f"Project Information",
                        subheader_format
                    )
                    row += 1
                    write_block(project_vertical, space=BLOCK_GAP, header=False)

                    worksheet.merge_range(
                        row, 0, row, 17,
                        f"Scenario Table",
                        subheader_format
                    )
                    row += 1
                    write_block(scenario_table, space=3, header=True)

                    # KPI
                    for sc in scenarios:

                        sc_name = sc["name"]
                        sc_df = scenario_table[scenario_table["Scenario"] == sc_name]

                        if sc_df.empty:
                            continue

                        fluid_type = (
                            sc.get("fluid_system")
                            or (sc_df["Fluid"].iloc[0] if "Fluid" in sc_df.columns else None)
                            or "oil"
                        ).lower()

                        labels = get_metric_labels(fluid_type)

                        def to_sentence_case_fluid(fluid_type: str) -> str:
                            if not fluid_type:
                                return "Oil"

                            return " ".join(word.capitalize() for word in fluid_type.split("_"))

                        # =========================
                        # HEADER ROW 1 (MAIN TITLE)
                        # =========================
                        fluid_label = to_sentence_case_fluid(fluid_type)
                        worksheet.merge_range(
                            row, 0, row, 7,
                            f"Key Metric - {fluid_label} - {sc_name}",
                            subheader_format
                        )
                        row += 1

                        # =========================
                        # HEADER ROW 2 (SUB TITLE)
                        # =========================
                        worksheet.merge_range(
                            row, 0, row, 3,
                            f"{labels['key_title']} - {sc_name}",
                            header_metric_format
                        )

                        worksheet.merge_range(
                            row, 4, row, 7,
                            f"QI Metric - {sc_name}",
                            header_metric_format
                        )

                        row += 1

                        # =========================
                        # COLUMN HEADERS (8 COLUMNS)
                        # =========================
                        headers = [
                            "Parameter", "Value",
                            "Parameter", "Value",
                            "Parameter", "Value",
                            "Parameter", "Value"
                        ]

                        for col, h in enumerate(headers):
                            worksheet.write(row, col, h)

                        row += 1

                        # =========================
                        # OIIP / GIIP / TOTAL STATS
                        # =========================
                        df_raw = mc_df[mc_df["scenario"] == sc_name]

                        if fluid_type == "gas":
                            value_series = df_raw["giip"]
                        elif fluid_type == "gas_oil":
                            value_series = df_raw["giip"]  # atau total kalau ada
                        else:
                            value_series = df_raw["oiip"]

                        fluid_metrics = [
                            ["P10 oil", sc_df["P10"].values[0]],
                            ["P50 oil", sc_df["P50"].values[0]],
                            ["P90 oil", sc_df["P90"].values[0]],
                            ["Mean oil", sc_df["Mean"].values[0]],
                        ]

                        fluid_extra = [
                            [f"{sc_name} - Avg {labels['primary']}", value_series.mean()],
                            [f"{sc_name} - Max {labels['primary']}", value_series.max()],
                            [f"{sc_name} - Min {labels['primary']}", value_series.min()],
                        ]

                        # =========================
                        # QI METRICS (FIXED DISTRIBUTION)
                        # =========================
                        qi_metrics = [
                            ["P10 QI", sc_df["QI_P10"].values[0] if "QI_P10" in sc_df else sc_df["QI_TOTAL_Mean"].values[0]],
                            ["P50 QI", sc_df["QI_P50"].values[0] if "QI_P50" in sc_df else sc_df["QI_TOTAL_Mean"].values[0]],
                            ["P90 QI", sc_df["QI_P90"].values[0] if "QI_P90" in sc_df else sc_df["QI_TOTAL_Mean"].values[0]],
                            ["Mean QI", sc_df["QI_Mean"].values[0] if "QI_Mean" in sc_df else sc_df["QI_TOTAL_Mean"].values[0]],
                        ]

                        qi_extra = [
                            [f"{sc_name} - Avg QI", sc_df.get("QI_TOTAL_Mean", pd.Series([0])).mean()],
                            [f"{sc_name} - Max QI", sc_df.get("QI_TOTAL_Max", pd.Series([0])).max()],
                            [f"{sc_name} - Min QI", sc_df.get("QI_TOTAL_Min", pd.Series([0])).min()],
                        ]

                        # =========================
                        # WRITE ROWS (DYNAMIC SAFE - NO INDEX ERROR)
                        # =========================
                        max_len = max(
                            len(fluid_metrics),
                            len(fluid_extra),
                            len(qi_metrics),
                            len(qi_extra)
                        )

                        for i in range(max_len):

                            # =========================
                            # OIIP MAIN
                            # =========================
                            if i < len(fluid_metrics):
                                worksheet.write(row, 0, fluid_metrics[i][0])
                                worksheet.write(row, 1, safe_num(fluid_metrics[i][1]))

                            # =========================
                            # OIIP EXTRA (AVG/MAX/MIN)
                            # =========================
                            if i < len(fluid_extra):
                                worksheet.write(row, 2, fluid_extra[i][0])
                                worksheet.write(row, 3, safe_num(fluid_extra[i][1]))

                            # =========================
                            # QI MAIN
                            # =========================
                            if i < len(qi_metrics):
                                worksheet.write(row, 4, qi_metrics[i][0])
                                worksheet.write(row, 5, safe_num(qi_metrics[i][1]))

                            # =========================
                            # QI EXTRA
                            # =========================
                            if i < len(qi_extra):
                                worksheet.write(row, 6, qi_extra[i][0])
                                worksheet.write(row, 7, safe_num(qi_extra[i][1]))
                            row += 1
                        row += 2
                    continue  # skip normal export

                # =================================================
                # NORMAL EXPORT (OTHER SHEETS)
                # =================================================
                if df is None:
                    continue

                if df.empty:
                    df = pd.DataFrame({"Warning": ["Empty dataset"]})

                df.to_excel(
                    writer,
                    sheet_name=name.replace("_", " ")[:30],
                    index=False
                )

        output.seek(0)

        st.download_button(
            "⬇️ Download Full Reservoir Export",
            data=output,
            file_name=export_filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    st.divider()
    st.subheader("🖼 Export Figures")

    fig_registry = st.session_state.get("fig_registry", {})

    export_mode = st.radio(
        "Export Format",
        ["PNG (ZIP)", "PDF Report"],
        horizontal=True
    )

    if export_mode == "PDF Report":
        extra_cards = []

        for i in range(3):
            col1, col2 = st.columns(2)

            title = col1.text_input(f"Card {i+1} Title", key=f"card_title_{i}")
            value = col2.text_input(f"Card {i+1} Value", key=f"card_value_{i}")

            if title and value:
                extra_cards.append((title, value))

    selected_keys = st.multiselect(
        "Select Figures",
        list(fig_registry.keys()),
        default=list(fig_registry.keys())
    )

    # =====================================================
    # FILENAME CONFIG
    # ====================================================
    default_filename_pdf = "subsurface_intelligence_export.pdf"

    export_filename_pdf = st.text_input(
        "📁 Export File Name",
        value=default_filename_pdf,
    )

    if export_mode == "PNG (ZIP)":

        if st.button("📦 Download Figures ZIP"):
            img_zip = export_figures_zip(selected_keys)

            st.download_button(
                "Download ZIP",
                data=img_zip,
                file_name="subsurface_plots.zip",
                mime="application/zip"
            )

    else:

        if st.button("📄 Download PDF Report"):
            pdf = export_figures_pdf(selected_keys, extra_cards)

            st.download_button(
                "Download PDF",
                data=pdf,
                file_name=export_filename_pdf,
                mime="application/pdf"
            )