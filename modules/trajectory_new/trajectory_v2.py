import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from io import BytesIO

from .generate_reports import generate_trajectory_report

# ======================================================
# AUTO COLUMN DETECTION
# ======================================================
DEFAULT_COLUMN_PATTERNS = {
    "md": ["md","measureddepth"],
    "tvd": ["tvd","trueverticaldepth"],
    "x": ["x","easting","east"],
    "y": ["y","northing","north"],
    "inclination": ["inc","inclination"],
    "azimuth": ["azi","azimuth"],
}


def auto_detect_column(cols, patterns):
    for p in patterns:
        for c in cols:
            if p in c:
                return c
    return None

# ======================================================
# COLUMN MAPPER
# ======================================================
def trajectory_column_mapper(df,key_prefix="0"):

    cols = df.columns.tolist()

    md_default = auto_detect_column(cols,DEFAULT_COLUMN_PATTERNS["md"])
    tvd_default = auto_detect_column(cols,DEFAULT_COLUMN_PATTERNS["tvd"])
    x_default = auto_detect_column(cols,DEFAULT_COLUMN_PATTERNS["x"])
    y_default = auto_detect_column(cols,DEFAULT_COLUMN_PATTERNS["y"])
    inc_default = auto_detect_column(cols,DEFAULT_COLUMN_PATTERNS["inclination"])
    azi_default = auto_detect_column(cols,DEFAULT_COLUMN_PATTERNS["azimuth"])

    c1,c2,c3 = st.columns(3)

    with c1:
        md = st.selectbox(
            "Measured Depth (MD)",
            cols,
            index=cols.index(md_default) if md_default in cols else 0,
            key=f"{key_prefix}_md"
        )

        tvd = st.selectbox(
            "True Vertical Depth (TVD)",
            cols,
            index=cols.index(tvd_default) if tvd_default in cols else 0,
            key=f"{key_prefix}_tvd"
        )

    with c2:
        x = st.selectbox(
            "X / Easting",
            cols,
            index=cols.index(x_default) if x_default in cols else 0,
            key=f"{key_prefix}_x"
        )
        y = st.selectbox(
            "Y / Northing",
            cols,
            index=cols.index(y_default) if y_default in cols else 0,
            key=f"{key_prefix}_y"
        )

    with c3:
        inc = st.selectbox(
            "Inclination",
            [None]+cols,
            index=(cols.index(inc_default)+1) if inc_default in cols else 0,
            key=f"{key_prefix}_inc"
        )
        azi = st.selectbox(
            "Azimuth",
            [None]+cols,
            index=(cols.index(azi_default)+1) if azi_default in cols else 0,
            key=f"{key_prefix}_azi"
        )

    mapped = pd.DataFrame({
        "md":df[md],
        "tvd":df[tvd],
        "x":df[x],
        "y":df[y]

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
# UNIT
# ======================================================
def apply_unit_conversion(df,unit):
    df = df.copy()
    if unit=="m":
        factor = 0.3048
        for c in ["md","tvd","x","y"]:
            if c in df.columns:
                df[c] *= factor
        df.attrs["unit"]="m"
    else:
        df.attrs["unit"]="ft"
    return df


# ======================================================
# RESAMPLE
# ======================================================
def resample_trajectory(df,step):
    new_md = np.arange(df.md.min(),df.md.max(),step)
    new_df = pd.DataFrame({"md":new_md})
    for c in df.columns:
        if c=="md":
            continue
        if np.issubdtype(df[c].dtype,np.number):
            new_df[c] = np.interp(new_md,df.md,df[c])
    return new_df


# ======================================================
# DLS
# ======================================================
def compute_dls(df):
    if not {"md","inclination","azimuth"} <= set(df.columns):
        return None

    inc = np.radians(df.inclination)
    azi = np.radians(df.azimuth)
    dls = np.zeros(len(df))

    for i in range(1,len(df)):
        dmd = df.md.iloc[i] - df.md.iloc[i-1]
        if dmd<=0:
            continue

        dogleg = np.arccos(
            np.cos(inc[i]-inc[i-1])
            - np.sin(inc[i-1])*np.sin(inc[i])
            *(1-np.cos(azi[i]-azi[i-1]))
        )
        dls[i] = np.degrees(dogleg)/dmd*30
    return dls


# ======================================================
# 2D VIEWER
# ======================================================
def plot_2d(df,x_col,y_col):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df[x_col],
            y=df[y_col],
            mode="lines+markers"
        )
    )

    if y_col.lower()=="tvd":
        fig.update_yaxes(autorange="reversed")

    fig.update_layout(
        height=450
    )


    return fig


