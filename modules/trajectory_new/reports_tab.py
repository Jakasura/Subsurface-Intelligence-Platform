import io
import streamlit as st
import pandas as pd
from datetime import datetime

from utils.render_cards import render_cards


# ======================================================
# HELPERS
# ======================================================
def compute_module_health(reports):

    total = len(reports)
    available = sum(1 for r in reports.values() if r)

    return {
        "Total Modules": total,
        "Available": available,
        "Missing": total - available,
        "Readiness (%)": round((available / total) * 100, 1) if total else 0
    }


def status_chip(status: bool):

    return "🟢 AVAILABLE" if status else "🔴 MISSING"


# ======================================================
# MAIN
# ======================================================
def render_reports_tab(df_trajectory):

    st.header("📋 Engineering Reports (Unified Intelligence System)")

    st.caption("Centralized multi-disciplinary engineering reporting hub")

    # ==================================================
    # HELP
    # ==================================================
    with st.expander("❓ Report Parameter Guide", expanded=False):

        st.markdown("""
        ### Core Functions
        
        **Report Types**
        - Daily Drilling Report
        - Well Delivery Summary
        - Pad Review
        - Management Summary
        
        **System Features**
        - Multi-module aggregation
        - Real-time session sync
        - Audit-ready structure
        - Engineering traceability
        """)

    # ==================================================
    # LOAD REPORTS
    # ==================================================
    reports = {
        "Trajectory": st.session_state.get("trajectory_report"),
        "Survey": st.session_state.get("survey_report"),
        "QAQC": st.session_state.get("qaqc_report"),
        "Anti-Collision": st.session_state.get("anti_collision_report"),
        "Target Window": st.session_state.get("target_window_report"),
        "Completion": st.session_state.get("completion_report"),
        "Pad Map": st.session_state.get("pad_map_report"),
        "Analytics": st.session_state.get("analytics_report"),
    }

    # ==================================================
    # SYSTEM HEALTH SCORE (NEW)
    # ==================================================
    health = compute_module_health(reports)

    st.subheader("📡 System Health Overview")

    render_cards({
        "Readiness": f"{health['Readiness (%)']}%",
        "Available Modules": health["Available"],
        "Missing Modules": health["Missing"]
    }, cols_per_row=3)

    if health["Readiness (%)"] < 60:
        st.warning("⚠ System incomplete — some engineering modules not yet generated")
    elif health["Readiness (%)"] < 100:
        st.info("ℹ System partially ready — some modules pending")
    else:
        st.success("✅ Full engineering system ready")

    # ==================================================
    # MODULE STATUS (UPGRADED UI)
    # ==================================================
    st.subheader("📊 Module Status Matrix")

    status_cols = st.columns(4)

    for i, (name, rpt) in enumerate(reports.items()):

        with status_cols[i % 4]:

            st.subheader(f"**🧩 {name} Module**")
            st.subheader(status_chip(bool(rpt)))

            if rpt:
                st.caption("✓ Data linked")
            else:
                st.caption("✗ Not generated")

    # ==================================================
    # DETAILED REPORT VIEW
    # ==================================================
    st.divider()
    st.subheader("📁 Detailed Engineering Reports")
    for name, rpt in reports.items():

        if not rpt:
            continue

        # ===============================
        # MODULE REPORT CONTAINER
        # ===============================
        with st.expander(f"🧩 {name} Engineering Module", expanded=False):

            st.subheader(f"📊 {name} Report Overview")

            # ===========================
            # SUMMARY SECTION
            # ===========================
            if rpt.get("summary") is not None:

                with st.expander("📊 Summary", expanded=False):
                    st.dataframe(rpt["summary"], use_container_width=True)

            # ===========================
            # METRICS SECTION
            # ===========================
            if rpt.get("metrics") is not None:

                with st.expander("📈 Engineering Metrics", expanded=False):

                    if isinstance(rpt["metrics"], dict):
                        render_cards(rpt["metrics"], cols_per_row=3)
                    else:
                        st.dataframe(rpt["metrics"], use_container_width=True)

            # ===========================
            # ISSUES SECTION
            # ===========================
            if rpt.get("issues") is not None:

                with st.expander("⚠ Issues & Alerts", expanded=False):

                    if isinstance(rpt["issues"], pd.DataFrame):

                        if not rpt["issues"].empty:
                            st.dataframe(rpt["issues"], use_container_width=True)
                        else:
                            st.success("No engineering issues detected")
                    else:
                        st.write(rpt["issues"])

            # ===========================
            # DETAILS SECTION
            # ===========================
            if rpt.get("details") is not None:

                with st.expander("📄 Detailed Data", expanded=False):
                    st.dataframe(rpt["details"], use_container_width=True)

    # ==================================================
    # MASTER EXPORT (UPGRADED)
    # ==================================================
    st.subheader("💾 Master Engineering Export")

    export_data = {}

    for k, v in reports.items():

        if not v:
            continue

        export_data[k] = {
            "summary": v.get("summary").to_dict() if v.get("summary") is not None else None,
            "metrics": (
                v.get("metrics").to_dict()
                if isinstance(v.get("metrics"), pd.DataFrame)
                else v.get("metrics")
            ),
            "issues": (
                v.get("issues").to_dict()
                if isinstance(v.get("issues"), pd.DataFrame)
                else v.get("issues")
            ),
            "details": (
                v.get("details").to_dict()
                if isinstance(v.get("details"), pd.DataFrame)
                else v.get("details")
            ),
            "timestamp": str(datetime.now())
        }

    st.download_button(
        "⬇ Download Master Report (JSON)",
        data=pd.Series(export_data).to_json(),
        file_name="engineering_master_report.json",
        mime="application/json"
    )

    # ==================================================
    # EXCEL EXPORT
    # ==================================================
    excel_buffer = io.BytesIO()

    with pd.ExcelWriter(excel_buffer, engine="xlsxwriter") as writer:

        for module_name, module_data in reports.items():

            if not module_data:
                continue

            for section in ["summary", "metrics", "issues", "details"]:

                data = module_data.get(section)

                if data is None:
                    continue

                sheet_name = f"{module_name[:12]}_{section[:10]}"

                if isinstance(data, pd.DataFrame):
                    data.to_excel(writer, sheet_name=sheet_name, index=False)

                elif isinstance(data, dict):
                    pd.DataFrame(
                        list(data.items()),
                        columns=["Metric", "Value"]
                    ).to_excel(writer, sheet_name=sheet_name, index=False)

    excel_buffer.seek(0)

    st.download_button(
        "⬇ Download Master Report (Excel)",
        data=excel_buffer,
        file_name="engineering_master_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    # ==================================================
    # INSIGHT ENGINE (NEW)
    # ==================================================
    st.subheader("🧠 System Insight")

    if health["Readiness (%)"] == 100:
        st.success("All engineering modules are fully synchronized and ready for export.")
    elif health["Readiness (%)"] > 60:
        st.info("System is operational but some modules still missing for full audit readiness.")
    else:
        st.warning("System incomplete — report integrity is limited.")

    # ==================================================
    # ARCHITECTURE DOC
    # ==================================================
    with st.expander("📘 Engineering Architecture"):

        st.markdown("""
        ### Unified Reporting Architecture

        All modules feed into centralized report system:

        - trajectory_report
        - survey_report
        - qaqc_report
        - anti_collision_report
        - target_window_report
        - completion_report
        - pad_map_report
        - analytics_report

        ### Key Benefits:
        ✔ Single source of truth  
        ✔ Audit-ready engineering reports  
        ✔ Cross-module consistency  
        ✔ Scalable architecture  
        ✔ Real-time synchronization  
        """)