# modules/trajectory.py

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from io import BytesIO

# ======================================================
# DATA LOADER
# ======================================================
def load_trajectory_data(file_or_df=None):
    if isinstance(file_or_df, pd.DataFrame):
        df = file_or_df.copy()
    elif file_or_df is not None:
        df = pd.read_csv(file_or_df)
    else:
        st.warning("No trajectory data provided.")
        return None

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = ["_".join(map(str, col)).lower() for col in df.columns]
    else:
        df.columns = df.columns.astype(str)

    df.columns = (
        pd.Index(df.columns)
        .str.strip()
        .str.lower()
        .str.replace(" ", "")
        .str.replace("(", "", regex=False)
        .str.replace(")", "", regex=False)
    )

    column_aliases = {
        "mdft": "md",
        "tvdft": "tvd",
        "dispnsft": "y",
        "dispewft": "x",
        "incldega": "inclination",
        "azidega": "azimuth",
    }

    df = df.rename(columns={c: column_aliases[c] for c in df.columns if c in column_aliases})
    return df


# ======================================================
# COLUMN MAPPER
# ======================================================
def trajectory_column_mapper(df):
    st.subheader("🧩 Trajectory Column Mapping")

    cols = df.columns.tolist()
    c1, c2, c3 = st.columns(3)

    with c1:
        md = st.selectbox("Measured Depth (MD)", cols)
        tvd = st.selectbox("True Vertical Depth (TVD)", cols)
    with c2:
        x = st.selectbox("X / Easting", cols)
        y = st.selectbox("Y / Northing", cols)
    with c3:
        inc = st.selectbox("Inclination (optional)", [None] + cols)
        azi = st.selectbox("Azimuth (optional)", [None] + cols)

    mapped = pd.DataFrame({
        "md": df[md],
        "tvd": df[tvd],
        "x": df[x],
        "y": df[y],
    })

    if inc:
        mapped["inclination"] = df[inc]
    if azi:
        mapped["azimuth"] = df[azi]

    for c in df.columns:
        if c not in mapped.columns:
            mapped[c] = df[c]

    return mapped


# ======================================================
# UNIT CONVERSION (SYNC TABLE + STATS)
# ======================================================
def apply_unit_conversion(df, unit):
    df = df.copy()

    if unit == "m":
        factor = 0.3048
        for c in ["md", "tvd", "x", "y"]:
            if c in df.columns:
                df[c] = df[c] * factor
        df.attrs["unit"] = "m"
    else:
        df.attrs["unit"] = "ft"

    return df


# ======================================================
# DLS
# ======================================================
def compute_dogleg_severity(df):
    if not {"md", "inclination", "azimuth"}.issubset(df.columns):
        return None

    inc = np.radians(df["inclination"])
    azi = np.radians(df["azimuth"])
    md = df["md"]

    dls = np.zeros(len(df))
    for i in range(1, len(df)):
        dmd = md.iloc[i] - md.iloc[i - 1]
        if dmd <= 0:
            continue

        dogleg = np.arccos(
            np.cos(inc.iloc[i] - inc.iloc[i - 1])
            - np.sin(inc.iloc[i - 1]) * np.sin(inc.iloc[i])
            * (1 - np.cos(azi.iloc[i] - azi.iloc[i - 1]))
        )
        dls[i] = np.degrees(dogleg) / dmd * 30

    return dls


# ======================================================
# FLEXIBLE 2D VIEWER (USER FRIENDLY)
# ======================================================
def plot_2d_viewer(df, x_col, y_col):
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df[x_col],
            y=df[y_col],
            mode="lines+markers",
            marker=dict(size=4),
        )
    )

    if y_col.lower() == "tvd":
        fig.update_yaxes(autorange="reversed")

    fig.update_layout(
        height=450,
        xaxis_title=x_col.upper(),
        yaxis_title=y_col.upper(),
        margin=dict(l=40, r=20, t=30, b=40),
    )

    return fig


# ======================================================
# STYLE CONTROLS
# ======================================================
def trajectory_style_controls():
    c1, c2, c3 = st.columns(3)
    with c1:
        lw = st.slider("Line Thickness", 1, 10, 4)
        markers = st.checkbox("Show Markers", True)
    with c2:
        arrows = st.checkbox("Show Direction Arrows", False)
        highlight_dls = st.checkbox("Highlight Dogleg Severity", False)
    with c3:
        color = st.color_picker("Trajectory Color", "#1f77b4")

    return dict(line_width=lw, markers=markers, color=color, arrows=arrows, highlight_dls=highlight_dls)