# ======================================================
# METRICS
# ======================================================
def compute_metrics(df):
    m = {}
    m["Total MD"] = df.md.max()
    m["Final TVD"] = df.tvd.iloc[-1]
    disp = np.sqrt(df.x**2 + df.y**2)
    m["Max displacement"] = disp.max()

    if "inclination" in df:
        m["Max inclination"] = df.inclination.max()

    if "dls" in df:
        m["Max DLS"] = df.dls.max()

    return m

# ======================================================
# STYLE CONTROLS
# ======================================================
def trajectory_style_controls(prefix="style"):
    c1,c2,c3 = st.columns(3)
    with c1:
        lw = st.slider(
            "Line thickness",
            1,10,4,
            key=f"{prefix}_lw"
        )

        markers = st.checkbox(
            "Show markers",
            True,
            key=f"{prefix}_markers"
        )

    with c2:
        arrows = st.checkbox(
            "Show direction arrows",
            key=f"{prefix}_arrows"
        )

        highlight_dls = st.checkbox(
            "Highlight dogleg severity",
            key=f"{prefix}_dls"
        )

    with c3:
        color = st.color_picker(
            "Trajectory color",
            "#1f77b4",
            key=f"{prefix}_color"
        )

    return dict(
        line_width=lw,
        markers=markers,
        color=color,
        arrows=arrows,
        highlight_dls=highlight_dls
    )

