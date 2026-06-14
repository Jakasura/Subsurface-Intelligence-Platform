# modules/data_table.py

import streamlit as st
import pandas as pd
import io

from utils.state_manager import (
    get_masked_df,
    get_meta,
    get_registry,
    apply_masks, 
    add_depth_mask,
    get_state, 
    remove_mask,
    get_df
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

# internal helper (tidak mengganggu API lama)
def _normalize_curves(curves):
    """
    Backward-safe normalization:
    - None → ALL curves
    - list → dict
    - dict → unchanged
    """
    if curves is None:
        return None  # ALL curves

    if isinstance(curves, list):
        return {c: True for c in curves}

    if isinstance(curves, dict):
        return curves

    return None

def filter_masks_by_selected_curves(masks, selected_curves):
    if not selected_curves:
        return masks

    selected_set = set(selected_curves)
    filtered = []

    for m in masks:
        curves = m.get("curves")

        # ALL CURVES mask → selalu tampil
        if curves is None:
            filtered.append(m)
            continue

        if not isinstance(curves, dict):
            continue

        mask_curves = {c for c, v in curves.items() if v}

        # tampilkan kalau overlap
        if mask_curves.intersection(selected_set):
            filtered.append(m)

    return filtered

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
    # df_display = df.copy()
    df_display = get_masked_df()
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
        groups.get("conditioning", []) +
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
    # DELETE CURVES (NEW FEATURE)
    # =====================================================
    st.markdown("### 🗑️ Manage Curves")

    delete_candidates = [
        c for c in df_display.columns
        if c != depth_col
    ]

    selected_delete = st.multiselect(
        "Select curves to delete from state:",
        options=delete_candidates,
        key="delete_curves_select"
    )

    c1, c2 = st.columns(2)

    with c1:
        confirm_delete = st.checkbox("I understand this will permanently remove selected curves")

    with c2:
        delete_clicked = st.button(
            "Delete Selected Curves",
            type="primary",
            use_container_width=True
        )

    if delete_clicked:

        if not selected_delete:
            st.warning("No curves selected")
        elif not confirm_delete:
            st.warning("Please confirm deletion")
        else:
            from utils.state_manager import delete_columns, set_df, get_df
            delete_columns(selected_delete)
            updated_df = get_df(copy=False)
            set_df(updated_df)
            st.success(f"Deleted {len(selected_delete)} curves")
            st.rerun()

    # =====================================================
    # 🧹 MASKING SYSTEM
    # =====================================================
    with st.expander("🧹 MASKING SYSTEM"):
        st.markdown("### 🧹 Depth Masking (QC Tool)")
        if has_depth:

            c1, c2 = st.columns(2)

            with c1:
                mask_start = st.number_input("Start Depth")

            with c2:
                mask_end = st.number_input("End Depth")

            mask_curves = st.multiselect(
                "Curves (empty = all)",
                options=cols_to_show
            )

            if st.button("Add Mask", type="primary"):

                mask_id = add_depth_mask(
                    mask_start,
                    mask_end,
                    curves=mask_curves if mask_curves else None
                )

                st.session_state["mask_created_msg"] = mask_id
                st.rerun()
        if "mask_created_msg" in st.session_state:
            st.success(f"Mask created successfully: {st.session_state.pop('mask_created_msg')}")

        st.markdown("### ♻️ Restore Mask")
        state = get_state()
        masks = state.get("data_masks", {}).get("depth", [])

        # =====================================================
        # CURVE CONTEXT (IMPORTANT)
        # =====================================================
        selected_curves_context = cols_to_show  # curve yang user pilih di atas

        filtered_masks = filter_masks_by_selected_curves(
            masks,
            selected_curves_context
        )

        if filtered_masks:

            mask_map = {}

            for m in filtered_masks:
                curves = _normalize_curves(m.get("curves"))

                if curves is None:
                    curve_text = "ALL"
                elif isinstance(curves, dict):
                    curve_text = ",".join([c for c, v in curves.items() if v][:2])
                else:
                    curve_text = "?"

                label = f"[{m['start']:.1f}-{m['end']:.1f}] {curve_text}"
                mask_map[label] = m

            if not mask_map:
                st.info("No valid masks to display.")
                return

            selected_mask_label = st.selectbox(
                "Select mask",
                list(mask_map.keys()),
                index=0
            )

            selected_mask = mask_map.get(selected_mask_label)

            if selected_mask is None:
                st.warning("Mask selection invalid.")
                return

            curves = _normalize_curves(selected_mask.get("curves"))

            if curves is None:
                st.info("This mask applies to ALL curves (cannot partially restore)")
            else:
                curve_list = list(curves.keys()) if curves else []

                selected_curves_to_restore = st.multiselect(
                    "Select curves to restore",
                    curve_list
                )

                if st.button("Restore Selected Curves", type="primary"):

                    curves = _normalize_curves(selected_mask.get("curves"))

                    if isinstance(curves, dict):

                        if not selected_curves_to_restore:
                            st.warning("No curves selected to restore")
                            return

                        for c in selected_curves_to_restore:
                            if c in curves:
                                curves[c] = False

                        selected_mask["curves"] = curves

                        # simpan state dulu (penting kalau state manager kamu mutable)
                        st.session_state["data_masks"] = state.get("data_masks", {})

                        # flag success
                        st.session_state["restore_success"] = True

                        st.rerun()
        if st.session_state.pop("restore_success", False):
            st.success("Mask restored successfully")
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
        for i, col in enumerate(cols_to_show):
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
                        key=f"filter_Data_{col}_{i}"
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
    df_display = df_display.loc[:, ~df_display.columns.duplicated()]
    st.dataframe(df_display, use_container_width=True, height=500)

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