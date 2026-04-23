import streamlit as st
import pandas as pd
from io import BytesIO
import numpy as np
from utils.state_manager import get_result, get_df


# =====================================================
# SCENARIO INTELLIGENCE
# =====================================================
def build_scenario_intelligence(mc_df, scenarios):
    rows = []

    for sc in scenarios:
        name = sc["name"]
        df_sc = mc_df[mc_df["scenario"] == name]

        if df_sc.empty:
            continue

        oil_col = next(
            (c for c in df_sc.columns if c.lower() in ["oil", "oiip", "ooip", "oil_in_place", "stooip"]),
            None
        )

        if oil_col is None:
            raise ValueError(
                f"No OIIP/Oil column found in scenario {name}. Available: {list(df_sc.columns)}"
            )

        rows.append({
            "Scenario": name,
            "P10": np.percentile(df_sc[oil_col], 10),
            "P50": np.percentile(df_sc[oil_col], 50),
            "P90": np.percentile(df_sc[oil_col], 90),
            "Mean": df_sc[oil_col].mean(),

            "Use_Phi": sc.get("use_phi", False),
            "Use_Perm": sc.get("use_perm", False),

            "Porosity_Range": str(sc.get("porosity", "")),
            "Perm_Range": str(sc.get("permeability", "")),

            "API_Range": str(sc.get("api", "")),
            "Rs_Range": str(sc.get("rs", "")),

            "Has_Flow_Model": all(k in sc for k in ["rw", "re", "skin"]),

            "Uncertainty_Score": (
                (np.percentile(df_sc[oil_col], 90) - np.percentile(df_sc[oil_col], 10))
                / np.percentile(df_sc[oil_col], 50)
                if np.percentile(df_sc[oil_col], 50) != 0 else 0
            )
        })

    return pd.DataFrame(rows)


