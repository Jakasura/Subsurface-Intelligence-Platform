# modules/render_crossplot.py

from modules.crossplot.crossplot_engine import create_crossplot, create_3d_crossplot, create_histogram
    
from modules.crossplot.crossplot_helpers import apply_log_grid
from utils.render_cards import render_cards
import streamlit as st
import pandas as pd

from utils.state_manager import get_grouped_curve_options_crossplot, has_las_data, get_masked_df

# ==============================
# Custom Utilities
# ==============================
from .nd_crossplot import (
    add_nd_template,
    build_axis_label,
    normalize_neutron_values,
    _get_curve_unit
)
from .picket_plot import create_picket_plot
from .lambda_mu_rho_crossplot import lambda_mu_rho_crossplot
from .ai_vpvs_crossplot import ai_vpvs_crossplot

def safe_selectbox(label, options, valid_columns, default=None, key=None):

    # force update session state jika default berubah
    if default in options:
        if key not in st.session_state or st.session_state[key] not in valid_columns:
            st.session_state[key] = default

    value = st.selectbox(label, options, key=key)

    if value not in valid_columns:
        return None

    return value

def _init_3d_state(df):
    cols = df.columns.tolist()

    if "3d_x" not in st.session_state:
        st.session_state["3d_x"] = cols[0] if cols else None
    if "3d_y" not in st.session_state:
        st.session_state["3d_y"] = cols[1] if len(cols) > 1 else cols[0]
    if "3d_z" not in st.session_state:
        st.session_state["3d_z"] = cols[2] if len(cols) > 2 else cols[0]
    if "3d_color" not in st.session_state:
        st.session_state["3d_color"] = "None"
    if "3d_colormap" not in st.session_state:
        st.session_state["3d_colormap"] = "Viridis"

# ======================================================
# STATE KEYS
# ======================================================
def _state(key, default=None):
    if key not in st.session_state:
        st.session_state[key] = default
    return st.session_state[key]