# ======================================================
# MAIN RENDER
# ======================================================
def render_trajectory_tab(df):

    if df is None or df.empty:
        st.warning("No trajectory data available.")
        return

    st.header("🛰 Well Trajectory")

    with st.expander("🧩 Column Mapping", expanded=True):
        df = trajectory_column_mapper(df)

    with st.expander("📐 Additional Configuration", expanded=True):
        unit = st.radio("Unit System", ["ft", "m"], horizontal=True)
        reference = st.selectbox("Reference System", ["Local Grid", "True North", "Magnetic North"])
        df = apply_unit_conversion(df, unit)
        style = trajectory_style_controls()
        
    st.caption(f"📐 All values displayed in **{df.attrs.get('unit','ft').upper()}** | Reference: {reference}")

    

    # =========================
    # 3D TRAJECTORY
    # =========================
    st.subheader("🌐 3D Trajectory")
    fig3d = go.Figure()

    # =========================
    # Line color (DLS highlight)
    # =========================
    color_data = style["color"]
    showscale = False

    if style.get("highlight_dls", False):
        dls = compute_dogleg_severity(df)
        if dls is not None:
            df["dls"] = dls
            color_data = df["dls"]
            showscale = True

    fig3d.add_trace(
        go.Scatter3d(
            x=df["x"],
            y=df["y"],
            z=df["tvd"],
            mode="lines+markers" if style["markers"] else "lines",
            line=dict(
                color=color_data,
                width=style["line_width"],
                colorscale="Turbo" if style["highlight_dls"] else None,
                showscale=showscale
            ),
            marker=dict(size=4),
            name="Trajectory"
        )
    )

    # =========================
    # Direction arrows
    # =========================
    if style.get("arrows", False):
        # Pilih interval agar panah tidak terlalu rapat
        step = max(len(df)//20, 1)

        # Hitung arah vektor
        u = np.gradient(df["x"])
        v = np.gradient(df["y"])
        w = np.gradient(df["tvd"])

        # Pilih subset untuk cones
        fig3d.add_trace(
            go.Cone(
                x=df["x"][::step],
                y=df["y"][::step],
                z=df["tvd"][::step],
                u=u[::step],
                v=v[::step],
                w=w[::step],
                sizemode="absolute",
                sizeref=max(df["md"].max()/50, 1),  # sesuaikan skala
                anchor="tail",
                showscale=False,
                colorscale=[[0, style["color"]],[1, style["color"]]],
                name="Direction"
            )
        )

    # =========================
    # Layout
    # =========================
    fig3d.update_layout(
        scene=dict(
            zaxis=dict(autorange="reversed")
        ),
        height=900,
        margin=dict(l=40, r=20, t=40, b=40)
    )

    st.plotly_chart(fig3d, use_container_width=True)

    
    # =========================
    # 2D VIEWER (CUSTOM PICKER)
    # =========================
    st.subheader("🗺 2D Trajectory Viewer")

    numeric_cols = [c for c in df.columns if np.issubdtype(df[c].dtype, np.number)]

    c1, c2 = st.columns(2)
    with c1:
        x_col = st.selectbox("X Axis", numeric_cols, index=numeric_cols.index("x") if "x" in numeric_cols else 0)
    with c2:
        y_col = st.selectbox("Y Axis", numeric_cols, index=numeric_cols.index("tvd") if "tvd" in numeric_cols else 0)

    fig2d = plot_2d_viewer(df, x_col, y_col)
    st.plotly_chart(fig2d, use_container_width=True)

    # =========================
    # TABLE & STATS (UNIT SYNC)
    # =========================
    with st.expander("📋 Trajectory Data Table"):
        st.dataframe(df, use_container_width=True)

    with st.expander("📊 Statistical Summary"):
        st.dataframe(df.describe().T.round(3), use_container_width=True)

    st.divider()

    # =========================
    # DOWNLOAD
    # =========================
    st.subheader("💾 Download Trajectory")
    fmt = st.radio("Format", ["CSV", "Excel (.xlsx)"], horizontal=True)

    if fmt == "CSV":
        st.download_button(
            "Download CSV",
            df.to_csv(index=False).encode(),
            "trajectory.csv",
            "text/csv",
        )
    else:
        buf = BytesIO()
        with pd.ExcelWriter(buf, engine="xlsxwriter") as w:
            df.to_excel(w, index=False)
        st.download_button(
            "Download Excel",
            buf.getvalue(),
            "trajectory.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