def extract_engine_trace(scenarios):
    return pd.DataFrame([
        {
            "Scenario": sc["name"],
            "Use_Phi": sc.get("use_phi", False),
            "Use_Perm": sc.get("use_perm", False),
            "Has_Bo": "bo" in sc,
            "Has_Pressure": "pressure" in sc,
            "Has_Flow_Model": all(k in sc for k in ["rw", "re", "skin"])
        }
        for sc in scenarios
    ])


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

    df_log = get_df()

    # =========================
    # SCENARIO SUMMARY
    # =========================
    scenario_summary = None

    if mc_df is not None and not mc_df.empty and scenarios:
        base = build_scenario_intelligence(mc_df, scenarios)
        trace = extract_engine_trace(scenarios)
        scenario_summary = base.merge(trace, on="Scenario", how="left")

    # =========================
    # ECONOMICS
    # =========================
    df_econ = None

    if cashflow is not None and dcf is not None and econ_t is not None:
        cashflow = np.array(cashflow)
        dcf = np.array(dcf)
        econ_t = np.array(econ_t)

        n = min(len(econ_t), len(cashflow), len(dcf))

        df_econ = pd.DataFrame({
            "Time": econ_t[:n],
            "Cashflow": cashflow[:n],
            "Discounted_CF": dcf[:n],
            "Cumulative_CF": np.cumsum(cashflow[:n]),
            "Cumulative_DCF": np.cumsum(dcf[:n])
        })

    # =====================================================
    # SINGLE SOURCE OF TRUTH EXPORT MAP
    # =====================================================
    data_map_final = {}

    # =========================
    # PROJECT INFO (VERTICAL)
    # =========================
    project_vertical = project_info_df.T.reset_index()
    project_vertical.columns = ["Parameter", "Value"]

    # =========================
    # SCENARIO TABLE
    # =========================
    scenario_table = scenario_summary.copy() if scenario_summary is not None else pd.DataFrame()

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
        qi_series = scenario_table["Uncertainty_Score"]
    else:
        qi_series = pd.Series([0])

    qi_metrics = pd.DataFrame([
        ["Average QI", qi_series.mean()],
        ["Max QI", qi_series.max()],
        ["Min QI", qi_series.min()]
    ], columns=["Parameter", "Value"])


    # =========================
    # FINAL META SHEET (CLEAN STACKED LAYOUT)
    # =========================
    meta_summary = pd.concat([
        project_vertical,
        scenario_table,
        oiip_metrics,
        qi_metrics
    ], ignore_index=True)

    data_map_final["META_SUMMARY"] = meta_summary

    # =========================
    # MC
    # =========================
    if mc_df is not None and not mc_df.empty:
        data_map_final["MC_GLOBAL"] = mc_df

        for sc in mc_df["scenario"].unique():
            data_map_final[f"MC_{sc}"] = mc_df[mc_df["scenario"] == sc]

    # =========================
    # PERCENTILES
    # =========================
    if mc_percentiles:
        data_map_final["PERCENTILES"] = pd.DataFrame([mc_percentiles])

    # =========================
    # DCA
    # =========================
    if rate is not None and t is not None:
        data_map_final["DCA"] = pd.DataFrame({
            "Time": t,
            "Rate": rate,
            "Cumulative": cum
        })

    # =========================
    # ECONOMICS
    # =========================
    if df_econ is not None:
        data_map_final["ECONOMICS"] = df_econ

    # =========================
    # LOG
    # =========================
    if df_log is not None and not df_log.empty:
        data_map_final["WELL_LOG"] = df_log

    # =====================================================
    # UI SELECTION
    # =====================================================
    export_keys = list(data_map_final.keys())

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
    TITLE_GAP = 1      # setelah "OIIP Metric"
    BLOCK_GAP = 2      # antar data block
    SECTION_GAP = 2    # antar OIIP ↔ QI
    TABLE_GAP = 2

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

    def write_title(text,):
        nonlocal row

        worksheet.write(row, 0, text, subheader_format)
        row += 1

    def write_header(text, space_after=1):
        nonlocal row

        worksheet.write(row, 0, text, title_format)
        row += 1 + space_after

    # =====================================================
    # FILENAME CONFIG
    # ====================================================
    default_filename = "subsurface_intelligence_export.xlsx"

    export_filename = st.text_input(
        "📁 Export File Name",
        value=default_filename
    )

    # =====================================================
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

                    header_df = pd.DataFrame([["Subsurface Intelligence Platform"]])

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
                    scenarios = scenario_table["Scenario"].unique() if "Scenario" in scenario_table.columns else []

                    for sc in scenarios:

                        sc_df = scenario_table[scenario_table["Scenario"] == sc]

                        if sc_df.empty:
                            continue

                        OIIP_COL = 0
                        QI_COL = 3   # kasih gap 1 kolom kosong di tengah

                        # =========================
                        # OIIP PER SCENARIO
                        # =========================
                        worksheet.merge_range(
                            row, 0, row, 4,
                            f"Key Metrics - {sc}",
                            subheader_format
                        )
                        row += 1
                        if "P10" in sc_df.columns:

                            oiip_metrics = pd.DataFrame([
                                [f"P10 {sc}", sc_df["P10"].values[0]],
                                [f"P50 {sc}", sc_df["P50"].values[0]],
                                [f"P90 {sc}", sc_df["P90"].values[0]],
                                [f"Mean {sc}", sc_df["P50"].values[0]]
                            ], columns=["Parameter", "Value"])

                            qi = sc_df["Uncertainty_Score"]

                            qi_metrics = pd.DataFrame([
                                [f"{sc} - Average QI", qi.mean()],
                                [f"{sc} - Max QI", qi.max()],
                                [f"{sc} - Min QI", qi.min()]
                            ], columns=["Parameter", "Value"])

                            worksheet.write(row, OIIP_COL, f"OIIP Metric - {sc}", header_metric_format)
                            worksheet.write(row, QI_COL, f"QI Metric - {sc}", header_metric_format)
                            row += 1

                            worksheet.write(row, OIIP_COL, "Parameter", header_metric_format)
                            worksheet.write(row, OIIP_COL+1, "Value", header_metric_format)

                            worksheet.write(row, QI_COL, "Parameter", header_metric_format)
                            worksheet.write(row, QI_COL+1, "Value", header_metric_format)

                            row += 1

                            max_len = max(len(oiip_metrics), len(qi_metrics))

                            for i in range(max_len):

                                # OIIP
                                if i < len(oiip_metrics):
                                    worksheet.write(row, OIIP_COL, oiip_metrics.iloc[i, 0])
                                    worksheet.write(row, OIIP_COL+1, oiip_metrics.iloc[i, 1])

                                # QI
                                if i < len(qi_metrics):
                                    worksheet.write(row, QI_COL, qi_metrics.iloc[i, 0])
                                    worksheet.write(row, QI_COL+1, qi_metrics.iloc[i, 1])

                                row += 1

                            row += 2  # gap after each scenario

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