# ==============================
# MAIN FUNCTION (TAB ENTRY POINT)
# ==============================
def render_crossplot_tab():

    df = get_masked_df () if has_las_data() else pd.DataFrame()

    if df is None or df.empty:
        st.markdown("""
        **Welcome to the Crossplot Analysis panel!**
        
        - Create scatter plots
        - Regression & trendline
        - Pickett & ND analysis
        """)
        st.info("⬅️ Please upload LAS file to activate Crossplot.")
        return

    subtab_2d, subtab_3d = st.tabs(["2D Crossplot", "3D Crossplot"])

    # ======================================================
    # 2D CROSSPLOT
    # ======================================================
    with subtab_2d:
        col1, col2 = st.columns([1.3, 3])

        with col1:
            st.subheader("Crossplot Templates")

            template = st.selectbox(
                "Select Template",
                ["Custom", "Neutron–Density", "Pickett Plot", "Lambda-Rho vs Mu-Rho", "AI vs Vp/Vs"],
            )

            # =====================================
            # TEMPLATE CHANGE DETECTION
            # =====================================
            if "crossplot_template_prev" not in st.session_state:
                st.session_state["crossplot_template_prev"] = template

            template_changed = (
                st.session_state["crossplot_template_prev"] != template
            )

            st.session_state["crossplot_template_prev"] = template

            options, valid_columns = get_grouped_curve_options_crossplot()
            columns = df.columns.tolist()
            x_col, y_col = None, None
            x_scale, y_scale = "linear", "linear"

            # ================= TEMPLATE AUTO PICK =================
            if template == "Neutron–Density":
                x_col = next((c for c in columns if "NPHI" in c.upper()), None)
                y_col = next((c for c in columns if "RHOB" in c.upper()), None)

            # elif template == "Pickett Plot":
            #     x_col = next((c for c in columns if "PHI" in c.upper()), None)
            #     y_col = next((c for c in columns if "RT" in c.upper()), None)
            #     

            elif template == "Pickett Plot":
                x_col = next((c for c in columns if "RT" in c.upper()), None)
                y_col = next((c for c in columns if "PHI" in c.upper()), None)
                x_scale, y_scale = "log", "log"

            elif template == "Lambda-Rho vs Mu-Rho":

                if "MU_RHO" in columns and "LAMBDA_RHO" in columns:
                    x_col = "MU_RHO"
                    y_col = "LAMBDA_RHO"

            elif template == "AI vs Vp/Vs":

                if "VPVS" in columns and "AI" in columns:
                    x_col = "VPVS"
                    y_col = "AI"

            # ================= AXIS =================
            st.markdown("### Axis Selection")

            # ================= TEMPLATE DEFAULT =================

            default_x = x_col if x_col in columns else None
            default_y = y_col if y_col in columns else None

            # =====================================
            # RESET AXIS WHEN TEMPLATE CHANGES
            # =====================================
            if template_changed:

                if default_x:
                    st.session_state["crossplot_x"] = default_x

                if default_y:
                    st.session_state["crossplot_y"] = default_y

            # ================= AXIS =================

            x_axis = safe_selectbox(
                "X-Axis",
                options,
                columns,
                default=default_x,
                key="crossplot_x"
            )

            y_axis = safe_selectbox(
                "Y-Axis",
                options,
                columns,
                default=default_y,
                key="crossplot_y"
            )
                
            # color_by = st.selectbox("Color By", ["None"] + options, key="color_by")
            # colormap_2d = "Viridis"
            # if color_by != "None":
            #     colormap_2d = st.selectbox(
            #         "Colormap",
            #         [
            #             "Viridis",
            #             "Plasma",
            #             "Cividis",
            #             "Turbo",
            #             "Jet",
            #             "Rainbow",
            #             "Inferno",
            #             "Magma"
            #         ],
            #         key="crossplot_colormap"
            #     )

            color_by = st.selectbox("Color By", ["None"] + options, key="color_by")
            colormap_2d = "Viridis"
            color_range_2d = None

            if color_by != "None":
                colormap_2d = st.selectbox(
                    "Colormap",
                    [
                        "Viridis",
                        "Plasma",
                        "Cividis",
                        "Turbo",
                        "Jet",
                        "Rainbow",
                        "Inferno",
                        "Magma"
                    ],
                    key="crossplot_colormap"
                )

                with st.expander("🎨 Color Range"):
                    c1, c2 = st.columns(2)
                    with c1:
                        color_min = st.number_input(
                            "Color Min",
                            value=float(df[color_by].min())
                        )
                    with c2:
                        color_max = st.number_input(
                            "Color Max",
                            value=float(df[color_by].max())
                        )

                    color_range_2d = (color_min, color_max)

            # ================= GRID SETTINGS =================
            # with st.expander("🧮 Grid Settings"):
            #     grid_x = st.selectbox("X Scale", ["Linear", "Log"], index=0 if x_scale=="linear" else 1)
            #     grid_y = st.selectbox("Y Scale", ["Linear", "Log"], index=0 if y_scale=="linear" else 1)
            #     show_grid = st.checkbox("Show Grid", value=True)

            # x_scale = grid_x.lower()
            # y_scale = grid_y.lower()

            # ================= GRID SETTINGS =================
            show_grid = True

            if template == "Custom":

                with st.expander("🧮 Grid Settings"):

                    grid_x = st.selectbox(
                        "X Scale",
                        ["Linear", "Log"],
                        index=0 if x_scale == "linear" else 1
                    )

                    grid_y = st.selectbox(
                        "Y Scale",
                        ["Linear", "Log"],
                        index=0 if y_scale == "linear" else 1
                    )

                    show_grid = st.checkbox(
                        "Show Grid",
                        value=True
                    )

                x_scale = grid_x.lower()
                y_scale = grid_y.lower()

            # ================= AXIS RANGE =================
            with st.expander("📏 Axis Range"):

                def safe_min(s, scale):
                    v = float(pd.Series(s).dropna().min())
                    return max(v, 1e-6) if scale == "log" else v

                def safe_max(s):
                    return float(pd.Series(s).dropna().max())

                valid_axes = True

                # =========================================
                # VALIDATION
                # =========================================
                if x_axis is None or x_axis not in df.columns:
                    st.warning("Please select a valid X Axis log")
                    valid_axes = False

                if y_axis is None or y_axis not in df.columns:
                    st.warning("Please select a valid Y Axis log")
                    valid_axes = False

                # =========================================
                # AXIS RANGE LOGIC
                # =========================================
                if valid_axes:

                    # -------------------------------------
                    # DEFAULT SERIES
                    # -------------------------------------
                    x_series_for_range = df[x_axis]
                    y_series_for_range = df[y_axis]

                    # =====================================
                    # ND TEMPLATE SPECIAL HANDLING
                    # =====================================
                    if template == "Neutron–Density":

                        neutron_unit = _get_curve_unit(x_axis)

                        normalized_x, was_normalized, reason = (
                            normalize_neutron_values(
                                df[x_axis],
                                neutron_unit
                            )
                        )

                        # use normalized values ONLY for axis
                        x_series_for_range = pd.Series(
                            normalized_x,
                            index=df.index
                        )

                    # =====================================
                    # X RANGE
                    # =====================================
                    x_min = st.number_input(
                        "X Min",
                        value=safe_min(
                            x_series_for_range,
                            x_scale
                        )
                    )

                    x_max = st.number_input(
                        "X Max",
                        value=safe_max(
                            x_series_for_range
                        )
                    )

                    # =====================================
                    # Y RANGE
                    # =====================================
                    y_min = st.number_input(
                        "Y Min",
                        value=safe_min(
                            y_series_for_range,
                            y_scale
                        )
                    )

                    y_max = st.number_input(
                        "Y Max",
                        value=safe_max(
                            y_series_for_range
                        )
                    )

                    # =====================================
                    # FINAL RANGES
                    # =====================================
                    x_range = (x_min, x_max)
                    y_range = (y_min, y_max)

                else:
                    # fallback biar variabel tetap ada
                    x_range = None
                    y_range = None

            # ================= REGRESSION =================
            use_regression = False
            regression_type = "Linear"
            poly_order = 2

            if template == "Custom":

                st.markdown("### Regression")

                use_regression = st.checkbox(
                    "Enable Regression",
                    value=False
                )

                if use_regression:

                    regression_type = st.selectbox(
                        "Type",
                        [
                            "Linear",
                            "Log-Log",
                            "Log-Linear",
                            "Power Law",
                            "Polynomial"
                        ],
                    )

                    if regression_type == "Polynomial":

                        poly_order = st.slider(
                            "Order",
                            2,
                            10,
                            2
                        )
        def is_valid_curve(col):
            return col in df.columns

        # ======================================================
        # PLOT AREA
        # ======================================================
        with col2:
            if valid_axes:
                # ================= PICKETT =================
                if template == "Pickett Plot":

                    st.markdown("### Pickett Parameters")

                    rw = st.number_input("Rw", value=0.05)
                    m = st.number_input("m", value=2.0)
                    n = st.number_input("n", value=2.0)

                    sw_lines = st.multiselect(
                        "Sw lines",
                        [1.0,0.9,0.8,0.7,0.6,0.5],
                        default=[1.0,0.8,0.6]
                    )

                    fig = create_picket_plot(
                        df=df,
                        config=st.session_state.get("config"),
                        porosity_col=y_axis,
                        rt_col=x_axis,
                        rw=rw,
                        m=m,
                        n=n,
                        sw_lines=sw_lines,
                        color_by=None if color_by == "None" else color_by,
                        colormap=colormap_2d,
                        color_range=color_range_2d,
                        x_range=x_range,
                        y_range=y_range,
                    )


                # ================= AI VS VPVS =================
                elif template == "AI vs Vp/Vs":

                    if not all(c in df.columns for c in ["AI","VPVS"]):
                        st.warning("AI or VPVS not found. Please calculate in FRM tab or load from LAS.")
                        st.stop()

                    fig = ai_vpvs_crossplot(
                        df=df,
                        config=st.session_state.get("config"),
                        ai_col="AI",
                        vpvs_col="VPVS",
                        color_by=None if color_by == "None" else color_by,
                        colormap=colormap_2d,
                        color_range=color_range_2d,
                        x_range=x_range,
                        y_range=y_range,
                        show_grid=show_grid,
                        regression=use_regression,
                        regression_type=regression_type,
                        poly_order=poly_order,
                    )

                # ================= LAMBDA MU RHO =================
                elif template == "Lambda-Rho vs Mu-Rho":

                    if not all(c in df.columns for c in ["MU_RHO","LAMBDA_RHO"]):
                        st.warning("MU_RHO or LAMBDA_RHO not found. Please calculate in FRM tab or load from LAS.")
                        st.stop()

                    fig = lambda_mu_rho_crossplot(
                        df=df,
                        config=st.session_state.get("config"),
                        mu_rho_col="MU_RHO",
                        lambda_rho_col="LAMBDA_RHO",
                        color_by=None if color_by == "None" else color_by,
                        colormap=colormap_2d,
                        color_range=color_range_2d,
                        x_range=x_range,
                        y_range=y_range,
                        show_grid=show_grid,
                        regression=use_regression,
                        regression_type=regression_type,
                        poly_order=poly_order,
                    )

                # ================= DEFAULT =================
                else:
                    df_plot = df.copy()

                    # =========================================
                    # CREATE CROSSPLOT
                    # =========================================
                    plot_title = (
                        "Neutron Density Crossplot"
                        if template == "Neutron–Density"
                        else "Crossplot Analysis"
                    )

                    fig = create_crossplot(
                        df=df_plot,
                        x=x_axis,
                        y=y_axis,
                        title=plot_title,
                        color=None if color_by == "None" else color_by,
                        colormap=colormap_2d,
                        color_range=color_range_2d,
                        config=st.session_state.get("config"),
                        x_scale=x_scale,
                        y_scale=y_scale,
                        x_range=x_range,
                        y_range=y_range,
                        regression=use_regression,
                        regression_type=regression_type,
                        poly_order=poly_order,
                    )

                    fig = apply_log_grid(
                        fig,
                        x_log=(x_scale == "log"),
                        y_log=(y_scale == "log")
                    )
                    # =========================================
                    # ND TEMPLATE
                    # =========================================
                    if template == "Neutron–Density":

                        fig = add_nd_template(
                            fig,
                            neutron_curve=x_axis,
                            neutron_data=df[x_axis],
                            show_warning=True
                        )

                        if y_range is not None:

                            fig.update_yaxes(
                                range=[y_range[1], y_range[0]]
                            )

                        else:

                            fig.update_yaxes(
                                autorange="reversed"
                            )

                    if template == "Neutron–Density":

                        x_data = pd.to_numeric(
                            df[x_axis],
                            errors="coerce"
                        )

                        x_data = x_data.dropna()

                        if len(x_data):

                            xmin = float(x_data.min())
                            xmax = float(x_data.max())

                            pad = (xmax - xmin) * 0.05

                            fig.update_xaxes(
                                range=[
                                    xmin - pad,
                                    xmax + pad
                                ]
                            )
                        fig.update_xaxes(
                            title=build_axis_label(x_axis)
                        )

                        fig.update_yaxes(
                            title=build_axis_label(y_axis)
                        )

                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Waiting for valid axis selection...")
        st.divider()

        # ======================================================
        # HISTOGRAM ANALYSIS PRO
        # ======================================================
        st.markdown("### Histogram Analysis")

        hist_col = st.selectbox(
            "Curve",
            columns,
            key="hist"
        )

        col1, col2, col3, col4, col5, col6 = st.columns(6)
        with col1:

            bin_method = st.selectbox(
                "Bin Method",
                ["Auto", "Manual"]
            )

        with col2:
            bins = st.slider(
                "Bins",
                10,
                200,
                50,
                disabled=(bin_method == "Auto")
            )

        with col3:
            hist_mode = st.selectbox(
                "Mode",
                ["Count", "Percent", "Density", "Probability"],
                index=0
            )

        with col4:
            show_kde = st.checkbox("Show KDE", True)

        with col5:

            show_cdf = st.checkbox(
                "Show CDF",
                False
            )

        with col6:

            log_x = st.checkbox(
                "Log X",
                False
            )

        unit = _get_curve_unit(hist_col)

        fig_hist, stats = create_histogram(
            df=df,
            col=hist_col,
            unit=unit,
            bins=bins,
            bin_method=bin_method,
            hist_mode=hist_mode,
            show_kde=show_kde,
            show_cdf=show_cdf,
            log_x=log_x,
        )

        st.plotly_chart(
            fig_hist,
            use_container_width=True
        )

        if stats:

            histogram_metrics = {

                "Samples":
                    f"{stats['Count']:,}",

                "Mean":
                    f"{stats['Mean']:.3f}",

                "Median":
                    f"{stats['Median']:.3f}",

                "Std Dev":
                    f"{stats['Std']:.3f}",

                "Skewness":
                    f"{stats['Skewness']:.2f}",

                "Outliers":
                    f"{stats['OutlierPct']:.1f}%",

                "CV %":
                    f"{stats['CV']:.1f}",
            }

            render_cards(
                histogram_metrics,
                cols_per_row=4
            )

            st.info(
                f"""
        Distribution: {stats['Distribution']}

        Kurtosis: {stats['Kurtosis']:.2f}

        Outliers: {stats['Outliers']} samples
        ({stats['OutlierPct']:.2f}%)
        """
            )

        with st.expander("Detailed Statistics"):

            stats_df = pd.DataFrame(
                {
                    "Value": list(stats.values())
                },
                index=list(stats.keys())
            )

            st.dataframe(
                stats_df,
                use_container_width=True,
            )

    # ======================================================
    # 3D CROSSPLOT
    # ======================================================
    with subtab_3d:

        if not df.empty:
            _init_3d_state(df)

        df3d = df.copy()
        cols = df3d.columns.tolist()

        # =========================
        # BASIC CONTROLS
        # =========================
        c1, c2, c3 = st.columns(3)
        with c1:
            x = st.selectbox("X", cols, key="3d_x")
        with c2:
            y = st.selectbox("Y", cols, key="3d_y")
        with c3:
            z = st.selectbox("Z", cols, key="3d_z")

        c1, c2 = st.columns(2)
        with c1:
            color = st.selectbox("Color", ["None"] + cols, key="3d_color")
        with c2:
            colormap = st.selectbox(
                "Colormap",
                ["Viridis", "Plasma", "Cividis", "Turbo", "Jet", "Rainbow"],
                key="3d_colormap"
            )

        # =========================
        # 🔥 EXPANDER SETTINGS
        # =========================
        with st.expander("⚙️ Advanced Settings", expanded=False):

            # -------------------------
            # AXIS RANGE
            # -------------------------
            st.markdown("#### Axis Range")

            c1, c2 = st.columns(2)
            with c1:
                x_min = st.number_input("X min", value=float(df3d[x].min()))
                y_min = st.number_input("Y min", value=float(df3d[y].min()))
                z_min = st.number_input("Z min", value=float(df3d[z].min()))
            with c2:
                x_max = st.number_input("X max", value=float(df3d[x].max()))
                y_max = st.number_input("Y max", value=float(df3d[y].max()))
                z_max = st.number_input("Z max", value=float(df3d[z].max()))

            # -------------------------
            # COLOR RANGE
            # -------------------------
            color_range = None
            if color != "None":
                st.markdown("#### Color Range")

                c1, c2 = st.columns(2)
                with c1:
                    cmin = st.number_input("Color min", value=float(df3d[color].min()))
                with c2:
                    cmax = st.number_input("Color max", value=float(df3d[color].max()))

                color_range = (cmin, cmax)
            else:
                color_range = None

        # =========================
        # DEFAULT FALLBACK (kalau expander belum kebuka)
        # =========================
        if "x_min" not in locals():
            x_min, x_max = df3d[x].min(), df3d[x].max()
            y_min, y_max = df3d[y].min(), df3d[y].max()
            z_min, z_max = df3d[z].min(), df3d[z].max()
            color_range = None

        # =========================
        # PLOT
        # =========================
        fig = create_3d_crossplot(
            df=df3d,
            x=x,
            y=y,
            z=z,
            config=st.session_state.get("config"),
            color=None if color == "None" else color,
            colormap=colormap,
            x_range=[x_min, x_max],
            y_range=[y_min, y_max],
            z_range=[z_min, z_max],
            color_range=color_range
        )

        x_unit = _get_curve_unit(x)
        y_unit = _get_curve_unit(y)
        z_unit = _get_curve_unit(z)

        x_title = f"{x} ({x_unit})" if x_unit else x
        y_title = f"{y} ({y_unit})" if y_unit else y
        z_title = f"{z} ({z_unit})" if z_unit else z

        fig.update_layout(
            scene=dict(
                xaxis_title=x_title,
                yaxis_title=y_title,
                zaxis_title=z_title,
            )
        )

        st.plotly_chart(fig, use_container_width=True)