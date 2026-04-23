# modules/data_table.py

import streamlit as st
import pandas as pd
import io

from utils.state_manager import (
    get_meta,
    get_registry
)

def _detect_depth_column(df):
    """
    Detect depth column safely.
    Priority:
    1. state manager depth_column
    2. common LAS depth names
    3. numeric column with monotonic increase
    """

    depth_col = get_meta("depth_column", None)

    if depth_col in df.columns:
        return depth_col

    common_depth_names = [
        "DEPT",
        "DEPTH",
        "MD",
        "TVD",
        "TVDSS",
        "DEP",
        "HD",
        "HOLEDEPTH"
    ]

    for col in common_depth_names:
        if col in df.columns:
            return col

    # fallback heuristic → numeric monotonic column
    numeric_cols = df.select_dtypes(include="number")

    for col in numeric_cols.columns:

        series = numeric_cols[col].dropna()

        if len(series) > 10:

            if series.is_monotonic_increasing:
                return col

    return None

def render_data_table(df):
    """
    Enhanced Data Table Viewer

    Existing features preserved:
    - merge calculated curves from session_state
    - preserve df_full columns
    - column selector
    - numeric & categorical filters
    - statistical summary

    New features:
    1. Depth filter
    2. Export filtered table
    3. Quick plot
    4. NaN summary
    5. Column grouping
    """

    # =====================================================
    # Merge calculated columns (existing behavior preserved)
    # =====================================================
    df_display = df.copy()

    calc_columns = {
        'df_vsh': 'VSH',
        'df_poro': 'Porosity',
        'df_sw': 'Sw',
        'Perm': 'Perm'
    }

    for key, col_name in calc_columns.items():
        if key in st.session_state:
            df_display[col_name] = st.session_state[key]

    # preserve additional calculated columns
    if 'df_full' in st.session_state:
        for col in st.session_state['df_full'].columns:
            if col not in df_display.columns:
                df_display[col] = st.session_state['df_full'][col]

    # =====================================================
    # Column grouping from state manager
    # =====================================================
    registry = get_registry()
    groups = registry.get("column_groups", {})

    raw_cols = groups.get("uploaded", [])

    calc_cols = (
        groups.get("petrophysics", []) +
        groups.get("rock_physics", []) +
        groups.get("geomechanics", []) +
        groups.get("other", [])
    )
    st.markdown("### Column Group")
    col_group = st.radio(
        "Column group",
        ["All", "Raw", "Calculated"],
        horizontal=True,
        label_visibility="collapsed"
    )

    if col_group == "Raw":
        options = [c for c in raw_cols if c in df_display.columns]
    elif col_group == "Calculated":
        options = [c for c in calc_cols if c in df_display.columns]
    else:
        options = df_display.columns.tolist()

    # =====================================================
    # Column selector (existing feature)
    # =====================================================
    cols_to_show = st.multiselect(
        "Select Curves to Display:",
        options=options,
        default=options
    )

    if not cols_to_show:
            st.warning("Please select at least one column.")
            return

    # =====================================================
    # Depth detection (ROBUST)
    # =====================================================
    depth_col = _detect_depth_column(df_display)

    has_depth = depth_col is not None


    # =====================================================
    # Depth filter
    # =====================================================
    if has_depth:

        with st.expander("Depth Filter", expanded=False):

            min_depth = float(df_display[depth_col].min())
            max_depth = float(df_display[depth_col].max())

            depth_range = st.slider(
                f"Depth Range ({depth_col})",
                min_depth,
                max_depth,
                (min_depth, max_depth),
                step=0.1
            )

            depth_mask = df_display[depth_col].between(
                depth_range[0],
                depth_range[1]
            )

            df_display = df_display.loc[depth_mask]

    # =====================================================
    # Column filters (existing feature preserved)
    # =====================================================
    with st.expander("Filter Data"):
        filter_mask = pd.Series(True, index=df_display.index)
        for col in cols_to_show:
            if pd.api.types.is_numeric_dtype(df_display[col]):

                min_val = float(df_display[col].min())
                max_val = float(df_display[col].max())

                if min_val == max_val:
                    _ = st.number_input(
                        f"{col} (constant value)",
                        value=min_val,
                        key=f"filter_{col}"
                    )

                else:
                    val_range = st.slider(
                        f"Filter {col}",
                        min_val,
                        max_val,
                        (min_val, max_val),
                        key=f"filter_{col}"
                    )

                    mask = (
                        df_display[col].between(
                            val_range[0],
                            val_range[1]
                        )
                        | df_display[col].isna()
                    )

                    filter_mask &= mask

            elif pd.api.types.is_object_dtype(df_display[col]):
                unique_vals = (
                    df_display[col]
                    .dropna()
                    .unique()
                    .tolist()
                )

                selected_vals = st.multiselect(
                    f"Filter {col}",
                    options=unique_vals,
                    default=unique_vals,
                    key=f"filter_{col}"
                )

                mask = (
                    df_display[col].isin(selected_vals)
                    | df_display[col].isna()
                )

                filter_mask &= mask

        cols_for_view = cols_to_show.copy()
        if has_depth and depth_col not in cols_for_view:
            cols_for_view = [depth_col] + cols_for_view

        df_display = df_display.loc[
            filter_mask,
            cols_for_view
        ]

    # =====================================================
    # Data quality summary (NEW)
    # =====================================================
    with st.expander("Data Quality (NaN Summary)"):

        nan_summary = (
            df_display.isna()
            .sum()
            .to_frame("NaN count")
            .assign(
                percent=lambda x:
                100 * x["NaN count"] / len(df_display)
            )
            .sort_values("percent", ascending=False)
        )

        st.dataframe(
            nan_summary,
            use_container_width=True
        )

    # =====================================================
    # Quick plot
    # =====================================================
    with st.expander("Quick Plot"):
        if has_depth:
            plot_cols = [
                c for c in cols_to_show
                if c != depth_col
            ]

            if not plot_cols:
                st.info("No plottable curves available.")
            else:
                curve = st.selectbox(
                    "Select curve",
                    plot_cols
                )

                plot_df = df_display[
                    [depth_col, curve]
                ].dropna()

                if not plot_df.empty:
                    st.line_chart(
                        plot_df.set_index(depth_col)
                    )

                else:
                    st.warning(
                        "No valid data for selected curve."
                    )

        else:
            if len(cols_to_show) >= 2:
                x_col = st.selectbox(
                    "X axis",
                    cols_to_show
                )

                y_col = st.selectbox(
                    "Y axis",
                    cols_to_show
                )

                plot_df = df_display[
                    [x_col, y_col]
                ].dropna()

                if not plot_df.empty:
                    st.line_chart(
                        plot_df.set_index(x_col)
                    )
                else:
                    st.warning(
                        "No valid data for selected columns."
                    )
            else:
                st.info(
                    "Need at least 2 columns to plot."
                )

    # =====================================================
    # Export filtered data (SAFE + editable filename)
    # =====================================================
    with st.expander("Export Filtered Table"):

        c1, c2 = st.columns([1,1])

        # ---------------------------------
        # File name input
        # ---------------------------------
        default_name = st.session_state.get(
            "filtered_export_filename",
            "filtered_log"
        )

        with c1:
            file_name_input = st.text_input(
                "File name",
                value=default_name,
                help="Extension added automatically",
                key="filtered_export_filename"
            )

        # ---------------------------------
        # Prepare button
        # ---------------------------------
        with c2:
            prepare_clicked = st.button(
                "Prepare",
                key="prepare_export",
                use_container_width=True
            )

        # ---------------------------------
        # Prepare file
        # ---------------------------------
        if prepare_clicked:

            st.session_state["csv_export"] = (
                df_display
                .to_csv(index=False)
                .encode("utf-8")
            )

            st.session_state["csv_name"] = (
                file_name_input + ".csv"
            )

            buffer = io.BytesIO()

            df_display.to_excel(
                buffer,
                index=False
            )

            st.session_state["excel_export"] = buffer.getvalue()

            st.session_state["excel_name"] = (
                file_name_input + ".xlsx"
            )

            st.success("File ready")


        # ---------------------------------
        # Download buttons (horizontal)
        # ---------------------------------
        if "csv_export" in st.session_state:

            d1, d2 = st.columns(2)

            with d1:
                st.download_button(
                    "Download CSV",
                    st.session_state["csv_export"],
                    file_name=st.session_state.get(
                        "csv_name",
                        "filtered_log.csv"
                    ),
                    mime="text/csv",
                    use_container_width=True,
                    key="download_csv"
                )

            with d2:
                st.download_button(
                    "Download Excel",
                    st.session_state["excel_export"],
                    file_name=st.session_state.get(
                        "excel_name",
                        "filtered_log.xlsx"
                    ),
                    use_container_width=True,
                    key="download_excel"
                )

    # =====================================================
    # Send filtered data to Export module
    # =====================================================
    st.markdown("""
    <style>

    /* PRIMARY BUTTON GRADIENT */
    div[data-testid="stButton"] button[kind="primary"] {
        background: linear-gradient(135deg, #0ea5e9, #6366f1) !important;
        color: white !important;
        border: none !important;
    }

    /* hover effect */
    div[data-testid="stButton"] button[kind="primary"]:hover {
        background: linear-gradient(135deg, #22d3ee, #a855f7) !important;
    }

    </style>
    """, unsafe_allow_html=True)

    st.markdown("### Export Filtered Data")
    if st.button(
        "Send to Export Tab",
        use_container_width=True,
        type="primary"
    ):

        st.session_state["export_df"] = df_display.copy()
        st.success(
            f"{len(df_display)} rows sent to Export tab"
        )

    if "export_df" in st.session_state:
        st.caption(
            f"Export buffer contains "
            f"{len(st.session_state['export_df'])} rows"
        )

    # =====================================================
    # Display dataframe (existing)
    # =====================================================
    st.dataframe(
        df_display,
        use_container_width=True,
        height=500
    )

    # =====================================================
    # Statistics summary (existing)
    # =====================================================
    st.markdown(
        '<h3 class="section-title">'
        'Statistical Summary'
        '</h3>',
        unsafe_allow_html=True
    )

    from utils.state_manager import _get_state

    state = _get_state()
    unit_map = state["meta"].get("curve_unit_map", {})

    st.markdown(
        """
        <hr style="
        border:1px solid #22d3ee;
        margin:2px 0;">
        """,
        unsafe_allow_html=True
    )

    summary = df_display.describe().T

    # Tambahkan kolom Unit
    def get_unit_safe(col):
        return (
            unit_map.get(col)
            or unit_map.get(col.upper())
            or unit_map.get(col.replace("DEPTH", "DEPT"))
            or "-"
        )

    summary["Unit"] = summary.index.map(get_unit_safe)
    # summary["Unit"] = summary.index.map(lambda c: unit_map.get(c, "-"))

    # Optional: pindahkan kolom Unit ke depan
    cols = ["Unit"] + [c for c in summary.columns if c != "Unit"]
    summary = summary[cols]

    st.dataframe(summary, use_container_width=True)