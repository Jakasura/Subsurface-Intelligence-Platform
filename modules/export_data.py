import streamlit as st
import pandas as pd
import lasio
from io import StringIO

def export_csv(df, columns):
    csv = df[columns].to_csv(index=False)
    return csv

def export_las(df, depth_col, columns):
    las = lasio.LASFile()

    # Depth curve
    las.append_curve(
        depth_col,
        df[depth_col].values,
        unit="m",
        descr="Depth"
    )

    # Other curves
    for col in columns:
        if col == depth_col:
            continue
        las.append_curve(
            col,
            df[col].values,
            unit="",
            descr=col
        )

    buffer = StringIO()
    las.write(buffer)
    return buffer.getvalue()

def show_export_ui(df, depth_col):
    st.header("📤 Export Data")

    numeric_cols = df.select_dtypes("number").columns.tolist()

    selected_cols = st.multiselect(
        "Select curves to export",
        numeric_cols,
        default=[
            depth_col,
            "VSH",
            "PHIE",
            "SW",
            "PERM"
        ] if "VSH" in df.columns else numeric_cols[:5]
    )

    st.subheader("📁 Export Format")

    col1, col2 = st.columns(2)

    with col1:
        csv_data = export_csv(df, selected_cols)
        st.download_button(
            label="⬇️ Download CSV",
            data=csv_data,
            file_name="petrophysics_result.csv",
            mime="text/csv"
        )

    with col2:
        las_data = export_las(df, depth_col, selected_cols)
        st.download_button(
            label="⬇️ Download LAS",
            data=las_data,
            file_name="petrophysics_result.las",
            mime="text/plain"
        )
