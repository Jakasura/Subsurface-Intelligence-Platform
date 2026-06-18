# modules/well_info.py
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
from utils.state_manager import get_meta
import math
import plotly.graph_objects as go

def extract_well_info(las):
    """
    Extract well header information from LAS file.
    Returns dictionary of well info with defaults if not available.
    """
    info = {
        "Well Name": getattr(getattr(las, 'well', None), "WELL", {}).value if hasattr(las, "well") and hasattr(las.well, "WELL") else "Unknown",
        "Company": getattr(getattr(las, 'well', None), "COMP", {}).value if hasattr(las, "well") and hasattr(las.well, "COMP") else "Unknown",
        "Field": getattr(getattr(las, 'well', None), "FLD", {}).value if hasattr(las, "well") and hasattr(las.well, "FLD") else "Unknown",
        "Location": getattr(getattr(las, 'well', None), "LOC", {}).value if hasattr(las, "well") and hasattr(las.well, "LOC") else "Unknown",
        "Country": getattr(getattr(las, 'well', None), "CTRY", {}).value if hasattr(las, "well") and hasattr(las.well, "CTRY") else "Unknown",
        "Date": getattr(getattr(las, 'well', None), "DATE", {}).value if hasattr(las, "well") and hasattr(las.well, "DATE") else "Unknown",
        "Latitude": getattr(getattr(las, 'well', None), "LATI", {}).value if hasattr(las, "well") and hasattr(las.well, "LATI") else "Unknown",
        "Longitude": getattr(getattr(las, 'well', None), "LONG", {}).value if hasattr(las, "well") and hasattr(las.well, "LONG") else "Unknown",
    }
    return info


def las_to_dataframe(las, standardize=True):
    """
    Convert LAS file to DataFrame.
    Optionally standardize curve names (uppercase, no spaces, replace special chars).
    Sets depth as index if available.
    """
    df = las.df()
    df = df.reset_index()
    df = df.rename(columns={df.columns[0]: 'DEPTH'})
    df = df.set_index('DEPTH')

    if standardize:
        df = standardize_curve_names(df)

    return df


def standardize_curve_names(df):
    """
    Standardize curve names for consistency:
    - Uppercase
    - Replace spaces and dashes with underscores
    Returns a copy of DataFrame with standardized columns.
    """
    df_std = df.copy()
    df_std.columns = [c.strip().upper().replace(" ", "_").replace("-", "_") for c in df_std.columns]
    return df_std


def get_curve_list(df):
    """
    Return DataFrame with curve info (Mnemonic only for now).
    Could be extended with Unit and Description if LAS metadata is passed.
    """
    return pd.DataFrame({"Mnemonic": df.columns.tolist()})

def get_depth_series(df):
    """
    Always return the REAL depth vector.

    Priority:
    1. DEPTH column
    2. DEPT column
    3. MD column
    4. TVD column
    5. Depth-like index
    6. Row number fallback
    """

    depth_candidates = [
        "DEPTH",
        "DEPT",
        "MD",
        "TVD",
        "TVDSS"
    ]

    # --------------------------------------------------
    # PRIORITY 1 → DEPTH COLUMN
    # --------------------------------------------------
    for col in depth_candidates:

        if col in df.columns:

            depth = pd.to_numeric(
                df[col],
                errors="coerce"
            )

            if depth.notna().sum() > 0:
                return depth

    # --------------------------------------------------
    # PRIORITY 2 → DEPTH INDEX
    # --------------------------------------------------
    if (
        df.index.name
        and str(df.index.name).upper() in depth_candidates
    ):

        return pd.Series(
            pd.to_numeric(
                df.index,
                errors="coerce"
            ),
            index=df.index
        )

    # --------------------------------------------------
    # LAST RESORT
    # --------------------------------------------------
    return pd.Series(
        np.arange(len(df)),
        index=df.index
    )

def get_original_uploaded_df_bakcup(df_original):
    """
    Return ORIGINAL uploaded dataset only.
    Never return calculated curves.
    """

    las_obj = get_meta("las")

    if las_obj is not None:

        return las_to_dataframe(
            las_obj,
            standardize=False
        )

    raw_df = get_meta("raw_df")

    if raw_df is not None and not raw_df.empty:

        return raw_df.copy()

    return df_original.copy()

def get_original_uploaded_df(df_original):
    """
    Return uploaded dataset exactly as stored in state.
    Respect user curve renaming.
    """

    raw_df = get_meta("raw_df")

    if raw_df is not None and not raw_df.empty:
        return raw_df.copy()

    return df_original.copy()