# ======================================================
# MAIN
# ======================================================
def render_trajectory_tab(df_trajectory):

    # session state untuk delete
    if "deleted_wells" not in st.session_state:
        st.session_state.deleted_wells = set()

    if df_trajectory is None:
        st.info("Upload trajectory in Data Input tab")
        return

    st.header("🛰 Well Trajectory")

    if isinstance(df_trajectory,dict):
        traj_dict = df_trajectory
    else:
        traj_dict = {"Trajectory":df_trajectory}

    trajectories=[]

    # =============================
    # per well config
    # =============================
    for i,(name,df_raw) in enumerate(traj_dict.items()):

        # skip jika sudah di delete
        if name in st.session_state.deleted_wells:
            continue

        with st.expander(f"📍 {name}", expanded=(i==0)):

            # header row dalam expander
            head_l, head_r = st.columns([10,1])

            with head_l:
                st.caption(f"Well: {name}")

            with head_r:
                if st.button(
                    "🗑",
                    key=f"delete_{i}",
                    help="Delete trajectory"
                ):
                    st.session_state.deleted_wells.add(name)
                    st.rerun()

            # divider optional biar clean
            st.divider()

            # main layout
            colA, colB = st.columns([1,1])

            with colA:
                with st.expander("🧩 Column Mapping", expanded=True):
                    df = trajectory_column_mapper(df_raw,str(i))

            with colB:
                with st.expander("⚙️ Settings", expanded=True):

                    show = st.toggle(
                        "👁 Show trajectory",
                        value=True,
                        key=f"show_{i}"
                    )

                    unit = st.radio(
                        "Unit",
                        ["ft","m"],
                        horizontal=True,
                        key=f"unit_{i}"
                    )

                    resample_step = st.number_input(
                        "Resample step",
                        min_value=0.0,
                        value=0.0,
                        step=1.0,
                        key=f"resample_{i}"
                    )

                    reference = st.selectbox(
                        "Reference",
                        ["Local Grid","True North","Magnetic North"],
                        key=f"ref_{i}"
                    )

                    is_plan = st.checkbox(
                        "Plot as PLAN trajectory",
                        key=f"plan_{i}"
                    )

                    style = trajectory_style_controls(f"style_{i}")

            # =============================
            # PROCESSING
            # =============================
            df = apply_unit_conversion(df,unit)

            if resample_step>0:
                df = resample_trajectory(df,resample_step)

            dls = compute_dls(df)

            if dls is not None:
                df["dls"]=dls

            df.attrs["is_plan"]=is_plan
            df.attrs["style"]=style
            df.attrs["reference"]=reference
            df.attrs["visible"]=show

            trajectories.append((name,df))


    # =============================
    # 3D plot (V1 STYLE)
    # =============================
    st.subheader("🌐 3D Trajectory")

    fig = go.Figure()

    for i,(name,df) in enumerate(trajectories):

        if not df.attrs.get("visible",True):
            continue

        style=df.attrs["style"]

        color_data=style["color"]
        showscale=False

        if style["highlight_dls"] and "dls" in df:
            color_data=df["dls"]
            showscale=True

        dash="dash" if df.attrs["is_plan"] else None

        fig.add_trace(
            go.Scatter3d(
                x=df.x,
                y=df.y,
                z=df.tvd,
                mode="lines+markers" if style["markers"] else "lines",
                line=dict(
                    width=style["line_width"],
                    color=color_data,
                    colorscale="Turbo" if showscale else None,
                    dash=dash
                ),
                marker=dict(size=4),
                name=name
            )
        )

        if style["arrows"]:

            step=max(len(df)//20,1)

            fig.add_trace(
                go.Cone(
                    x=df.x[::step],
                    y=df.y[::step],
                    z=df.tvd[::step],
                    u=np.gradient(df.x)[::step],
                    v=np.gradient(df.y)[::step],
                    w=np.gradient(df.tvd)[::step],
                    sizemode="absolute",
                    sizeref=max(df.md.max()/50,1),
                    anchor="tail",
                    showscale=False
                )
            )

    fig.update_layout(
        scene=dict(zaxis=dict(autorange="reversed")),
        height=900
    )

    st.plotly_chart(fig,use_container_width=True,key="plot3d")


    # =============================
    # 2D viewer
    # =============================
    st.subheader("🗺 2D Viewer")

    for i,(name,df) in enumerate(trajectories):

        if not df.attrs.get("visible",True):
            continue

        numeric_cols=[
            c for c in df.columns
            if np.issubdtype(df[c].dtype,np.number)
        ]

        c1,c2=st.columns(2)

        with c1:

            x_col=st.selectbox(
                f"{name} X",
                numeric_cols,
                index=numeric_cols.index("x") if "x" in numeric_cols else 0,
                key=f"x_{i}"
            )

        with c2:

            y_col=st.selectbox(
                f"{name} Y",
                numeric_cols,
                index=numeric_cols.index("tvd") if "tvd" in numeric_cols else 0,
                key=f"y_{i}"
            )

        st.plotly_chart(
            plot_2d(df,x_col,y_col),
            use_container_width=True,
            key=f"plot2d_{i}"
        )



    # =============================
    # metrics
    # =============================
    visible_traj = [
        (name,df)
        for name,df in trajectories
        if df.attrs.get("visible",True)
    ]

    st.subheader("📏 Metrics")

    rows=[]

    for name,df in visible_traj:

        m=compute_metrics(df)

        for k,v in m.items():

            rows.append({
                "well":name,
                "metric":k,
                "value":round(v,2)
            })

    st.dataframe(pd.DataFrame(rows),use_container_width=True)

    # =============================
    # table
    # =============================
    for name,df in trajectories:

        with st.expander(f"📋 Data — {name}"):

            st.dataframe(df,use_container_width=True)
            st.dataframe(df.describe().T.round(3),use_container_width=True)

    st.session_state["trajectory_report"] = generate_trajectory_report(trajectories) if trajectories else {}


    # =============================
    # download
    # =============================
    st.subheader("💾 Download Trajectory")

    if len(trajectories) == 0:
        st.warning("No trajectory available to download")

    else:

        fmt = st.radio(
            "Format",
            ["CSV","Excel (.xlsx)"],
            horizontal=True
        )

        # gabungkan semua well
        combined_df = pd.concat(
            [
                df.assign(well_name=name)
                for name,df in visible_traj
            ],
            ignore_index=True
        )

        # download gabungan
        if fmt=="CSV":

            st.download_button(
                "Download combined CSV",
                combined_df.to_csv(index=False).encode(),
                "trajectory_all.csv",
                "text/csv"
            )

        else:

            buf = BytesIO()

            with pd.ExcelWriter(buf,engine="xlsxwriter") as w:
                combined_df.to_excel(
                    w,
                    sheet_name="all_wells",
                    index=False
                )

            st.download_button(
                "Download combined Excel",
                buf.getvalue(),
                "trajectory_all.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        # download per well
        for name,df in trajectories:

            if fmt=="CSV":

                st.download_button(
                    f"{name} CSV",
                    df.to_csv(index=False).encode(),
                    f"{name}.csv",
                    "text/csv",
                    key=f"dl_csv_{name}"
                )

            else:

                buf = BytesIO()

                with pd.ExcelWriter(buf,engine="xlsxwriter") as w:
                    df.to_excel(
                        w,
                        sheet_name=name[:31],
                        index=False
                    )

                st.download_button(
                    f"{name} Excel",
                    buf.getvalue(),
                    f"{name}.xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"dl_xlsx_{name}"
                )
