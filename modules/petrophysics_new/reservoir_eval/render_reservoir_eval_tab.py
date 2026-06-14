import streamlit as st
import pandas as pd
import numpy as np
import io
import plotly.graph_objects as go
from st_aggrid import AgGrid, GridOptionsBuilder
import plotly.express as px
from utils.state_manager import (
    get_masked_df,
    add_column,
    get_grouped_curve_options,
    build_col_name,
    get_meta,
)

from modules.petrophysics_new.reservoir_eval.calc_bvw import calc_bvw
from modules.petrophysics_new.reservoir_eval.calc_cutoff import calc_net_flags
from modules.petrophysics_new.reservoir_eval.calc_ntg import calc_ntg
from modules.petrophysics_new.reservoir_eval.calc_percentile import calc_percentiles
from modules.petrophysics_new.reservoir_eval.summary import calc_summary
from modules.petrophysics_new.reservoir_eval.display import display_plot_res_eval, display_reservoir_eval_table

# ============================
# HELPER FUNCTIONS
# ============================
def get_default_curve(options, keywords_priority):
    """
    Find best matching curve based on priority keywords
    """
    for keyword in keywords_priority:
        for opt in options:
            if opt.startswith("---"):
                continue
            if keyword in opt.upper():
                return opt

    # fallback ke first valid column
    for opt in options:
        if not opt.startswith("---"):
            return opt

    return None