def render_well_info_tab(
    well_info_data,
    curves_df,
    df_original,
):

    info = well_info_data if isinstance(well_info_data, dict) else {}
    las_obj = get_meta("las") 
    card_style = """
        border: 1px solid #22d3ee;
        border-radius: 5px;
        padding: 10px;
        text-align: center;
        background-color: #0b1220;
        color: #ffffff;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.2);
        margin-bottom: 10px;
    """
    df_original = get_original_uploaded_df(df_original)
    # ======================================================
    # HEADER CARDS
    # ======================================================
    c1, c2, c3 = st.columns([1, 1, 1])

    c1.markdown(f"""
    <div style="{card_style}">
        <div style="font-size:16px; color:#fc9003;">WELL NAME</div>
        <div style="font-size:18px; font-weight:bold; margin-top:5px;">
            {info.get('Well Name', 'Unknown')}
        </div>
    </div>
    """, unsafe_allow_html=True)

    c2.markdown(f"""
    <div style="{card_style}">
        <div style="font-size:16px; color:#fc9003;">COMPANY</div>
        <div style="font-size:18px; font-weight:bold; margin-top:5px;">
            {info.get('Company', 'Unknown')}
        </div>
    </div>
    """, unsafe_allow_html=True)

    c3.markdown(f"""
    <div style="{card_style}">
        <div style="font-size:16px; color:#fc9003;">FIELD</div>
        <div style="font-size:18px; font-weight:bold; margin-top:5px;">
            {info.get('Field', 'Unknown')}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ======================================================
    # LOG STATS
    # ======================================================
    st.markdown("### 📊 Well Log Statistics")

    if df_original is None or df_original.empty:
        st.info("No well log data available")
        return

    depth = get_depth_series(df_original)
    depth = depth.dropna()

    top_depth = depth.min()
    bottom_depth = depth.max()
    interval = bottom_depth - top_depth

    try:
        sampling = depth.diff().median()
    except Exception:
        sampling = np.nan

    c1, c2, c3, c4 = st.columns(4)

    c1.markdown(f"""<div style="{card_style}">
        <div style="color:#fc9003;">TOP DEPTH</div>
        <div style="font-weight:bold">{float(top_depth):.2f}</div>
    </div>""", unsafe_allow_html=True)

    c2.markdown(f"""<div style="{card_style}">
        <div style="color:#fc9003;">BOTTOM DEPTH</div>
        <div style="font-weight:bold">{float(bottom_depth):.2f}</div>
    </div>""", unsafe_allow_html=True)

    c3.markdown(f"""<div style="{card_style}">
        <div style="color:#fc9003;">INTERVAL</div>
        <div style="font-weight:bold">{float(interval):.2f}</div>
    </div>""", unsafe_allow_html=True)

    c4.markdown(f"""<div style="{card_style}">
        <div style="color:#fc9003;">SAMPLING</div>
        <div style="font-weight:bold">{float(sampling):.4f}</div>
    </div>""", unsafe_allow_html=True)
    # ======================================================
    # CURVE STATISTICS + START/END DEPTH PER CURVE
    # ======================================================
    meta = curves_df.set_index("Mnemonic")[["Unit", "Description"]]

    # Gunakan depth source
    depth_index = get_depth_series(df_original)

    # Hitung start & end valid depth tiap curve
    curve_ranges = []

    for col in df_original.columns:
        valid_mask = df_original[col].notna()

        if valid_mask.any():
            valid_depths = depth_index.loc[valid_mask]
            start_depth = valid_depths.min()
            end_depth = valid_depths.max()
        else:
            start_depth = np.nan
            end_depth = np.nan

        curve_ranges.append({
            "Mnemonic": col,
            "Start": start_depth,
            "End": end_depth
        })

    curve_ranges_df = pd.DataFrame(curve_ranges).set_index("Mnemonic")

    # Statistik utama
    stats = pd.DataFrame({
        "Min": df_original.min(numeric_only=True),
        "Max": df_original.max(numeric_only=True),
        "Mean": df_original.mean(numeric_only=True),
        "Median": df_original.median(numeric_only=True),
        "Std": df_original.std(numeric_only=True),
        "Null": df_original.isna().sum(),
        "Count": df_original.count()
    }).sort_index()

    # Gabungkan semua
    stats = (
        meta.join(curve_ranges_df, how="left")
            .join(stats, how="left")
            .sort_index()
    )

    # Optional: urutan kolom lebih rapi
    stats = stats[
        [
            "Unit",
            "Description",
            "Start",
            "End",
            "Min",
            "Max",
            "Mean",
            "Median",
            "Std",
            "Null",
            "Count"
        ]
    ]

    st.dataframe(stats.round(3), use_container_width=True, height=400)
    # ======================================================
    # FULL WELL DATASET
    # ======================================================
    st.markdown("### Full Well Dataset")

    df_las_full = get_original_uploaded_df(df_original)

    if not df_las_full.empty:

        st.dataframe(
            df_las_full,
            use_container_width=True,
            height=500
        )

    else:

        st.info("No well data loaded")
    # ======================================================
    # DATA COVERAGE REPORT
    # ======================================================
    with st.expander("📈 Data Coverage Report (Curve Completeness)", expanded=False):

        if not df_original.empty:
            df_las_full = get_original_uploaded_df(df_original)

            depth = get_depth_series(df_las_full)

            valid_depth = depth.dropna()

            if len(valid_depth) > 1:
                sampling = valid_depth.diff().median()
            else:
                sampling = 1

            total_depth = len(valid_depth)

            coverage = pd.DataFrame({
                "Curve": df_las_full.columns,
                "Non-Null": df_las_full.notna().sum().values,
            })

            coverage["Coverage (%)"] = (coverage["Non-Null"] / total_depth) * 100
            coverage = coverage.sort_values("Coverage (%)", ascending=True)

            fig_cov = px.bar(
                coverage,
                x="Coverage (%)",
                y="Curve",
                orientation="h",
                text=coverage["Coverage (%)"].round(1).astype(str) + "%"
            )

            fig_cov.update_traces(
                marker_color="#22d3ee",
                textposition="outside"
            )

            fig_cov.update_layout(
                height=500,
                margin=dict(l=10, r=10, t=30, b=10),
                xaxis_title="Coverage (%)",
                yaxis_title="Curve"
            )

            st.plotly_chart(fig_cov, use_container_width=True)

            # optional table di bawah chart
            st.dataframe(
                coverage.sort_values("Coverage (%)", ascending=False),
                use_container_width=True,
                height=250
            )

        else:
            st.info("No log data available for coverage analysis")

    with st.expander("🧭 Depth-wise Log Coverage Track", expanded=False):

        if not df_original.empty:

            df_las_full = get_original_uploaded_df(df_original)

            # ======================================================
            # BRIGHT + CLEAN COLOR PALETTE (Petrel-like)
            # ======================================================
            import colorsys

            def generate_colors(n):
                colors = []
                for i in range(n):
                    hue = i / n
                    sat = 0.85
                    val = 0.95

                    rgb = colorsys.hsv_to_rgb(hue, sat, val)
                    colors.append('#%02x%02x%02x' % (
                        int(rgb[0]*255),
                        int(rgb[1]*255),
                        int(rgb[2]*255)
                    ))
                return colors
            n_cols = len(df_las_full.columns)
            colors = generate_colors(n_cols)

            # ======================================================
            # BUILD MATRIX (IMPORTANT: start from 1)
            # ======================================================
            plot_df = df_las_full.reset_index(drop=True)

            matrix = np.zeros(plot_df.shape)

            for i, col in enumerate(plot_df.columns):
                mask = plot_df[col].notna()
                matrix[mask, i] = i + 1

            colorscale = [(0.0, "rgba(0,0,0,0)")]

            for i in range(n_cols):
                colorscale.append(
                    ((i + 1) / n_cols, colors[i % len(colors)])
                )
            depth = (
                get_depth_series(df_las_full)
                .reset_index(drop=True)
            )
            fig = go.Figure(
                data=go.Heatmap(
                    z=matrix,
                    x=plot_df.columns,
                    y=depth,
                    colorscale=colorscale,
                    showscale=False,
                    zsmooth=False,
                    zmin=0,
                    zmax=n_cols
                )
            )

            fig.update_layout(
                height=650,
                margin=dict(l=10, r=10, t=30, b=10),
                xaxis_title="Curves",
                yaxis_title="Depth",
                plot_bgcolor="black",
                paper_bgcolor="black",
                font=dict(color="white")
            )

            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(tickangle=45)

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No log data available")
            
    st.divider()

    # ======================================================
    # MAP
    # ======================================================
    st.markdown("### 🗺 Well Location Map")

    lat, lon = info.get("Latitude"), info.get("Longitude")
    well_name = info.get("Well Name", "Unknown")


    def is_valid_coord(x):
        return x not in [None, "", "Unknown"]


    if is_valid_coord(lat) and is_valid_coord(lon):
        try:
            lat, lon = float(lat), float(lon)

            zoom_level = 10

            df_map = pd.DataFrame({
                "lat": [lat],
                "lon": [lon],
                "well": [well_name],
                "comp": [info.get("Company", "Unknown")]
            })

            fig = px.scatter_mapbox(
                df_map,
                lat="lat",
                lon="lon",
                height=500,
                text="well"
            )

            # ======================================================
            # MAIN MARKER
            # ======================================================
            fig.update_traces(
                marker=dict(size=14, color="red"),
                textposition="top right",
                textfont=dict(color="white", size=14),
                customdata=df_map[["well", "comp"]],
                hovertemplate=(
                    "<b>Well: %{customdata[0]}</b><br>"
                    "Company: %{customdata[1]}<br>"
                    "Lat: %{lat:.5f}<br>"
                    "Lon: %{lon:.5f}<br>"
                    "<extra></extra>"
                )
            )

            # ======================================================
            # MAP LAYOUT
            # ======================================================
            fig.update_layout(
                mapbox_style="carto-darkmatter",
                mapbox=dict(
                    center=dict(lat=lat, lon=lon),
                    zoom=3.5
                ),
                margin=dict(l=0, r=0, t=0, b=0)
            )

            # ======================================================
            # 🧭 NORTH ARROW
            # ======================================================
            fig.add_annotation(
                text="⬆<br>N",
                x=0.95,
                y=0.95,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(color="white", size=24),
                align="center"
            )

            st.plotly_chart(fig, use_container_width=True)

        except Exception as e:
            st.warning(f"Invalid coordinate format: {e}")

    else:
        st.info("No coordinate information available in LAS file")