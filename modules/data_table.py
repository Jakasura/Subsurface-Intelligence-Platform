# modules/data_table.py
import streamlit as st
import pandas as pd

def render_data_table(df):
    """
    Render interactive data table for LAS curves and calculated data.
    Ensures full depth display even if some curves have NaN values.
    Preserves all calculated columns stored in session_state.
    """
    # ===============================
    # Merge all calculated columns from session_state
    # ===============================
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

    # Include all additional columns stored in df_full but not in LAS original df
    # (This ensures newly calculated columns like VSH_*, PHI_*, Sw_* etc. are preserved)
    if 'df_full' in st.session_state:
        for col in st.session_state['df_full'].columns:
            if col not in df_display.columns:
                df_display[col] = st.session_state['df_full'][col]

    # ===============================
    # Column selector
    # ===============================
    cols_to_show = st.multiselect(
        "Select Curves to Display:",
        options=df_display.columns.tolist(),
        default=df_display.columns.tolist()
    )

    if not cols_to_show:
        st.warning("Please select at least one column to display.")
        return

    # ===============================
    # Filter data per column
    # ===============================
    with st.expander("Filter data"):
        filter_mask = pd.Series(True, index=df_display.index)

        for col in cols_to_show:
            if pd.api.types.is_numeric_dtype(df_display[col]):
                min_val = float(df_display[col].min())
                max_val = float(df_display[col].max())

                if min_val == max_val:
                    # Jika semua nilai sama, pakai number_input agar tidak error
                    _ = st.number_input(f"{col} (constant value)", value=min_val, key=f"filter_{col}")
                else:
                    val_range = st.slider(
                        f"Filter {col}",
                        min_val,
                        max_val,
                        (min_val, max_val),
                        key=f"filter_{col}"
                    )
                    mask = df_display[col].between(val_range[0], val_range[1]) | df_display[col].isna()
                    filter_mask &= mask

            elif pd.api.types.is_object_dtype(df_display[col]):
                unique_vals = df_display[col].dropna().unique().tolist()
                selected_vals = st.multiselect(
                    f"Filter {col}",
                    options=unique_vals,
                    default=unique_vals,
                    key=f"filter_{col}"
                )
                mask = df_display[col].isin(selected_vals) | df_display[col].isna()
                filter_mask &= mask

        df_display = df_display.loc[filter_mask, cols_to_show]

    # ===============================
    # Show dataframe
    # ===============================
    st.dataframe(df_display, use_container_width=True, height=500)

    # Statistics
    st.markdown('<h3 class="section-title">Statistical Summary</h3>', unsafe_allow_html=True)
    st.markdown("""
    <hr style="border: 1px solid #22d3ee; margin: 2px 0;">
    """, unsafe_allow_html=True)
    st.dataframe(df.describe().T, use_container_width=True)   