# ============================
# RESERVOIR EVALUATION 
# ============================
def render_reservoir_eval_tab():
    st.subheader("Reservoir Evaluation")

    df = get_masked_df()
    depth_col = get_meta("depth_column", "DEPT")

    if df.empty:
        st.warning("No data available")
        return

    if df.columns.duplicated().any():
        df = df.loc[:, ~df.columns.duplicated()].copy()

    subtabs = st.tabs([
        "Calculation",
        "Statistics & Uncertainty",
        "Display",
        "Sensitivity Analysis"
    ])

    # =========================
    # CALCULATION (BVW + Net Flags)
    # =========================
    with subtabs[0]:
        st.markdown("### Input Logs")

        # Get all options, filter out headers / placeholders
        raw_options = get_grouped_curve_options()
        options = raw_options  # 🔥 keep header

        col1, col2 = st.columns(2)
        with col1:
            # Default VSH / PHIE mapping
            default_vsh = get_default_curve(options, ["VSH_", "VSH"])
            default_phie = get_default_curve(options, ["PHI_", "PHIE", "PHI"])

            default_sw = get_default_curve(options, ["SW_", "SW"])
            default_perm = get_default_curve(options, ["PERM_", "PERM"])

            # Selectbox with default
            vsh_col = st.selectbox(
                "Vsh",
                options,
                index=options.index(default_vsh),
                key="re_vsh",
                help="Select the VSH log. Default is automatically mapped based on naming convention."
            )
            phie_col = st.selectbox(
                "PHIE",
                options,
                index=options.index(default_phie),
                key="re_phie",
                help="Select porosity log. Default is automatically mapped based on naming convention."
            )

        with col2:
            # Default Sw / Perm mapping
            sw_candidates = [c for c in options if "SW" in c.upper()]
            default_sw = sw_candidates[0] if sw_candidates else options[0]

            perm_candidates = [c for c in options if "PERM" in c.upper()]
            default_perm = perm_candidates[0] if perm_candidates else options[0]

            sw_col = st.selectbox(
                "Sw",
                options,
                index=options.index(default_sw),
                key="re_sw",
                help="Select water saturation (Sw) log. Default is automatically mapped."
            )
            perm_col = st.selectbox(
                "Perm (optional)",
                options,
                index=options.index(default_perm),
                key="re_perm",
                help="Select permeability log (optional). Default is automatically mapped."
            )

        # =========================
        # VALIDATION (ANTI DUPLICATE INPUT)
        # =========================
        selected_cols = [vsh_col, phie_col, sw_col]

        if len(selected_cols) != len(set(selected_cols)):
            st.error("Selected logs must be unique. Ensure Vsh, PHIE, and Sw use different curves.")
            return

        if st.button("Calculate BVW"):
            # Validate columns
            missing_cols = [col for col in [phie_col, sw_col] if col not in df.columns]
            if missing_cols:
                st.warning(f"The following columns are missing in the dataset: {missing_cols}")
            else:
                bvw_series = calc_bvw(df, phie_col, sw_col)
                col_name = build_col_name("BVW", "phie_sw")
                actual_col = add_column(col_name, bvw_series, source="petrophysics_reservoir_eval", overwrite=True, unit = "unitless")
                st.session_state["bvw_col"] = actual_col
                st.success(f"{actual_col} created")

                # Real-time preview
                st.markdown("#### BVW Preview")
                st.line_chart(bvw_series)

        st.divider()

        # ---- Cutoff / Net Flags ----
        st.markdown("### Cutoff Selection")
        vsh_cutoff = st.slider("Vsh cutoff", 0.0, 1.0, 0.35, help="Vsh cutoff threshold untuk net pay")
        phie_cutoff = st.slider("PHIE cutoff", 0.0, 0.4, 0.1, help="PHIE cutoff threshold untuk net pay")
        sw_cutoff = st.slider("Sw cutoff", 0.0, 1.0, 0.6, help="Sw cutoff threshold untuk net pay")
        bvw_cutoff = st.slider("BVW cutoff", 0.0, 0.2, 0.07, help="BVW cutoff threshold untuk net pay")

        if st.button("Apply Cutoff"):
            df = get_masked_df()
            bvw_col = st.session_state.get("bvw_col")
            if bvw_col is None or bvw_col not in df.columns:
                st.warning("BVW belum dihitung. Hitung dulu di Calculation.")
                return

            net_flags_df = calc_net_flags(df, vsh_col, phie_col, sw_col, bvw_col,
                                          vsh_cutoff, phie_cutoff, sw_cutoff, bvw_cutoff)
            for col in net_flags_df.columns:
                add_column(col, net_flags_df[col], source="petrophysics_reservoir_eval", overwrite=True)
            st.success("Net flags created")

            # Preview per-log dengan warna flag
            st.markdown("#### Log Preview (Net Flags)")
            df_plot = df.assign(NET_PAY_FLAG=net_flags_df["NET_PAY_FLAG"])
            fig = go.Figure()
            fig.add_trace(go.Scatter(y=df[phie_col], mode='lines', name='PHIE'))
            fig.add_trace(go.Scatter(y=df[sw_col], mode='lines', name='Sw'))
            fig.add_trace(go.Scatter(
                y=df[bvw_col],
                mode='lines',
                name='BVW',
                line=dict(color='blue')
            ))
            # highlight net pay zones
            net_mask = df_plot["NET_PAY_FLAG"] == 1
            fig.add_trace(go.Scatter(
                y=df[bvw_col].where(net_mask),
                mode='markers',
                name='Net Pay',
                marker=dict(color='green', size=6)
            ))
            st.plotly_chart(fig, use_container_width=True)

    # =========================
    # STATISTICS & UNCERTAINTY (Sentence Case Table)
    # =========================
    with subtabs[1]:
        df = get_masked_df()
        if "NET_PAY_FLAG" not in df.columns:
            st.info("Run Calculation first (BVW + Cutoff)")
            return

        summary_df = calc_summary(df, depth_col, phie_col, sw_col, flag_col="NET_PAY_FLAG")

        # ---- Mini Metrics (Card style matching app UI) ----
        st.markdown("### Mini Metrics / Reservoir Overview")

        # Ambil metric values dari summary_df
        metrics_data = {
            "STOIIP [MMSTB]": 0.0005 * summary_df.loc[summary_df.metric=="net_thickness","value"].values[0]
                                if len(summary_df.loc[summary_df.metric=="net_thickness","value"].values) > 0 else None,
            "Average PHIE": summary_df.loc[summary_df.metric=="avg_phie","value"].values[0]
                            if len(summary_df.loc[summary_df.metric=="avg_phie","value"].values) > 0 else None,
            "Average Sw": summary_df.loc[summary_df.metric=="avg_sw","value"].values[0]
                          if len(summary_df.loc[summary_df.metric=="avg_sw","value"].values) > 0 else None,
            "NTG": summary_df.loc[summary_df.metric=="ntg","value"].values[0]
                   if len(summary_df.loc[summary_df.metric=="ntg","value"].values) > 0 else None,
            "Net Thickness": summary_df.loc[summary_df.metric=="net_thickness","value"].values[0]
                             if len(summary_df.loc[summary_df.metric=="net_thickness","value"].values) > 0 else None,
            "Gross Thickness": summary_df.loc[summary_df.metric=="gross_thickness","value"].values[0]
                               if len(summary_df.loc[summary_df.metric=="gross_thickness","value"].values) > 0 else None,
        }

        # Card style CSS
        card_style = """
            background: linear-gradient(180deg, #0b1220, #060a18);
            border-radius: 16px;
            border: 1px solid rgba(249,115,22,0.35);
            text-align: center;
            padding: 20px;
            box-shadow: 2px 2px 8px rgba(0,0,0,0.2);
        """

        # Max 4 cards per row
        cols_per_row = 3
        metrics_list = list(metrics_data.items())
        for i in range(0, len(metrics_list), cols_per_row):
            row_metrics = metrics_list[i:i+cols_per_row]
            cols = st.columns(len(row_metrics), gap="large")
            for col, (title, value) in zip(cols, row_metrics):
                display_value = f"{value:.2f}" if value is not None else "-"
                with col:
                    st.markdown(
                        f"""
                        <div style="{card_style}">
                            <div style="font-size:16px; font-weight:600; color:#f97316;">{title}</div>
                            <div style="font-size:28px; font-weight:700; color:#e5e7eb; margin-top:5px;">{display_value}</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
        st.divider()

        # ---- Summary ----
        st.markdown("### Statistics")

        # Copy summary_df supaya aman
        summary_df_display = summary_df.copy()

        # Ubah metric menjadi Sentence Case
        summary_df_display["metric"] = summary_df_display["metric"].str.replace("_", " ").str.title()
        summary_df_display["value"] = summary_df_display["value"].apply(lambda x: round(x, 4) if pd.notnull(x) else "-")
        summary_df_display = summary_df_display.rename(columns={"metric": "Metric", "value": "Value"})

        # Display table
        st.dataframe(summary_df_display, use_container_width=True)

        # ---- Percentiles / Uncertainty ----
        if phie_col in df.columns:
            pct_df = calc_percentiles(df, [phie_col])
            st.markdown("### Percentiles / Uncertainty")

            # Convert column names to Sentence Case
            pct_df_display = pct_df.copy()
            pct_df_display.columns = ["Percentile"] + [c.replace("_", " ").title() for c in pct_df_display.columns[1:]]
            st.dataframe(pct_df_display, use_container_width=True)

            # ---- Quick distribution plots ----
            bvw_col = st.session_state.get("bvw_col")
            net_mask = df["NET_PAY_FLAG"] == 1


        # ---- Download Section with Expander ----
        with st.expander("Download Data", expanded=False):
            # Pilih data
            data_options = st.multiselect(
                "Select data to download:",
                options=["Statistics", "Percentiles", "Merge"],
                default=["Statistics", "Percentiles", "Merge"]
            )

            # Pilih format
            format_option = st.radio(
                "Select file format:",
                options=["CSV", "Excel"],
                horizontal=True
            )

            # Prepare Excel buffers
            excel_buffers = {}
            if "Statistics" in data_options or "Merge" in data_options:
                buf_stats = io.BytesIO()
                with pd.ExcelWriter(buf_stats, engine="xlsxwriter") as writer:
                    summary_df_display.to_excel(writer, index=False, sheet_name="Statistics")
                excel_buffers["Statistics"] = buf_stats

            if "Percentiles" in data_options or "Merge" in data_options:
                buf_pct = io.BytesIO()
                with pd.ExcelWriter(buf_pct, engine="xlsxwriter") as writer:
                    pct_df_display.to_excel(writer, index=False, sheet_name="Percentiles")
                excel_buffers["Percentiles"] = buf_pct

            if "Merge" in data_options:
                buf_merge = io.BytesIO()
                with pd.ExcelWriter(buf_merge, engine="xlsxwriter") as writer:
                    summary_df_display.to_excel(writer, index=False, sheet_name="Statistics")
                    pct_df_display.to_excel(writer, index=False, sheet_name="Percentiles")
                excel_buffers["Merge"] = buf_merge

            # Tombol Download
            for option in data_options:
                if format_option == "CSV":
                    if option == "Statistics":
                        st.download_button(
                            "Download Statistics CSV",
                            summary_df_display.to_csv(index=False),
                            file_name="statistics.csv"
                        )
                    elif option == "Percentiles":
                        st.download_button(
                            "Download Percentiles CSV",
                            pct_df_display.to_csv(index=False),
                            file_name="percentiles.csv"
                        )
                    elif option == "Merge":
                        merged_csv = pd.concat([summary_df_display, pct_df_display], axis=1)
                        st.download_button(
                            "Download Merge CSV",
                            merged_csv.to_csv(index=False),
                            file_name="statistics_percentiles.csv"
                        )
                else:  # Excel
                    st.download_button(
                        f"Download {option} Excel",
                        excel_buffers[option],
                        file_name=f"{option.lower().replace(' ', '_')}.xlsx"
                    )
        st.divider()
            
        # =========================
        # Setup
        # =========================
        colors = {"Net Pay": "#16a34a", "Non Net": "#ef4444"}
        net_mask = df["NET_PAY_FLAG"] == 1
        plot_bg = "#f9fafb"  # Bisa diganti sesuai selera
        grid_color = "#e5e7eb"

        # =========================
        # PHIE Distribution
        # =========================
        st.markdown("#### PHIE Distribution (Net Pay vs Non Net)")
        fig_phie = px.histogram(
            df, x=phie_col,
            color=net_mask.map({True:"Net Pay", False:"Non Net"}),
            barmode="overlay",
            opacity=0.6,
            histnorm="probability density",
            nbins=30,
            color_discrete_map=colors,
            marginal="rug",
        )
        fig_phie.update_layout(
            xaxis_title="PHIE",
            yaxis_title="Density",
            legend_title_text="Zone",
            plot_bgcolor=plot_bg,
            xaxis=dict(showgrid=True, gridcolor=grid_color),
            yaxis=dict(showgrid=True, gridcolor=grid_color),
            bargap=0.1,
        )
        st.plotly_chart(fig_phie, use_container_width=True)

        # =========================
        # Sw Distribution
        # =========================
        st.markdown("#### Sw Distribution (Net Pay vs Non Net)")
        fig_sw = px.histogram(
            df, x=sw_col,
            color=net_mask.map({True:"Net Pay", False:"Non Net"}),
            barmode="overlay",
            opacity=0.6,
            histnorm="probability density",
            nbins=30,
            color_discrete_map=colors,
            marginal="rug",
        )
        fig_sw.update_layout(
            xaxis_title="Sw",
            yaxis_title="Density",
            legend_title_text="Zone",
            plot_bgcolor=plot_bg,
            xaxis=dict(showgrid=True, gridcolor=grid_color),
            yaxis=dict(showgrid=True, gridcolor=grid_color),
            bargap=0.1,
        )
        st.plotly_chart(fig_sw, use_container_width=True)

        # =========================
        # BVW Distribution
        # =========================
        if bvw_col in df.columns:
            st.markdown("#### BVW Distribution (Net Pay vs Non Net)")
            fig_bvw = px.histogram(
                df, x=bvw_col,
                color=net_mask.map({True:"Net Pay", False:"Non Net"}),
                barmode="overlay",
                opacity=0.6,
                histnorm="probability density",
                nbins=30,
                color_discrete_map=colors,
                marginal="rug",
            )
            fig_bvw.update_layout(
                xaxis_title="BVW",
                yaxis_title="Density",
                legend_title_text="Zone",
                plot_bgcolor=plot_bg,
                xaxis=dict(showgrid=True, gridcolor=grid_color),
                yaxis=dict(showgrid=True, gridcolor=grid_color),
                bargap=0.1,
            )
            st.plotly_chart(fig_bvw, use_container_width=True)

        # =========================
        # PHIE Percentiles Boxplot
        # =========================
        st.markdown("#### PHIE Percentiles Boxplot")
        fig_box = px.box(
            df, y=phie_col,
            color=net_mask.map({True:"Net Pay", False:"Non Net"}),
            points="all",
            color_discrete_map=colors,
            title="PHIE Percentiles (Net Pay vs Non Net)"
        )
        fig_box.update_layout(
            yaxis_title="PHIE",
            plot_bgcolor=plot_bg,
            xaxis=dict(showgrid=True, gridcolor=grid_color),
            yaxis=dict(showgrid=True, gridcolor=grid_color),
        )
        st.plotly_chart(fig_box, use_container_width=True)


    # =========================
    # DISPLAY
    # =========================
    with subtabs[2]:
        bvw_col = st.session_state.get("bvw_col")
        net_flag_exists = "NET_PAY_FLAG" in df.columns if not df.empty else False

        if not bvw_col or not net_flag_exists:
            st.info("Run Calculation first (BVW + Cutoff)")
        else:
            track_map = {
                "Vsh": [vsh_col],
                "PHIE": [phie_col],
                "Sw": [sw_col],
                "BVW": [bvw_col]
            }
            display_plot_res_eval(df, track_map, title="Reservoir Evaluation")

            display_cols = [
                depth_col,
                vsh_col,
                phie_col,
                sw_col,
                bvw_col,
                "NET_PAY_FLAG",
                "NET_RES_FLAG",
                "NET_SAND_FLAG"
            ]

            depth_window_cfg = st.session_state.get("res_eval_depth_window_cfg", {"enabled": False, "top": None, "bottom": None})

            display_reservoir_eval_table(
                df,
                display_cols,
                depth_col=depth_col,
                depth_window_cfg=depth_window_cfg,
                table_height=500
            )

        # ----------------------------
        # Download Section
        # ----------------------------
        with st.expander("Download Data"):
            df_download = df[display_cols].copy()

            # Default filename
            default_filename = "reservoir_evaluation"

            # User can input filename
            filename_input = st.text_input("Filename (without extension)", value=default_filename)

            # File format selection
            file_format = st.radio("Select File Format", ["CSV", "Excel"], horizontal=True)

            # Append proper extension
            file_name = f"{filename_input}.csv" if file_format == "CSV" else f"{filename_input}.xlsx"

            if file_format == "CSV":
                st.download_button(
                    "Download CSV",
                    df_download.to_csv(index=False),
                    file_name=file_name
                )
            else:
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
                    df_download.to_excel(writer, index=False, sheet_name="Reservoir Evaluation")
                st.download_button(
                    "Download Excel",
                    buffer,
                    file_name=file_name
                )

    # =========================
    # SENSITIVITY ANALYSIS
    # =========================
    with subtabs[3]:
        df = get_masked_df()
        bvw_col = st.session_state.get("bvw_col", None)

        if bvw_col is None or "NET_PAY_FLAG" not in df.columns:
            st.info("Run Calculation first (BVW + Cutoff)")
        else:
            phie_range = st.slider("PHIE cutoff range", 0.05, 0.2, (0.08, 0.15))
            sw_range = st.slider("Sw cutoff range", 0.4, 0.8, (0.5, 0.7))

            phie_vals = np.linspace(phie_range[0], phie_range[1], 5)
            sw_vals = np.linspace(sw_range[0], sw_range[1], 5)

            results = []
            for phie_val in phie_vals:
                for sw_val in sw_vals:
                    net_flags_df = calc_net_flags(df, vsh_col, phie_col, sw_col, bvw_col,
                                                vsh_cutoff, phie_val, sw_val, bvw_cutoff)
                    df_flag = df.assign(NET_PAY_FLAG=net_flags_df["NET_PAY_FLAG"])
                    ntg_stats = calc_ntg(df_flag, depth_col)
                    results.append({
                        "PHIE_cut": phie_val,
                        "Sw_cut": sw_val,
                        "Net Pay": ntg_stats["net_thickness"],
                        "NTG": ntg_stats["ntg"]
                    })

            sens_df = pd.DataFrame(results)
            st.dataframe(sens_df)