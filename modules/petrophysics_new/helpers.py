import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from utils.plot_petrophysics import create_log_plot
from modules.log_display.ui.depth_window_ui import render_depth_window_ui


def _get_working_df() -> pd.DataFrame:
    df = get_df(copy=True)
    if df is None:
        return pd.DataFrame()
    if isinstance(df, pd.DataFrame):
        return df.copy()
    return pd.DataFrame()


def _deduplicate_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame() if df is None else df
    return df.loc[:, ~df.columns.duplicated()].copy()


def _depth_col(df: pd.DataFrame) -> str:
    depth = get_meta("depth_column", "DEPT")
    if depth in df.columns:
        return depth
    if "DEPT" in df.columns:
        return "DEPT"
    if len(df.columns) > 0:
        return df.columns[0]
    return "DEPT"


def _save_column(col_name: str, values, source: str, overwrite: bool = True) -> tuple[str, pd.DataFrame]:
    """
    Save a single calculated column into centralized state manager.
    Returns:
        actual column name in master dataframe,
        latest dataframe after save
    """
    actual_col = add_column(
        col_name=col_name,
        data=values,
        source=source,
        overwrite=overwrite,
        skip_identical=False,
    )
    df_latest = _get_working_df()
    return actual_col, _deduplicate_df(df_latest)


def _save_dataframe(df: pd.DataFrame, source: str, overwrite: bool = True) -> pd.DataFrame:
    """
    Save/merge dataframe into centralized state manager.
    """
    df = _deduplicate_df(df)
    merge_df(
        df_new=df,
        source=source,
        overwrite=overwrite,
        skip_identical=False,
    )
    df_latest = _get_working_df()
    return _deduplicate_df(df_latest)


def _curve_options(df: pd.DataFrame):
    if df is None or df.empty:
        return []
    return df.columns.tolist()


def _safe_selectbox(label, options, key=None, index=0):
    options = options or []
    if not options:
        st.info(f"No options to select for **{label}**.")
        return None
    index = min(index, len(options) - 1)
    return st.selectbox(label, options, index=index, key=key)


def _filter_cols(df: pd.DataFrame, startswith=None, contains=None):
    cols = _curve_options(df)
    out = cols
    if startswith is not None:
        if isinstance(startswith, str):
            startswith = [startswith]
        out = [c for c in out if any(c.upper().startswith(s.upper()) for s in startswith)]
    if contains is not None:
        if isinstance(contains, str):
            contains = [contains]
        out = [c for c in out if any(s.upper() in c.upper() for s in contains)]
    return out


def _display_table(df: pd.DataFrame, cols):
    if df is None or df.empty:
        st.info("No data available.")
        return
    cols = [c for c in cols if c in df.columns]
    cols = list(dict.fromkeys(cols))
    if not cols:
        st.info("No columns available to display.")
        return
    st.dataframe(df[cols], use_container_width=True)


def _display_table_new(df: pd.DataFrame, cols):
    if df is None or df.empty:
        st.info("No data available.")
        return

    # 🔥 REMOVE DUPLICATE COLUMNS GLOBAL
    df = df.loc[:, ~df.columns.duplicated()].copy()

    # filter kolom valid
    cols = [c for c in cols if c in df.columns]

    # 🔥 REMOVE DUPLICATE DI DISPLAY LIST
    cols = list(dict.fromkeys(cols))

    if not cols:
        st.info("No columns available to display.")
        return

    st.dataframe(df[cols], use_container_width=True)

def _display_plot_backup(df: pd.DataFrame, track_map: dict, title: str):
    if df is None or df.empty:
        st.info("No data available for plotting.")
        return

    clean_track_map = {}
    for track, cols in track_map.items():
        valid_cols = [c for c in cols if c in df.columns]
        if valid_cols:
            clean_track_map[track] = valid_cols

    if not clean_track_map:
        st.info("No valid curves available for plotting.")
        return

    fig = create_log_plot(df, clean_track_map, title=title)
    st.plotly_chart(fig, use_container_width=True)


def _display_plot(df: pd.DataFrame, track_map: dict, title: str):
    if df is None or df.empty:
        st.info("No data available for plotting.")
        return

    # =========================
    # 🔥 FORCE DEPTH AS INDEX
    # =========================
    if "DEPTH" in df.columns:
        df = df.set_index("DEPTH")

    df = df.sort_index()  # penting untuk log continuity

    # =========================
    # CLEAN TRACK MAP
    # =========================
    clean_track_map = {}
    for track, cols in track_map.items():
        valid_cols = [c for c in cols if c in df.columns]
        if valid_cols:
            clean_track_map[track] = valid_cols

    if not clean_track_map:
        st.info("No valid curves available for plotting.")
        return

    # =========================
    # PLOT
    # =========================
    fig = create_log_plot(df, clean_track_map, title=title)

    # =========================
    # 🎨 STYLE
    # =========================
    fig.update_layout(
        paper_bgcolor="#0e1117",
        plot_bgcolor="#393E46",
        title={
            "text": title,
            "x": 0.5,
            "xanchor": "center",
            "yanchor": "top"
        },
        font=dict(color="white")
    )

    # =========================
    # 🔥 FORCE DEPTH AXIS (IMPORTANT)
    # =========================
    fig.update_yaxes(
        autorange="reversed",   # log standard (top shallow → bottom deep)
        title="Depth"
    )

    st.plotly_chart(fig, use_container_width=True)

def _extract_variables(expr):
    return set(re.findall(r"[A-Za-z_]\w*", expr))


def _is_numpy_function_name(name: str) -> bool:
    return name in {
        "np", "log", "log10", "exp", "sqrt", "abs",
        "sin", "cos", "tan", "maximum", "minimum"
    }
