import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from utils.render_cards import render_cards
from .generate_reports import build_pad_map_report
from pyproj import Transformer
from math import sqrt
from .pad_map_utils import build_global_slot_coordinates


DEFAULT_COLOR_PALETTE = [
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
    "#e377c2",
    "#7f7f7f",
    "#bcbd22",
    "#17becf"
]

def auto_color(index):
    return DEFAULT_COLOR_PALETTE[
        index % len(DEFAULT_COLOR_PALETTE)
    ]

def get_pad_color_map(pad_source):
    color_map = {}
    if pad_source is None:
        return color_map

    if isinstance(pad_source, pd.DataFrame):
        if pad_source.empty:
            return color_map
        for i, (_, row) in enumerate(pad_source.iterrows()):
            pad_name = str(row.get("Pad Name", "")).strip()

            if pad_name == "":
                continue
            user_color = str(row.get("Pad Color", "")).strip()
            if user_color != "":
                color_map[pad_name] = user_color
            else:
                color_map[pad_name] = auto_color(i)
        return color_map

    try:
        for i, pad_name in enumerate(pad_source):
            pad_name = str(pad_name).strip()
            if pad_name == "":
                continue
            color_map[pad_name] = auto_color(i)

    except:
        pass
    return color_map

def build_surface_hover(row, point_type="Slot", show_well=True, show_slot=True, trajectory_name=None):
    pad = row.get("Pad Name", "N/A")
    slot = row.get("Slot", "N/A")
    well = row.get("Well", "N/A")
    hover = f"<b>{point_type}</b><br>"
    if trajectory_name not in [None, "", "nan"]:
        hover += f"Trajectory: <b>{trajectory_name}</b><br>"
    hover += f"Pad: <b>{pad}</b><br>"
    if show_slot:
        hover += f"Slot: <b>{slot}</b><br>"
    if show_well:
        hover += f"Well: <b>{well}</b><br>"
    hover += (
        f"Offset X: {row.get('Offset X', 0):,.2f} m<br>"
        f"Offset Y: {row.get('Offset Y', 0):,.2f} m<br>"
        f"<extra></extra>"
    )
    return hover


def build_geo_hover(row, point_type="Location", show_well=True, show_slot=True, trajectory_name=None):
    pad = row.get("Pad Name", "N/A")
    slot = row.get("Slot", "N/A")
    well = row.get("Well", "N/A")

    def safe_float(val, default=0.0):
        try:
            if pd.isna(val):
                return default
            if str(val).strip() == "":
                return default
            return float(val)
        except:
            return default

    lat = safe_float(row.get("Latitude", 0.0))
    lon = safe_float(row.get("Longitude", 0.0))
    sx = safe_float(row.get("Offset X", 0.0))
    sy = safe_float(row.get("Offset Y", 0.0))
    hover = f"<b>{point_type}</b><br>"

    if trajectory_name not in [None, "", "nan"]:
        hover += f"Trajectory: <b>{trajectory_name}</b><br>"
    hover += f"Pad: <b>{pad}</b><br>"
    if show_slot:
        hover += f"Slot: <b>{slot}</b><br>"
    if show_well:
        hover += f"Well: <b>{well}</b><br>"
    hover += (
        f"Lat: {lat:.6f}<br>"
        f"Lon: {lon:.6f}<br>"
        f"Offset X: {sx:,.2f} m<br>"
        f"Offset Y: {sy:,.2f} m<br>"
        f"<extra></extra>"
    )
    return hover

def build_trajectory_to_well_map(df_manual):
    mapping = {}
    if df_manual is None or df_manual.empty:
        return mapping

    for _, row in df_manual.iterrows():
        traj = str(row.get("Trajectory", "")).strip()
        well = str(row.get("Well", "")).strip()
        if traj != "" and well != "":
            mapping[traj] = well
    return mapping

def apply_offsets_to_wells(df_manual):
    if df_manual is None or df_manual.empty:
        return pd.DataFrame()

    df = df_manual.copy()

    numeric_cols = [
        "Offset X",
        "Offset Y",
        "Easting",
        "Northing",
        "Local X",
        "Local Y",
        "Latitude",
        "Longitude"
    ]

    for col in numeric_cols:
        if col not in df.columns:
            df[col] = 0.0

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        ).fillna(0.0)

    plot_x = []
    plot_y = []

    for _, row in df.iterrows():
        coord_mode = str(
            row.get("Coord Mode", "Local XY")
        ).strip()

        offset_x = float(row.get("Offset X", 0.0))
        offset_y = float(row.get("Offset Y", 0.0))

        # ==========================
        # LAT/LON MODE
        # ==========================
        if coord_mode == "Lat/Lon":
            base_x = float(row.get("Longitude", 0.0))
            base_y = float(row.get("Latitude", 0.0))

            # convert meter offset into degree shift
            lon_scale = max(
                1e-6,
                111320.0 * np.cos(np.radians(base_y))
            )

            final_x = base_x + (offset_x / lon_scale)
            final_y = base_y + (offset_y / 111320.0)

        # ==========================
        # UTM MODE
        # ==========================
        elif coord_mode == "UTM":
            final_x = float(row.get("Easting", 0.0)) + offset_x
            final_y = float(row.get("Northing", 0.0)) + offset_y

        # ==========================
        # LOCAL XY MODE
        # ==========================
        else:
            final_x = float(row.get("Local X", 0.0)) + offset_x
            final_y = float(row.get("Local Y", 0.0)) + offset_y

        plot_x.append(final_x)
        plot_y.append(final_y)

    df["Plot X"] = plot_x
    df["Plot Y"] = plot_y

    return df

_TRANSFORMER_CACHE = {}
def get_transformer(zone_number, zone_letter):
    key = f"{zone_number}{zone_letter}"
    if key not in _TRANSFORMER_CACHE:
        south = zone_letter.upper() < "N"
        _TRANSFORMER_CACHE[key] = Transformer.from_crs(
            f"+proj=utm +zone={zone_number} +{'south' if south else 'north'} +ellps=WGS84",
            "EPSG:4326",
            always_xy=True
        )
    return _TRANSFORMER_CACHE[key]

def utm_to_latlon(easting, northing, zone_number, zone_letter):
    try:
        south = zone_letter.upper() < "N"
        transformer = get_transformer(zone_number, zone_letter)
        lon, lat = transformer.transform(float(easting), float(northing))
        return lat, lon
    except:
        return 0.0, 0.0

def convert_local_to_latlon(df, ref_lat=0.0, ref_lon=0.0):

    if df is None or df.empty:
        return df
    df = df.copy()

    for col in ["Offset X", "Offset Y", "x", "y"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    lon_scale = max(1e-6, 111320.0 * np.cos(np.radians(ref_lat)))
    if "Offset X" in df.columns and "Offset Y" in df.columns:
        dx = df["Offset X"]
        dy = df["Offset Y"]

    elif "x" in df.columns and "y" in df.columns:
        dx = df["x"]
        dy = df["y"]
    else:
        dx = 0.0
        dy = 0.0

    df["Latitude"] = ref_lat + (dy / 111320.0)
    df["Longitude"] = ref_lon + (dx / lon_scale)
    return df

def is_valid_coord(lat, lon):
    try:
        lat = float(lat)
        lon = float(lon)

        if lat == 0.0 and lon == 0.0:
            return False

        if not (-90 <= lat <= 90):
            return False
        if not (-180 <= lon <= 180):
            return False

        return True
    except:
        return False

def build_trajectory_anchor_map(df_manual):
    anchor_map = {}

    if df_manual is None or df_manual.empty:
        return anchor_map

    for _, row in df_manual.iterrows():
        well_name = str(row.get("Well", "")).strip()
        if well_name == "":
            continue

        lat = pd.to_numeric(row.get("Latitude", np.nan), errors="coerce")
        lon = pd.to_numeric(row.get("Longitude", np.nan), errors="coerce")

        if is_valid_coord(lat, lon):
            anchor_map[well_name] = (
                float(lat),
                float(lon)
            )
            continue

        coord_mode = str(row.get("Coord Mode", "Local XY")).strip()
        if coord_mode == "UTM":
            try:
                zone = str(row.get("Zone", "48S")).strip()
                zone_number = int(zone[:-1])
                zone_letter = zone[-1]

                lat, lon = utm_to_latlon(
                    float(row.get("Easting", 0.0)),
                    float(row.get("Northing", 0.0)),
                    zone_number,
                    zone_letter
                )

                if is_valid_coord(lat, lon):
                    anchor_map[well_name] = (
                        float(lat),
                        float(lon)
                    )
                    continue
            except:
                pass

        pad_ref = get_pad_reference(row.get("Pad Name"))
        if pad_ref is None:
            continue

        pad_lat = pd.to_numeric(pad_ref.get("Latitude", np.nan), errors="coerce")
        pad_lon = pd.to_numeric(pad_ref.get("Longitude", np.nan), errors="coerce")
        if not is_valid_coord(pad_lat, pad_lon):
            continue

        offset_x = pd.to_numeric(row.get("Local X", 0.0), errors="coerce")
        offset_y = pd.to_numeric(row.get("Local Y", 0.0), errors="coerce")
        offset_x = 0.0 if pd.isna(offset_x) else float(offset_x)
        offset_y = 0.0 if pd.isna(offset_y) else float(offset_y)
        lon_scale = max(1e-6, 111320.0 * np.cos(np.radians(pad_lat)))
        well_lat = (pad_lat + (offset_y / 111320.0))
        well_lon = (pad_lon + (offset_x / lon_scale))
        anchor_map[well_name] = (well_lat, well_lon)

    return anchor_map

def extract_trajectory_paths(df_trajectory, manual_df=None):
    if df_trajectory is None:
        return pd.DataFrame()

    all_paths = []
    anchor_map = {}
    trajectory_to_well = {}

    if manual_df is not None and not manual_df.empty:
        anchor_map = build_trajectory_anchor_map(manual_df)
        trajectory_to_well = build_trajectory_to_well_map(manual_df)

    def normalize_traj(df):
        temp = df.copy()
        rename_map = {
            "lat": "Latitude",
            "latitude": "Latitude",
            "LAT": "Latitude",
            "lon": "Longitude",
            "longitude": "Longitude",
            "LON": "Longitude",
            "x": "Offset X",
            "y": "Offset Y",
            "X": "Offset X",
            "Y": "Offset Y"
        }
        temp = temp.rename(columns=rename_map)
        return temp

    def process_single_well(well_name, well_df):
        temp = normalize_traj(well_df.copy())
        temp["Well"] = str(well_name)
        has_geo = ("Latitude" in temp.columns and "Longitude" in temp.columns)

        if has_geo:
            lat_ok = pd.to_numeric(temp["Latitude"], errors="coerce").notna().any()
            lon_ok = pd.to_numeric(temp["Longitude"], errors="coerce").notna().any()

            if lat_ok and lon_ok:
                return temp

        resolved_well = str(well_name)
        if resolved_well not in anchor_map:
            resolved_well = trajectory_to_well.get(str(well_name), str(well_name))
        if resolved_well not in anchor_map:
            return temp

        ref_lat, ref_lon = anchor_map[resolved_well]

        if "Local X" in temp.columns and "Local Y" in temp.columns:
            temp = convert_local_to_latlon(
                temp,
                ref_lat,
                ref_lon
            )

        elif "Offset X" in temp.columns and "Offset Y" in temp.columns:
            temp = convert_local_to_latlon(
                temp,
                ref_lat,
                ref_lon
            )

        return temp
    if isinstance(df_trajectory, dict):
        for well_name, well_df in df_trajectory.items():
            processed = process_single_well(well_name,well_df)
            all_paths.append(processed)

    elif isinstance(df_trajectory, pd.DataFrame):
        temp = normalize_traj(df_trajectory.copy())
        if "Well" in temp.columns:

            for well_name in (
                temp["Well"]
                .dropna()
                .astype(str)
                .unique()
            ):

                well_df = temp[
                    temp["Well"].astype(str)
                    == str(well_name)
                ].copy()

                processed = process_single_well(well_name, well_df)
                all_paths.append(processed)

        else:
            processed = process_single_well("Trajectory", temp)
            all_paths.append(processed)

    if not all_paths:
        return pd.DataFrame()

    result = pd.concat(all_paths, ignore_index=True)
    return result

def get_map_center(df_slots, df_manual, traj_df, ref_lat, ref_lon):
    lats = []
    lons = []

    def safe_collect(df, lat_col, lon_col):
        if df is None or df.empty:
            return
        if lat_col in df.columns and lon_col in df.columns:
            lat = pd.to_numeric(df[lat_col], errors="coerce")
            lon = pd.to_numeric(df[lon_col], errors="coerce")

            mask = (
                lat.notna() &
                lon.notna() &
                (lat != 0) &
                (lon != 0)
            )
            lats.extend(lat[mask].tolist())
            lons.extend(lon[mask].tolist())

    safe_collect(df_manual, "Latitude", "Longitude")
    safe_collect(df_slots, "Latitude", "Longitude")
    safe_collect(traj_df, "Latitude", "Longitude")

    if len(lats) == 0 or len(lons) == 0:
        return ref_lat, ref_lon
    return float(np.mean(lats)), float(np.mean(lons))

def convert_pad_slots_to_geo(df_slots):
    if df_slots is None or df_slots.empty:
        return pd.DataFrame()

    df = df_slots.copy()
    latitudes = []
    longitudes = []

    for _, row in df.iterrows():
        mode = row.get("Coord Mode", "Local XY")
        if mode == "Lat/Lon":
            anchor_lat = float(row.get("Pad Latitude", 0.0))
            anchor_lon = float(row.get("Pad Longitude", 0.0))

            lon_scale = max(
                1e-6,
                111320.0 * np.cos(np.radians(anchor_lat))
            )
            lat = anchor_lat + (
                float(row.get("Offset Y", 0.0)) / 111320.0
            )
            lon = anchor_lon + (
                float(row.get("Offset X", 0.0)) / lon_scale
            )

        elif mode == "UTM":
            easting = (
                float(row.get("Pad Easting", 0.0))
                + float(row.get("Offset X", 0.0))
            )
            northing = (
                float(row.get("Pad Northing", 0.0))
                + float(row.get("Offset Y", 0.0))
            )

            zone = str(row.get("Zone", "48S"))
            zone_number = int(zone[:-1])
            zone_letter = zone[-1]
            lat, lon = utm_to_latlon(
                easting,
                northing,
                zone_number,
                zone_letter
            )

        else:
            anchor_x = float(row.get("Pad Local X", 0.0))
            anchor_y = float(row.get("Pad Local Y", 0.0))

            lat = anchor_y + float(row.get("Offset Y", 0.0))
            lon = anchor_x + float(row.get("Offset X", 0.0))

        latitudes.append(lat)
        longitudes.append(lon)

    df["Latitude"] = latitudes
    df["Longitude"] = longitudes

    return df

def get_pad_reference(pad_name):

    pad_df = st.session_state.get("pad_config_df", pd.DataFrame())

    if pad_df.empty:
        return None

    row = pad_df[pad_df["Pad Name"].astype(str) == str(pad_name)]
    if row.empty:
        return None

    return row.iloc[0]

@st.cache_data(show_spinner=False)
def cached_convert_pad_slots(df_hash):
    return convert_pad_slots_to_geo(df_hash)

@st.cache_data(show_spinner=False)
def cached_extract_trajectory(df_hash, manual_hash):
    return extract_trajectory_paths(df_hash, manual_hash)

# Surface Coordinate Map / Factory Visualization
def build_surface_coordinate_map(
    df_slots,
    df_manual=None,
    show_slots=True,
    show_surface=True,
    show_boundaries=True
):
    fig = go.Figure()
    pad_colors = get_pad_color_map(
        st.session_state.get("pad_config_df", pd.DataFrame())
    )

    slot_df = pd.DataFrame()

    # ======================================================
    # PREPARE SLOT DATA FIRST (IMPORTANT)
    # ======================================================
    if df_slots is not None and not df_slots.empty:
        slot_df = df_slots.copy()

        numeric_cols = [
            "Pad Latitude",
            "Pad Longitude",
            "Pad Easting",
            "Pad Northing",
            "Pad Local X",
            "Pad Local Y",
            "Offset X",
            "Offset Y"
        ]

        for col in numeric_cols:
            if col not in slot_df.columns:
                slot_df[col] = 0.0

            slot_df[col] = pd.to_numeric(
                slot_df[col],
                errors="coerce"
            ).fillna(0.0)

        slot_plot_x = []
        slot_plot_y = []

        for _, row in slot_df.iterrows():

            coord_mode = str(
                row.get("Coord Mode", "Local XY")
            ).strip()

            offset_x = float(row.get("Offset X", 0.0))
            offset_y = float(row.get("Offset Y", 0.0))

            # ===============================
            # LAT/LON
            # ===============================
            if coord_mode == "Lat/Lon":
                pad_lat = float(row.get("Pad Latitude", 0.0))
                pad_lon = float(row.get("Pad Longitude", 0.0))

                lon_scale = max(
                    1e-6,
                    111320.0 * np.cos(np.radians(pad_lat))
                )

                x = pad_lon + (offset_x / lon_scale)
                y = pad_lat + (offset_y / 111320.0)

            # ===============================
            # UTM
            # ===============================
            elif coord_mode == "UTM":
                x = float(row.get("Pad Easting", 0.0)) + offset_x
                y = float(row.get("Pad Northing", 0.0)) + offset_y

            # ===============================
            # LOCAL XY
            # ===============================
            else:
                x = float(row.get("Pad Local X", 0.0)) + offset_x
                y = float(row.get("Pad Local Y", 0.0)) + offset_y

            slot_plot_x.append(x)
            slot_plot_y.append(y)

        slot_df["Plot X"] = slot_plot_x
        slot_df["Plot Y"] = slot_plot_y

    # ======================================================
    # PAD BOUNDARIES (AFTER Plot X/Y EXISTS)
    # ======================================================
    if show_boundaries and not slot_df.empty:
        boundaries = build_surface_pad_boundaries(slot_df)

        for boundary in boundaries:
            boundary_color = pad_colors.get(
                boundary["Pad Name"],
                "#1f77b4"
            )

            fig.add_trace(
                go.Scatter(
                    x=boundary["x"],
                    y=boundary["y"],
                    mode="lines",
                    fill="toself",
                    name=f'{boundary["Pad Name"]} Boundary',
                    line=dict(
                        color=boundary_color,
                        width=3
                    ),
                    fillcolor=boundary_color,
                    opacity=0.10
                )
            )

    # ======================================================
    # SLOTS
    # ======================================================
    if show_slots and not slot_df.empty:
        for pad in slot_df["Pad Name"].dropna().unique():

            pad_df = slot_df[
                slot_df["Pad Name"].astype(str) == str(pad)
            ]

            fig.add_trace(
                go.Scatter(
                    x=pad_df["Plot X"],
                    y=pad_df["Plot Y"],
                    mode="markers+text",
                    text=pad_df["Slot"],
                    textposition="top right",
                    marker=dict(
                        size=12,
                        symbol="square",
                        color=[
                            resolve_display_color(
                                r,
                                color_type="slot",
                                pad_colors=pad_colors
                            )
                            for _, r in pad_df.iterrows()
                        ]
                    ),
                    textfont=dict(
                        color=pad_colors.get(
                            pad,
                            "#1f77b4"
                        ),
                        size=11
                    ),
                    customdata=pad_df.apply(
                        lambda r: build_surface_hover(
                            r,
                            "Planned Slot",
                            show_well=False,
                            show_slot=True
                        ),
                        axis=1
                    ),
                    hovertemplate="%{customdata}",
                    name=f"{pad} Slots"
                )
            )

    # ======================================================
    # WELLS
    # ======================================================
    if show_surface and df_manual is not None and not df_manual.empty:

        df = apply_offsets_to_wells(df_manual)

        for well in df["Well"].dropna().unique():

            well_df = df[
                df["Well"].astype(str) == str(well)
            ]

            fig.add_trace(
                go.Scatter(
                    x=well_df["Plot X"],
                    y=well_df["Plot Y"],
                    mode="markers+text",
                    text=well_df["Well"],
                    textposition="bottom center",
                    marker=dict(
                        size=15,
                        symbol="circle",
                        color=[
                            resolve_display_color(
                                r,
                                color_type="well",
                                pad_colors=pad_colors
                            )
                            for _, r in well_df.iterrows()
                        ]
                    ),
                    customdata=well_df.apply(
                        lambda r: build_surface_hover(
                            r,
                            "Actual Well",
                            show_well=True,
                            show_slot=False,
                            trajectory_name=r.get(
                                "Trajectory",
                                ""
                            )
                        ),
                        axis=1
                    ),
                    hovertemplate="%{customdata}",
                    name=f"{well} Well"
                )
            )

    fig.update_layout(
        height=900,
        title="🗺 Surface Coordinate Map | PAD + SLOT + WELL",
        xaxis_title="X / Longitude / Easting",
        yaxis_title="Y / Latitude / Northing",
        yaxis_scaleanchor="x",
        legend_title="Surface Layers"
    )

    return fig

# REAL MAP OVERLAY (UPGRADED)
def plot_real_map_overlay(
    df_slots,
    df_manual,
    df_trajectory,
    map_style="carto-darkmatter",
    ref_lat=0.0,
    ref_lon=0.0,
    show_pads=True,
    show_boundaries=True,
    show_wells=True,
    show_trajectories=True
):
    fig = go.Figure()
    slot_geo = pd.DataFrame()
    manual_geo = pd.DataFrame()

    # =====================================================
    # WELL GEO RESOLUTION
    # =====================================================
    def build_manual_geo(df_manual, ref_lat, ref_lon):
        if df_manual is None or df_manual.empty:
            return pd.DataFrame()

        df = df_manual.copy()
        coords = []

        for _, r in df.iterrows():
            pad_ref = get_pad_reference(r.get("Pad Name"))

            if pad_ref is None:
                coords.append((None, None))
                continue

            existing_lat = pd.to_numeric(
                r.get("Latitude", np.nan),
                errors="coerce"
            )

            existing_lon = pd.to_numeric(
                r.get("Longitude", np.nan),
                errors="coerce"
            )

            if is_valid_coord(existing_lat, existing_lon):
                lat = float(existing_lat)
                lon = float(existing_lon)

            else:
                lat, lon = resolve_well_coordinates(
                    r,
                    pad_ref.get("Latitude", 0.0),
                    pad_ref.get("Longitude", 0.0)
                )

            coords.append((lat, lon))

        df["Latitude"] = [
            c[0] if c else None
            for c in coords
        ]

        df["Longitude"] = [
            c[1] if c else None
            for c in coords
        ]

        return df

    # =====================================================
    # PAD COLORS
    # =====================================================
    pad_colors = get_pad_color_map(
        st.session_state.get(
            "pad_config_df",
            pd.DataFrame()
        )
    )

    # =====================================================
    # SLOT GEO
    # =====================================================
    if df_slots is not None and not df_slots.empty:
        slot_geo = cached_convert_pad_slots(df_slots)

    # ==========================================
    # HELPER → HEX to RGBA
    # ==========================================
    def hex_to_rgba(hex_color, alpha=0.12):
        """
        Convert hex (#RRGGBB or #RGB) to rgba(r,g,b,a)
        alpha = 0.0 → transparent
        alpha = 1.0 → solid
        """
        if not hex_color:
            hex_color = "#1f77b4"

        hex_color = str(hex_color).strip().lstrip("#")

        # support short hex (#RGB)
        if len(hex_color) == 3:
            hex_color = "".join([c * 2 for c in hex_color])

        try:
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
        except:
            r, g, b = 31, 119, 180  # default plotly blue

        return f"rgba({r},{g},{b},{alpha})"
    
    # =====================================================
    # PAD BOUNDARIES (REAL MAP)
    # =====================================================
    if (
        show_boundaries
        and slot_geo is not None
        and not slot_geo.empty
    ):

        for pad in slot_geo["Pad Name"].dropna().unique():

            pad_df = slot_geo[
                slot_geo["Pad Name"].astype(str)
                == str(pad)
            ].copy()

            if pad_df.empty:
                continue

            lat_vals = pd.to_numeric(
                pad_df["Latitude"],
                errors="coerce"
            ).dropna()

            lon_vals = pd.to_numeric(
                pad_df["Longitude"],
                errors="coerce"
            ).dropna()

            if lat_vals.empty or lon_vals.empty:
                continue

            # Dynamic margin from slot spacing
            unique_lat = sorted(lat_vals.unique())
            unique_lon = sorted(lon_vals.unique())

            lat_spacing = (
                min([
                    abs(unique_lat[i+1] - unique_lat[i])
                    for i in range(len(unique_lat)-1)
                ])
                if len(unique_lat) > 1
                else 0.00045
            )

            lon_spacing = (
                min([
                    abs(unique_lon[i+1] - unique_lon[i])
                    for i in range(len(unique_lon)-1)
                ])
                if len(unique_lon) > 1
                else 0.00045
            )

            lat_margin = lat_spacing * 0.5
            lon_margin = lon_spacing * 0.5

            min_lat = lat_vals.min() - lat_margin
            max_lat = lat_vals.max() + lat_margin
            min_lon = lon_vals.min() - lon_margin
            max_lon = lon_vals.max() + lon_margin

            boundary_lats = [
                min_lat,
                min_lat,
                max_lat,
                max_lat,
                min_lat
            ]

            boundary_lons = [
                min_lon,
                max_lon,
                max_lon,
                min_lon,
                min_lon
            ]

            boundary_color = pad_colors.get(
                pad,
                "#1f77b4"
            )

            fig.add_trace(
                go.Scattermap(
                    lat=boundary_lats,
                    lon=boundary_lons,
                    mode="lines",
                    fill="toself",

                    # LINE tetap solid
                    line=dict(
                        width=3,
                        color=boundary_color
                    ),

                    # FILL opacity hanya area
                    fillcolor=hex_to_rgba(
                        boundary_color,
                        alpha=0.08   # <-- atur disini
                    ),

                    # HAPUS opacity global
                    name=f"{pad} Boundary",

                    hovertemplate=(
                        f"<b>{pad} Boundary</b>"
                        "<extra></extra>"
                    )
                )
            )

    # =====================================================
    # PAD SLOTS
    # =====================================================
    if (
        show_pads
        and slot_geo is not None
        and not slot_geo.empty
    ):

        for pad in slot_geo["Pad Name"].unique():

            pad_df = slot_geo[
                slot_geo["Pad Name"] == pad
            ]

            fig.add_trace(
                go.Scattermap(
                    lat=pad_df["Latitude"],
                    lon=pad_df["Longitude"],
                    mode="markers+text",
                    text=pad_df["Slot"],
                    textposition="top right",
                    textfont=dict(
                        color=pad_colors.get(
                            pad,
                            "#1f77b4"
                        ),
                        size=14
                    ),
                    marker=dict(
                        size=14,
                        symbol="circle",
                        color=[
                            resolve_display_color(
                                r,
                                color_type="slot",
                                pad_colors=pad_colors
                            )
                            for _, r in pad_df.iterrows()
                        ]
                    ),
                    customdata=pad_df.apply(
                        lambda r: build_geo_hover(
                            r,
                            "Planned Slot",
                            show_well=False,
                            show_slot=True
                        ),
                        axis=1
                    ),
                    hovertemplate="%{customdata}",
                    name=f"{pad} Planned Slots"
                )
            )

    # =====================================================
    # WELLS (FIXED TEXT COLOR MATCH WITH MARKER COLOR)
    # =====================================================
    if (
        show_wells
        and df_manual is not None
        and not df_manual.empty
    ):

        manual_geo = build_manual_geo(
            df_manual,
            ref_lat,
            ref_lon
        )

        for well in manual_geo["Well"].dropna().unique():

            well_df = manual_geo[
                manual_geo["Well"].astype(str)
                == str(well)
            ].copy()

            if well_df.empty:
                continue

            # ---------------------------------------------
            # PRIMARY WELL COLOR
            # Use first row as representative color
            # ---------------------------------------------
            primary_row = well_df.iloc[0]

            well_text_color = resolve_display_color(
                primary_row,
                color_type="well",
                pad_colors=pad_colors
            )

            fig.add_trace(
                go.Scattermap(
                    lat=well_df["Latitude"],
                    lon=well_df["Longitude"],
                    mode="markers+text",

                    # ---------------------------------
                    # TEXT
                    # ---------------------------------
                    text=well_df["Well"],
                    textposition="bottom right",
                    textfont=dict(
                        color=well_text_color,
                        size=16
                    ),

                    # ---------------------------------
                    # MARKER
                    # ---------------------------------
                    marker=dict(
                        size=18,
                        symbol="circle",
                        color=[
                            resolve_display_color(
                                r,
                                color_type="well",
                                pad_colors=pad_colors
                            )
                            for _, r in well_df.iterrows()
                        ]
                    ),

                    # ---------------------------------
                    # HOVER
                    # ---------------------------------
                    customdata=well_df.apply(
                        lambda r: build_geo_hover(
                            r,
                            "Actual Wellhead",
                            show_well=True,
                            show_slot=False,
                            trajectory_name=r.get(
                                "Trajectory",
                                ""
                            )
                        ),
                        axis=1
                    ),

                    hovertemplate="%{customdata}",

                    name=f"{well} Active Well"
                )
            )

    # =====================================================
    # TRAJECTORIES
    # =====================================================
    if show_trajectories:
        traj_df = cached_extract_trajectory(df_trajectory, manual_geo)
        if not traj_df.empty:
            if "Latitude" not in traj_df.columns or "Longitude" not in traj_df.columns:
                if "y" in traj_df.columns:
                    traj_df["Offset Y"] = traj_df["y"]
                if "x" in traj_df.columns:
                    traj_df["Offset X"] = traj_df["x"]
                traj_df = convert_local_to_latlon(traj_df, ref_lat, ref_lon)

            if "Well" in traj_df.columns:
                well_color_lookup = {}
                if df_manual is not None and not df_manual.empty:
                    for _, r in df_manual.iterrows():
                        well_name = str(r.get("Well", "")).strip()
                        if well_name != "":
                            well_color_lookup[well_name] = r

                trajectory_to_well = {}
                if df_manual is not None and not df_manual.empty:
                    trajectory_to_well = dict(
                        zip(
                            df_manual["Trajectory"].astype(str),
                            df_manual["Well"].astype(str)
                        )
                    )

                for well in traj_df["Well"].dropna().unique():
                    well_path = traj_df[
                        traj_df["Well"].astype(str) == str(well)]
                    resolved_well = trajectory_to_well.get(
                        str(well),
                        str(well)
                    )

                    traj_meta = well_color_lookup.get(
                        str(resolved_well),
                        {}
                    )
                    fig.add_trace(
                        go.Scattermap(
                            lat=well_path["Latitude"],
                            lon=well_path["Longitude"],
                            mode="lines",
                            line=dict(
                                width=3,
                                color=resolve_display_color(
                                    traj_meta,
                                    color_type="trajectory",
                                    pad_colors=pad_colors
                                )
                            ),
                            customdata=np.array([
                                [
                                    str(well),
                                    str(
                                        trajectory_to_well.get(
                                            str(well),
                                            str(well)
                                        )
                                    ),
                                    md if "md" in well_path.columns else 0,
                                    tvd if "tvd" in well_path.columns else 0
                                ]
                                for md, tvd in zip(
                                    well_path["md"] if "md" in well_path.columns else [0] * len(well_path),
                                    well_path["tvd"] if "tvd" in well_path.columns else [0] * len(well_path)
                                )
                            ]),

                            hovertemplate=(
                                "<b>Trajectory Path</b><br>"
                                "Trajectory: <b>%{customdata[0]}</b><br>"
                                "Well: <b>%{customdata[1]}</b><br>"
                                "MD: %{customdata[2]:,.2f} m<br>"
                                "TVD: %{customdata[3]:,.2f} m<br>"
                                "Lat: %{lat:.6f}<br>"
                                "Lon: %{lon:.6f}<br>"
                                "<extra></extra>"
                            ),
                            name=f"{well} Trajectory"
                        )
                    )

    # =====================================================
    # MAP CENTER
    # =====================================================
    center_lat, center_lon = get_map_center(
        slot_geo,
        manual_geo,
        pd.DataFrame(),
        ref_lat,
        ref_lon
    )

    fig.update_layout(
        height=900,
        map=dict(
            style=map_style,
            center=dict(
                lat=center_lat,
                lon=center_lon
            ),
            zoom=14
        ),
        margin=dict(
            l=0,
            r=0,
            t=50,
            b=0
        ),
        title="🌍 Real Map Overlay | PAD + Boundaries + Wells + Trajectories"
    )

    return fig

def add_new_well():
    required_columns = [
        "Well",
        "Trajectory",
        "Pad Name",
        "Coord Mode",
        "Easting",
        "Northing",
        "Local X",
        "Local Y",
        "Latitude",
        "Longitude",
        "KB Elevation",
        "Field",
        "Platform",
        "Well Color",
        "Trajectory Color",
        "Comment",
        "Delete",
    ]

    if "pad_manual_metadata" not in st.session_state:
        st.session_state.pad_manual_metadata = pd.DataFrame(columns=required_columns)

    df = st.session_state.pad_manual_metadata.copy()

    # ensure columns exist
    for col in required_columns:
        if col not in df.columns:
            df[col] = False if col == "Delete" else ""

    well_name = str(st.session_state.get("new_well_name", "WELL-01")).strip()
    if well_name == "":
        well_name = "WELL"

    existing_wells = df["Well"].astype(str).tolist() if not df.empty else []
    final_name = well_name

    if final_name in existing_wells:
        suffix = 2
        while f"{well_name}-{suffix}" in existing_wells:
            suffix += 1
        final_name = f"{well_name}-{suffix}"

    coord_type = st.session_state.get("well_coordinate", "Local XY")
    selected_traj = st.session_state.get("selected_trajectory", "")
    selected_pad = st.session_state.get("selected_well_pad", "")

    if coord_type == "UTM":
        easting = float(st.session_state.get("well_easting", 0.0))
        northing = float(st.session_state.get("well_northing", 0.0))

        local_x = 0.0
        local_y = 0.0
        lat = float(st.session_state.get("well_lat", 0.0))
        lon = float(st.session_state.get("well_lon", 0.0))

    elif coord_type == "Local XY":
        local_x = float(st.session_state.get("well_local_x", 0.0))
        local_y = float(st.session_state.get("well_local_y", 0.0))

        pad_ref = get_pad_reference(selected_pad)

        if pad_ref is not None:
            pad_lat = float(pad_ref.get("Latitude", 0.0))
            pad_lon = float(pad_ref.get("Longitude", 0.0))

            lon_scale = max(1e-6, 111320.0 * np.cos(np.radians(pad_lat)))

            lat = pad_lat + (local_y / 111320.0)
            lon = pad_lon + (local_x / lon_scale)

        else:
            lat, lon = 0.0, 0.0

        easting = 0.0
        northing = 0.0

    else:  # Lat/Lon
        easting = 0.0
        northing = 0.0
        local_x = 0.0
        local_y = 0.0

        lat = float(st.session_state.get("well_lat", 0.0))
        lon = float(st.session_state.get("well_lon", 0.0))

    new_row = {
        "Well": final_name,
        "Trajectory": selected_traj,
        "Pad Name": selected_pad,
        "Coord Mode": coord_type,
        "Easting": easting,
        "Northing": northing,
        "Local X": local_x,
        "Local Y": local_y,
        "Latitude": lat,
        "Longitude": lon,
        "KB Elevation": 0.0,
        "Field": "",
        "Platform": "",
        "Comment": "",
        "Well Color": st.session_state.get("well_color", ""),
        "Trajectory Color": st.session_state.get("trajectory_color", ""),
        "Delete": False
    }

    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    st.session_state.pad_manual_metadata = df


def delete_selected_wells():
    if "pad_manual_metadata" not in st.session_state:
        return
    df = st.session_state.pad_manual_metadata.copy()
    if df.empty:
        return
    if "Delete" not in df.columns:
        df["Delete"] = False
    df = df[~df["Delete"].fillna(False)].reset_index(drop=True)
    if "Delete" in df.columns:
        df["Delete"] = False
    st.session_state.pad_manual_metadata = df

def clear_all_wells():
    st.session_state.pad_manual_metadata = pd.DataFrame(
        columns=[
            "Well",
            "Trajectory",
            "Pad Name",
            "Coord Mode",
            "Easting",
            "Northing",
            "Local X",
            "Local Y",
            "Latitude",
            "Longitude",
            "KB Elevation",
            "Field",
            "Platform",
            "Comment",
            "Well Color",
            "Trajectory Color",
            "Delete"
        ]
    )

def initialize_pad_config():
    if "pads_cleared" not in st.session_state:
        st.session_state.pads_cleared = False

    if "pad_config_initialized" not in st.session_state:
        st.session_state.pad_config_initialized = False
    if "pad_config_df" not in st.session_state:


        if not st.session_state.pad_config_initialized:
            st.session_state.pad_config_df = pd.DataFrame(
                columns=[
                        "Pad Name",
                        "Slots",
                        "Coord Mode",
                        "Layout",
                        "Slot Prefix",
                        "Slot Start",
                        "Spacing X",
                        "Spacing Y",
                        "Easting",
                        "Northing",
                        "Zone",
                        "Latitude",
                        "Longitude",
                        "Local X",
                        "Local Y",
                        "Show Pad",
                        "Pad Color",
                        "Delete"
                ]
            )
            st.session_state.pad_config_initialized = True

        elif st.session_state.pads_cleared:
            st.session_state.pad_config_df = pd.DataFrame(
                columns=[
                        "Pad Name",
                        "Slots",
                        "Coord Mode",
                        "Layout",
                        "Slot Prefix",
                        "Slot Start",
                        "Spacing X",
                        "Spacing Y",
                        "Easting",
                        "Northing",
                        "Zone",
                        "Latitude",
                        "Longitude",
                        "Local X",
                        "Local Y",
                        "Show Pad",
                        "Pad Color",
                        "Delete"
                ]
            )

        else:
            st.session_state.pad_config_df = pd.DataFrame(
                columns=[
                    "Pad Name",
                    "Slots",
                    "Slot Prefix",
                    "Slot Start",
                    "Spacing X",
                    "Spacing Y",
                    "Layout",
                    "Origin X",
                    "Origin Y",
                    "Show Pad",
                    "Pad Color",
                    "Delete"
                ]
            )


def add_new_pad():
    initialize_pad_config()

    st.session_state.pads_cleared = False
    existing = st.session_state.pad_config_df.copy()

    coord_mode_pad = st.session_state.get("coord_mode_pad", "Local XY")
    anchor_x = float(st.session_state.get("pad_anchor_x", 0.0))
    anchor_y = float(st.session_state.get("pad_anchor_y", 0.0))
    anchor_lat = float(st.session_state.get("pad_anchor_lat", 0.0))
    anchor_lon = float(st.session_state.get("pad_anchor_lon", 0.0))
    utm_zone = st.session_state.get("pad_utm_zone","")
    user_pad_name = str(st.session_state.get("pad_name", "Pad-A")).strip()

    if user_pad_name == "":
        user_pad_name = "Pad Name"

    existing_names = (
        existing["Pad Name"].astype(str).tolist()
        if not existing.empty
        else []
    )

    final_pad_name = user_pad_name
    if final_pad_name in existing_names:
        suffix = 2
        while f"{user_pad_name}-{suffix}" in existing_names:
            suffix += 1

        final_pad_name = f"{user_pad_name}-{suffix}"
    selected_layout = st.session_state.get("pad_orientation", "Grid")
    new_row = pd.DataFrame([{
        "Pad Name": final_pad_name,
        "Pad Color": st.session_state.get("pad_color", ""),
        "Slots": int(st.session_state.get("pad_slots", 8)),
        "Coord Mode": coord_mode_pad,
        "Layout": selected_layout,

        "Slot Prefix": str(
            st.session_state.get(
                "pad_slot_prefix",
                f"SLOT_{final_pad_name}"
            )
        ).strip(),

        "Slot Start": int(
            st.session_state.get(
                "pad_slot_start",
                1
            )
        ),

        "Spacing X": float(st.session_state.get("pad_spacing_x", 50.0)),
        "Spacing Y": float(st.session_state.get("pad_spacing_y", 50.0)),
        "Easting": anchor_x if coord_mode_pad == "UTM" else 0.0,
        "Northing": anchor_y if coord_mode_pad == "UTM" else 0.0,
        "Zone": utm_zone,
        "Latitude": anchor_lat if coord_mode_pad == "Lat/Lon" else 0.0,
        "Longitude": anchor_lon if coord_mode_pad == "Lat/Lon" else 0.0,
        "Local X": anchor_x if coord_mode_pad == "Local XY" else 0.0,
        "Local Y": anchor_y if coord_mode_pad == "Local XY" else 0.0,
        "Show Pad": True,
        "Delete": False
    }])
    st.session_state.pad_config_df = pd.concat([existing, new_row], ignore_index=True)


def clear_all_pads():
    st.session_state.pads_cleared = True
    st.session_state.pad_config_df = pd.DataFrame(
        columns=[
            "Pad Name",
            "Slots",
            "Coord Mode",
            "Layout",
            "Slot Prefix",
            "Slot Start",
            "Spacing X",
            "Spacing Y",
            "Easting",
            "Northing",
            "Zone",
            "Latitude",
            "Longitude",
            "Local X",
            "Local Y",
            "Show Pad",
            "Pad Color",
            "Delete"
        ]
    )
    st.session_state.pad_manual_metadata = pd.DataFrame(
        columns=[
            "Pad Name",
            "Slots",
            "Coord Mode",
            "Layout",
            "Slot Prefix",
            "Slot Start",
            "Spacing X",
            "Spacing Y",
            "Easting",
            "Northing",
            "Zone",
            "Latitude",
            "Longitude",
            "Local X",
            "Local Y",
            "Show Pad",
            "Pad Color",
            "Delete"
        ]
    )
    st.session_state.pad_map_report = None

def delete_selected_pads():
    if "pad_config_df" not in st.session_state:
        return

    df = st.session_state.pad_config_df.copy()
    if df.empty:
        return
    if "Delete" not in df.columns:
        df["Delete"] = False
    remaining_df = df[~df["Delete"].fillna(False)].reset_index(drop=True)
    if remaining_df.empty:
        clear_all_pads()
        return

    remaining_df["Delete"] = False
    st.session_state.pad_config_df = remaining_df

def resolve_well_coordinates(row, pad_anchor_lat, pad_anchor_lon):
    coord_type = row.get("Coord Mode", "Local XY")

    if pad_anchor_lat is None or pad_anchor_lon is None:
        pad_anchor_lat = 0.0
        pad_anchor_lon = 0.0

    if coord_type == "Lat/Lon":
        lat = row.get("Latitude")
        lon = row.get("Longitude")

        if is_valid_coord(lat, lon):
            return float(lat), float(lon)
        return None, None

    elif coord_type == "UTM":
        lat, lon = utm_to_latlon(
            row.get("Offset X", 0),
            row.get("Offset Y", 0),
            row.get("Zone Number", 0),
            row.get("Zone Letter", "N")
        )
        return lat, lon

    else:
        pad_ref = get_pad_reference(row.get("Pad Name"))

        if pad_ref is None:
            return None, None

        pad_lat = float(pad_ref.get("Latitude", 0.0))
        pad_lon = float(pad_ref.get("Longitude", 0.0))

        offset_x = float(row.get("Local X", 0.0))
        offset_y = float(row.get("Local Y", 0.0))

        lon_scale = max(1e-6, 111320.0 * np.cos(np.radians(pad_lat)))

        lat = pad_lat + (offset_y / 111320.0)
        lon = pad_lon + (offset_x / lon_scale)

        return lat, lon
    
def extract_loaded_wells(df_trajectory):
    loaded_wells = []

    if df_trajectory is None:
        return loaded_wells

    # Case 1: Dict of trajectories
    if isinstance(df_trajectory, dict):
        loaded_wells = list(df_trajectory.keys())

    # Case 2: DataFrame
    elif isinstance(df_trajectory, pd.DataFrame):

        if "Well" in df_trajectory.columns:
            loaded_wells = (
                df_trajectory["Well"]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )

        elif "well_name" in df_trajectory.columns:
            loaded_wells = (
                df_trajectory["well_name"]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )
        else:
            loaded_wells = ["Trajectory-1"]
    else:
        try:
            loaded_wells = list(df_trajectory.keys())
        except:
            loaded_wells = ["Trajectory-1"]

    return loaded_wells

def generate_pad_slots(
    pad_name,
    num_slots,
    spacing_x,
    spacing_y,
    orientation,
    origin_x,
    origin_y,
    pad_slot_prefix="SLOT",
    pad_slot_start=1
):
    rows = []

    pad_slot_prefix = str(pad_slot_prefix).strip()
    if pad_slot_prefix == "":
        pad_slot_prefix = "SLOT"

    try:
        pad_slot_start = int(pad_slot_start)
    except:
        pad_slot_start = 1

    for i in range(int(num_slots)):

        if orientation == "East-West":
            x = origin_x + (i * spacing_x)
            y = origin_y

        elif orientation == "North-South":
            x = origin_x
            y = origin_y + (i * spacing_y)

        elif orientation == "Grid":
            cols = int(np.ceil(np.sqrt(num_slots)))
            row = i // cols
            col = i % cols

            x = origin_x + (col * spacing_x)
            y = origin_y + (row * spacing_y)

        else:
            x = origin_x + (i * spacing_x)
            y = origin_y

        # FIXED
        slot_number = pad_slot_start + i

        rows.append({
            "Pad Name": pad_name,
            "Slot": f"{pad_slot_prefix}-{slot_number}",
            "Slot Prefix": pad_slot_prefix,
            "Slot Start": pad_slot_start,
            "Offset X": round(x, 2),
            "Offset Y": round(y, 2),
        })

    return pd.DataFrame(rows)


def validate_slot_spacing(df, min_spacing):
    issues = []
    for i in range(len(df)):
        for j in range(i + 1, len(df)):

            dx = df.iloc[i]["Offset X"] - df.iloc[j]["Offset X"]
            dy = df.iloc[i]["Offset Y"] - df.iloc[j]["Offset Y"]

            dist = np.sqrt(dx**2 + dy**2)

            if dist < min_spacing:
                issues.append({
                    "Slot A": df.iloc[i]["Slot"],
                    "Slot B": df.iloc[j]["Slot"],
                    "Distance": round(dist, 2),
                    "Severity": "HIGH"
                })

    return pd.DataFrame(issues)

def generate_multi_pad_slots(pad_config_df):
    empty_columns = [
        "Pad Name",
        "Pad Color",
        "Slot",
        "Slot Prefix",
        "Slot Start",
        "Offset X",
        "Offset Y",
        "Coord Mode",
        "Pad Latitude",
        "Pad Longitude",
        "Pad Easting",
        "Pad Northing",
        "Pad Local X",
        "Pad Local Y",
        "Zone"
    ]

    all_pads = []

    if pad_config_df is None or pad_config_df.empty:
        return pd.DataFrame(columns=empty_columns)

    required_defaults = {
        "Pad Name": "Pad",
        "Slots": 0,
        "Coord Mode": "Local XY",
        "Layout": "Grid",
        "Spacing X": 50.0,
        "Spacing Y": 50.0,
        "Latitude": 0.0,
        "Longitude": 0.0,
        "Easting": 0.0,
        "Northing": 0.0,
        "Local X": 0.0,
        "Local Y": 0.0,
        "Zone": "",
        "Show Pad": True
    }

    df = pad_config_df.copy()

    for col, default_val in required_defaults.items():
        if col not in df.columns:
            df[col] = default_val

    for _, row in df.iterrows():

        try:
            visible = bool(row.get("Show Pad", True))
        except:
            visible = True

        if not visible:
            continue

        pad_name = str(row.get("Pad Name", "Pad")).strip()

        if pad_name == "":
            pad_name = "Pad"

        try:
            num_slots = int(
                pd.to_numeric(
                    row.get("Slots", 0),
                    errors="coerce"
                )
            )
        except:
            num_slots = 0

        if num_slots <= 0:
            continue

        try:
            spacing_x = float(
                pd.to_numeric(
                    row.get("Spacing X", 50.0),
                    errors="coerce"
                )
            )
        except:
            spacing_x = 50.0

        try:
            spacing_y = float(
                pd.to_numeric(
                    row.get("Spacing Y", 50.0),
                    errors="coerce"
                )
            )
        except:
            spacing_y = 50.0

        raw_layout = str(row.get("Layout", "Grid")).strip()

        valid_layouts = {
            "East-West": "East-West",
            "North-South": "North-South",
            "Grid": "Grid"
        }
        layout = valid_layouts.get(raw_layout, "Grid")
        try:
            pad_df = generate_pad_slots(
                pad_name=pad_name,
                num_slots=num_slots,
                spacing_x=spacing_x,
                spacing_y=spacing_y,
                orientation=layout,
                origin_x=0.0,
                origin_y=0.0,

                # IMPORTANT FIX
                pad_slot_prefix=str(
                    row.get(
                        "Slot Prefix",
                        f"SLOT_{pad_name}"
                    )
                ),

                pad_slot_start=int(
                    pd.to_numeric(
                        row.get("Slot Start", 1),
                        errors="coerce"
                    )
                )
            )

        except Exception as e:
            st.warning(f"Failed generating slots for {pad_name}: {e}")
            continue
        for col in empty_columns:
            if col not in pad_df.columns:
                pad_df[col] = np.nan

        pad_df["Coord Mode"] = row.get("Coord Mode", "Local XY")
        pad_df["Pad Latitude"] = pd.to_numeric(row.get("Latitude", 0.0), errors="coerce")
        pad_df["Pad Longitude"] = pd.to_numeric(row.get("Longitude", 0.0), errors="coerce")
        pad_df["Pad Easting"] = pd.to_numeric(row.get("Easting", 0.0), errors="coerce")
        pad_df["Pad Northing"] = pd.to_numeric(row.get("Northing", 0.0), errors="coerce")
        pad_df["Pad Local X"] = pd.to_numeric(row.get("Local X", 0.0), errors="coerce")
        pad_df["Pad Local Y"] = pd.to_numeric(row.get("Local Y", 0.0), errors="coerce")
        pad_df["Zone"] = str(row.get("Zone", ""))
        pad_df["Pad Color"] = str(row.get("Pad Color", "")).strip()
        pad_df["Slot Color"] = str(row.get("Pad Color", "")).strip()
        pad_df = pad_df[empty_columns]
        all_pads.append(pad_df)

    if len(all_pads) > 0:

        return pd.concat(
            all_pads,
            ignore_index=True
        )
    return pd.DataFrame(columns=empty_columns)

def build_pad_boundaries(df_slots):
    boundaries = []

    if df_slots.empty:
        return boundaries

    for pad in df_slots["Pad Name"].unique():
        pad_df = df_slots[df_slots["Pad Name"] == pad]

        xmin = pad_df["Offset X"].min()
        xmax = pad_df["Offset X"].max()
        ymin = pad_df["Offset Y"].min()
        ymax = pad_df["Offset Y"].max()

        boundaries.append({
            "Pad Name": pad,
            "x": [xmin, xmax, xmax, xmin, xmin],
            "y": [ymin, ymin, ymax, ymax, ymin]
        })
    return boundaries

def build_surface_pad_boundaries(slot_df):
    boundaries = []

    if slot_df is None or slot_df.empty:
        return boundaries

    required_cols = ["Plot X", "Plot Y", "Pad Name"]
    for col in required_cols:
        if col not in slot_df.columns:
            return boundaries

    for pad in slot_df["Pad Name"].dropna().unique():

        pad_points = slot_df[
            slot_df["Pad Name"].astype(str) == str(pad)
        ].copy()

        if pad_points.empty:
            continue

        x_vals = pd.to_numeric(
            pad_points["Plot X"],
            errors="coerce"
        ).dropna()

        y_vals = pd.to_numeric(
            pad_points["Plot Y"],
            errors="coerce"
        ).dropna()

        if x_vals.empty or y_vals.empty:
            continue

        # ==========================================
        # Dynamic pad margin based on slot spacing
        # ==========================================
        unique_x = sorted(x_vals.unique())
        unique_y = sorted(y_vals.unique())

        if len(unique_x) > 1:
            spacing_x = min(
                [
                    abs(unique_x[i+1] - unique_x[i])
                    for i in range(len(unique_x)-1)
                ]
            )
        else:
            spacing_x = 50

        if len(unique_y) > 1:
            spacing_y = min(
                [
                    abs(unique_y[i+1] - unique_y[i])
                    for i in range(len(unique_y)-1)
                ]
            )
        else:
            spacing_y = 50

        pad_margin_x = spacing_x * 0.1
        pad_margin_y = spacing_y * 0.1

        xmin = x_vals.min() - pad_margin_x
        xmax = x_vals.max() + pad_margin_x
        ymin = y_vals.min() - pad_margin_y
        ymax = y_vals.max() + pad_margin_y

        boundaries.append({
            "Pad Name": pad,
            "x": [xmin, xmax, xmax, xmin, xmin],
            "y": [ymin, ymin, ymax, ymax, ymin]
        })

    return boundaries


def resolve_display_color(row, color_type="well", pad_colors=None):
    if pad_colors is None:
        pad_colors = {}

    pad_name = str(row.get("Pad Name", "")).strip()
    if color_type == "slot":

        slot_color = str(
            row.get("Slot Color", "")
        ).strip()

        if slot_color != "":
            return slot_color

        return pad_colors.get(
            pad_name,
            "#1f77b4"
        )

    elif color_type == "well":

        well_color = str(row.get("Well Color", "")).strip()
        if well_color != "":
            return well_color

        return pad_colors.get(pad_name, "#1f77b4")

    elif color_type == "trajectory":
        traj_color = str(row.get("Trajectory Color", "")).strip()
        if traj_color != "":
            return traj_color

        well_color = str(row.get("Well Color", "")).strip()
        if well_color != "":
            return well_color

        return pad_colors.get(pad_name, "#1f77b4")
    return "#1f77b4"

def plot_pad_map(
    df_slots,
    df_manual=None,
    show_slots=True,
    show_boundaries=True
):
    fig = go.Figure()
    pad_colors = get_pad_color_map(
        st.session_state.get(
            "pad_config_df",
            pd.DataFrame()
        )
    )
    st.session_state.pad_color_map = pad_colors

    if show_boundaries:
        boundaries = build_pad_boundaries(df_slots)
        if show_boundaries:
            boundaries = build_pad_boundaries(df_slots)

            for boundary in boundaries:
                boundary_color = pad_colors.get(
                    boundary["Pad Name"],
                    "#1f77b4"
                )
                fig.add_trace(
                    go.Scatter(
                        x=boundary["x"],
                        y=boundary["y"],
                        mode="lines",
                        fill="toself",
                        name=f'{boundary["Pad Name"]} Boundary',
                        line=dict(color=boundary_color, width=3),
                        fillcolor=boundary_color,
                        opacity=0.12
                    )
                )

    # PLANNED SLOTS
    if show_slots and not df_slots.empty:
        for pad in df_slots["Pad Name"].unique():

            pad_df = df_slots[
                df_slots["Pad Name"] == pad
            ]

            fig.add_trace(
                go.Scatter(
                    x=pad_df["Offset X"],
                    y=pad_df["Offset Y"],
                    mode="markers+text",
                    text=pad_df["Slot"],
                    textposition="top right",

                    textfont=dict(
                        color=pad_colors.get(
                            pad,
                            "#b41f1f"
                        ),
                        size=12
                    ),

                    marker=dict(
                        size=14,
                        symbol="square",
                        color=[
                            resolve_display_color(
                                r,
                                color_type="slot",
                                pad_colors=pad_colors
                            )
                            for _, r in pad_df.iterrows()
                        ]
                    ),

                    customdata=pad_df.apply(
                        lambda r: build_geo_hover(
                            r,
                            "Planned Slot",
                            show_well=False,
                            show_slot=True
                        ),
                        axis=1
                    ),

                    hovertemplate="%{customdata}",
                    name=f"{pad} Planned Slots"
                )
            )

    fig.update_layout(
        height=850,
        xaxis_title="Offset X",
        yaxis_title="Offset Y",
        title="Multi-Pad Factory Layout | Planned Map",
        yaxis_scaleanchor="x",
        legend_title="Map Layers"
    )

    return fig

def normalize(lat=None, lon=None, x=None, y=None):
    if lat is not None and lon is not None:
        return lat, lon
    if x is not None and y is not None:
        return y * 0.00001, x * 0.00001
    return 0.0, 0.0


# MAIN TAB (UPGRADED UI)
def render_pad_map_tab(df_trajectory):

    st.title("🏭 Pad Factory Planning System")

    loaded_wells = extract_loaded_wells(df_trajectory)
    manual_df = None

    initialize_pad_config()

    # ================================
    # INIT PAD + WELL STATE
    # ================================
    if "pad_manual_metadata" not in st.session_state:
        st.session_state.pad_manual_metadata = pd.DataFrame(
            columns=[
                "Well",
                "Trajectory",
                "Pad Name",
                "Coord Mode",
                "Easting",
                "Northing",
                "Local X",
                "Local Y",
                "Latitude",
                "Longitude",
                "KB Elevation",
                "Field",
                "Platform",
                "Well Color",
                "Trajectory Color",
                "Comment",
                "Delete"
            ]
        )

        st.session_state.pad_manual_metadata["Comment"] = ""
        st.session_state.pad_manual_metadata["Comment"] = (
            st.session_state.pad_manual_metadata["Comment"]
            .astype(str)
        )

    # HEADER METRICS
    if "pad_color_map" not in st.session_state:
        st.session_state.pad_color_map = {}

    df_slots = generate_multi_pad_slots(
        st.session_state.pad_config_df
    )

    # GLOBAL MAP REFERENCE
    ref_lat = 0.0
    ref_lon = 0.0

    pad_cfg = st.session_state.get("pad_config_df", pd.DataFrame())

    if not pad_cfg.empty:

        # PRIORITY 1 → Lat/Lon pad
        latlon_pad = pad_cfg[
            pad_cfg["Coord Mode"] == "Lat/Lon"
        ]

        if not latlon_pad.empty:

            ref_lat = float(
                pd.to_numeric(
                    latlon_pad.iloc[0].get("Latitude", 0.0),
                    errors="coerce"
                )
            )

            ref_lon = float(
                pd.to_numeric(
                    latlon_pad.iloc[0].get("Longitude", 0.0),
                    errors="coerce"
                )
            )

        # PRIORITY 2 → UTM pad
        else:

            utm_pad = pad_cfg[
                pad_cfg["Coord Mode"] == "UTM"
            ]

            if not utm_pad.empty:
                try:
                    zone = str(
                        utm_pad.iloc[0].get("Zone", "48S")
                    )

                    zone_number = int(zone[:-1])
                    zone_letter = zone[-1]

                    ref_lat, ref_lon = utm_to_latlon(
                        float(utm_pad.iloc[0].get("Easting", 0.0)),
                        float(utm_pad.iloc[0].get("Northing", 0.0)),
                        zone_number,
                        zone_letter
                    )

                except:
                    pass

    # ======================================================
    # MAIN LAYOUT
    # ======================================================
    tab1, tab2, tab3, tab4 = st.tabs([
        "🏭 Pad Planning",
        "🛰 Visualization",
        "🌍 Real Map",
        "📋 QA/QC"
    ])

    # ======================================================
    # TAB 1 — PAD CONFIG
    # ======================================================
    with tab1:
        st.subheader("🏭 Pad Configuration")

        pad_input_mode = st.radio(
            "PAD Input Mode",
            ["Manual Entry", "Excel Bulk Upload"],
            horizontal=True,
            key="pad_input_mode"
        )

        if pad_input_mode == "Manual Entry":
            with st.container(border=True):

                c1, c2, c3, c4, c5 = st.columns(5)

                with c1:
                    pad_name = st.text_input(
                        "Pad Name",
                        value="Pad-A",
                        key="pad_name"
                    )

                    coord_mode_pad = st.selectbox(
                        "Coordinate Mode",
                        ["Lat/Lon", "UTM", "Local XY"], key="coord_mode_pad"
                    )

                with c2:
                    num_slots = st.number_input("Number of Slots", 1, 500, 8, key="pad_slots")
                    orientation = st.selectbox("Layout", ["Grid", "East-West", "North-South"], key="pad_orientation")
                with c3:
                    slot_prefix = st.text_input(
                        "Slot Prefix",
                        value=f"SLOT_{pad_name}",
                        key="pad_slot_prefix"
                    )

                    slot_start = st.number_input(
                        "Slot Start",
                        min_value=1,
                        value=1,
                        key="pad_slot_start"
                    )

                with c4:
                    spacing_x = st.number_input("Spacing X", value=50.0, key="pad_spacing_x")
                    spacing_y = st.number_input("Spacing Y", value=50.0, key="pad_spacing_y")

                with c5:
                    if coord_mode_pad == "Lat/Lon":
                        anchor_lat = st.number_input("Latitude", value=0.0, format="%.6f", key="pad_anchor_lat")
                        anchor_lon = st.number_input("Longitude", value=0.0, format="%.6f", key="pad_anchor_lon")

                        anchor_x = 0.0
                        anchor_y = 0.0
                        utm_zone = ""

                    elif coord_mode_pad == "UTM":
                        anchor_x = st.number_input("Easting", value=0.0, key="pad_anchor_x")
                        anchor_y = st.number_input("Northing", value=0.0, key="pad_anchor_y")
                        utm_zone = st.text_input("Zone", value="48S", key="pad_utm_zone")

                        anchor_lat = 0.0
                        anchor_lon = 0.0

                    else:
                        anchor_x = st.number_input("Local X", value=0.0, key="pad_anchor_x")
                        anchor_y = st.number_input("Local Y", value=0.0,key="pad_anchor_y")

                        anchor_lat = 0.0
                        anchor_lon = 0.0
                        utm_zone = ""

                pad_color = st.color_picker(
                    "Pad Color",
                    value="#1f77b4",
                    key="pad_color"
                )

            # ==================================================
            # ACTION BUTTONS
            # ==================================================
            b1, b2, b3 = st.columns(3)

            with b1:
                if st.button(
                    "➕ Add Pad",
                    use_container_width=True,
                    type="primary"
                ):
                    add_new_pad()

            with b2:
                if st.button(
                    "➖ Remove Selected",
                    use_container_width=True
                ):
                    delete_selected_pads()

            with b3:
                if st.button(
                    "🗑 Clear All Pads",
                    use_container_width=True
                ):
                    clear_all_pads()

        else:

            import hashlib
            import io
            import csv

            st.info(
                "Bulk upload PAD configuration using CSV/XLSX/TXT. "
                "Supports comma (,), tab, semicolon (;), pipe (|) separators automatically."
            )

            # ---------------------------------------------
            # SESSION TRACKER
            # ---------------------------------------------
            if "last_uploaded_pad_file_hash" not in st.session_state:
                st.session_state.last_uploaded_pad_file_hash = None

            # ---------------------------------------------
            # PAD TEMPLATE
            # ---------------------------------------------
            pad_template_df = pd.DataFrame([
                {
                    "Pad Name": "Pad-A",
                    "Coord Mode": "Lat/Lon",
                    "Slots": 15,
                    "Layout": "Grid",
                    "Slot Prefix": "SLOT_Pad-A",
                    "Slot Start": 1,
                    "Spacing X": 800,
                    "Spacing Y": 800,
                    "Latitude": -6.176468,
                    "Longitude": 106.780198,
                    "Easting": 0.0,
                    "Northing": 0.0,
                    "Zone": "",
                    "Local X": 0.0,
                    "Local Y": 0.0,
                    "Pad Color": "#1f77b4",
                    "Show Pad": True,
                    "Delete": False
                },
                {
                    "Pad Name": "Pad-B",
                    "Coord Mode": "Lat/Lon",
                    "Slots": 12,
                    "Layout": "Grid",
                    "Slot Prefix": "SLOT_Pad-B",
                    "Slot Start": 1,
                    "Spacing X": 500,
                    "Spacing Y": 500,
                    "Latitude": -6.177066,
                    "Longitude": 106.806893,
                    "Easting": 0.0,
                    "Northing": 0.0,
                    "Zone": "",
                    "Local X": 0.0,
                    "Local Y": 0.0,
                    "Pad Color": "#0196FF",
                    "Show Pad": True,
                    "Delete": False
                }
            ])

            template_csv = pad_template_df.to_csv(index=False).encode("utf-8")
            template_tsv = pad_template_df.to_csv(index=False, sep="\t").encode("utf-8")

            d1, d2 = st.columns(2)

            with d1:
                st.download_button(
                    label="⬇ Download CSV Template (,)",
                    data=template_csv,
                    file_name="pad_bulk_template.csv",
                    mime="text/csv",
                    use_container_width=True
                )

            with d2:
                st.download_button(
                    label="⬇ Download Excel-Friendly TSV Template (TAB)",
                    data=template_tsv,
                    file_name="pad_bulk_template.tsv",
                    mime="text/tab-separated-values",
                    use_container_width=True
                )

            # ---------------------------------------------
            # FILE UPLOADER
            # ---------------------------------------------
            uploaded_pad_file = st.file_uploader(
                "Upload PAD Template",
                type=["csv", "xlsx", "txt", "tsv"],
                key="pad_bulk_upload"
            )

            # ---------------------------------------------
            # SMART FILE READER
            # ---------------------------------------------
            def smart_read_pad_file(uploaded_file):

                filename = uploaded_file.name.lower()

                # XLSX
                if filename.endswith(".xlsx"):
                    uploaded_file.seek(0)
                    return pd.read_excel(uploaded_file)

                # TEXT / CSV / TSV
                raw_data = uploaded_file.getvalue()

                # Decode safely
                text = raw_data.decode("utf-8-sig", errors="replace")

                # Detect delimiter
                sample = text[:5000]

                try:
                    dialect = csv.Sniffer().sniff(
                        sample,
                        delimiters=[",", "\t", ";", "|"]
                    )

                    delimiter = dialect.delimiter

                except:
                    # Fallback manual detection
                    if "\t" in sample:
                        delimiter = "\t"
                    elif ";" in sample:
                        delimiter = ";"
                    elif "|" in sample:
                        delimiter = "|"
                    else:
                        delimiter = ","

                return pd.read_csv(
                    io.StringIO(text),
                    sep=delimiter
                )

            # ---------------------------------------------
            # PROCESS FILE
            # ---------------------------------------------
            if uploaded_pad_file is not None:

                file_hash = hashlib.md5(
                    uploaded_pad_file.getvalue()
                ).hexdigest()

                if file_hash != st.session_state.last_uploaded_pad_file_hash:

                    try:

                        bulk_pad_df = smart_read_pad_file(
                            uploaded_pad_file
                        )

                        # ---------------------------------
                        # CLEAN COLUMN NAMES
                        # ---------------------------------
                        bulk_pad_df.columns = [
                            str(c).strip()
                            for c in bulk_pad_df.columns
                        ]

                        # ---------------------------------
                        # REQUIRED COLUMNS
                        # ---------------------------------
                        required_cols = [
                            "Pad Name",
                            "Coord Mode",
                            "Slots",
                            "Layout"
                        ]

                        missing_cols = [
                            c for c in required_cols
                            if c not in bulk_pad_df.columns
                        ]

                        if missing_cols:
                            st.error(
                                f"Missing required columns: {missing_cols}"
                            )

                            st.write(
                                "Detected columns:",
                                bulk_pad_df.columns.tolist()
                            )

                        else:

                            # ---------------------------------
                            # ENSURE OPTIONAL COLUMNS
                            # ---------------------------------
                            optional_defaults = {
                                "Slot Prefix": "",
                                "Slot Start": 1,
                                "Spacing X": 50,
                                "Spacing Y": 50,
                                "Latitude": 0.0,
                                "Longitude": 0.0,
                                "Easting": 0.0,
                                "Northing": 0.0,
                                "Zone": "",
                                "Local X": 0.0,
                                "Local Y": 0.0,
                                "Pad Color": "#1f77b4",
                                "Show Pad": True,
                                "Delete": False
                            }

                            for col, default_val in optional_defaults.items():
                                if col not in bulk_pad_df.columns:
                                    bulk_pad_df[col] = default_val

                            # ---------------------------------
                            # BOOLEAN NORMALIZATION
                            # ---------------------------------
                            for bool_col in ["Show Pad", "Delete"]:
                                bulk_pad_df[bool_col] = (
                                    bulk_pad_df[bool_col]
                                    .astype(str)
                                    .str.strip()
                                    .str.upper()
                                    .map({
                                        "TRUE": True,
                                        "FALSE": False,
                                        "1": True,
                                        "0": False,
                                        "YES": True,
                                        "NO": False
                                    })
                                    .fillna(False)
                                )

                            # ---------------------------------
                            # PAD NAME CLEAN
                            # ---------------------------------
                            bulk_pad_df["Pad Name Clean"] = (
                                bulk_pad_df["Pad Name"]
                                .astype(str)
                                .str.strip()
                                .str.lower()
                            )

                            # ---------------------------------
                            # REMOVE DUPLICATE INSIDE FILE
                            # ---------------------------------
                            bulk_pad_df = bulk_pad_df.drop_duplicates(
                                subset=["Pad Name Clean"],
                                keep="first"
                            )

                            # ---------------------------------
                            # REMOVE DUPLICATE WITH MASTER TABLE
                            # ---------------------------------
                            existing_pads_clean = []

                            if not st.session_state.pad_config_df.empty:
                                existing_pads_clean = (
                                    st.session_state.pad_config_df["Pad Name"]
                                    .astype(str)
                                    .str.strip()
                                    .str.lower()
                                    .tolist()
                                )

                            new_bulk_pad_df = bulk_pad_df[
                                ~bulk_pad_df["Pad Name Clean"]
                                .isin(existing_pads_clean)
                            ].drop(
                                columns=["Pad Name Clean"],
                                errors="ignore"
                            )

                            # ---------------------------------
                            # APPEND NEW ONLY
                            # ---------------------------------
                            if not new_bulk_pad_df.empty:

                                st.session_state.pad_config_df = pd.concat(
                                    [
                                        st.session_state.pad_config_df,
                                        new_bulk_pad_df
                                    ],
                                    ignore_index=True
                                )

                                st.success(
                                    f"Successfully imported {len(new_bulk_pad_df)} new PAD(s)."
                                )

                            else:
                                st.warning(
                                    "No new PAD imported. All PAD names already exist."
                                )

                            # ---------------------------------
                            # SAVE HASH
                            # ---------------------------------
                            st.session_state.last_uploaded_pad_file_hash = file_hash

                    except Exception as e:
                        st.error(
                            f"PAD upload failed: {e}"
                        )

            # ---------------------------------------------
            # BULK ACTIONS
            # ---------------------------------------------
            pb1, pb2 = st.columns(2)

            with pb1:
                if st.button(
                    "🗑 Clear Uploaded PAD Batch",
                    use_container_width=True
                ):
                    st.session_state.last_uploaded_pad_file_hash = None
                    st.success("PAD upload tracker reset.")

            with pb2:
                if st.button(
                    "🧹 Remove Duplicate PADs",
                    use_container_width=True
                ):
                    if not st.session_state.pad_config_df.empty:
                        st.session_state.pad_config_df["Pad Name Clean"] = (
                            st.session_state.pad_config_df["Pad Name"]
                            .astype(str)
                            .str.strip()
                            .str.lower()
                        )

                        st.session_state.pad_config_df = (
                            st.session_state.pad_config_df
                            .drop_duplicates(
                                subset=["Pad Name Clean"],
                                keep="first"
                            )
                            .drop(columns=["Pad Name Clean"])
                            .reset_index(drop=True)
                        )

                        st.success("Duplicate PAD names removed.")

        # ==================================================
        # PAD TABLE
        # ==================================================
        st.markdown("### 📋 Pad Master Table")
        pad_config_df = st.data_editor(
            st.session_state.pad_config_df,
            use_container_width=True,
            num_rows="dynamic",
            key="multi_pad_editor_v3",
            height=220,
            column_config={
                "Pad Name": st.column_config.TextColumn(
                    "Pad Name"
                ),

                "Coord Mode": st.column_config.SelectboxColumn(
                    "Coord Mode",
                    options=[
                        "Lat/Lon",
                        "UTM",
                        "Local XY"
                    ]
                ),

                "Slots": st.column_config.NumberColumn(
                    "Slots"
                ),

                "Layout": st.column_config.SelectboxColumn(
                    "Layout",
                    options=[
                        "Grid",
                        "East-West",
                        "North-South"
                    ]
                ),

                "Slot Prefix": st.column_config.TextColumn(
                    "Slot Prefix"
                ),

                "Slot Start": st.column_config.NumberColumn(
                    "Slot Start"
                ),

                "Spacing X": st.column_config.NumberColumn(
                    "Spacing X"
                ),

                "Spacing Y": st.column_config.NumberColumn(
                    "Spacing Y"
                ),

                "Latitude": st.column_config.NumberColumn(
                    "Latitude",
                    format="%.6f"
                ),

                "Longitude": st.column_config.NumberColumn(
                    "Longitude",
                    format="%.6f"
                ),

                "Easting": st.column_config.NumberColumn(
                    "Easting"
                ),

                "Northing": st.column_config.NumberColumn(
                    "Northing"
                ),

                "Zone": st.column_config.TextColumn(
                    "Zone"
                ),

                "Local X": st.column_config.NumberColumn(
                    "Local X"
                ),

                "Local Y": st.column_config.NumberColumn(
                    "Local Y"
                ),

                "Show Pad": st.column_config.CheckboxColumn(
                    "Visible"
                ),

                "Pad Color": st.column_config.TextColumn(
                    "Pad Color"
                ),

                "Delete": st.column_config.CheckboxColumn(
                    "Delete"
                )
            }
        )

        st.session_state.pad_config_df = pad_config_df.copy()
        # =========================================================
        # WELL CONFIGURATION UI UPGRADE (MANUAL + EXCEL BULK IMPORT)
        # Replace current "🟩 Well Configuration" section with this
        # =========================================================

        st.divider()
        st.subheader("🟩 Well Configuration")

        if st.session_state.pad_config_df.empty:
            st.warning("Configure PAD first before adding wells.")

        else:

            well_mode = st.radio(
                "Well Input Mode",
                [
                    "Manual Entry",
                    "Excel Bulk Upload"
                ],
                horizontal=True,
                key="well_input_mode"
            )

            # =====================================================
            # MODE 1 — MANUAL ENTRY (EXISTING LOGIC IMPROVED)
            # =====================================================
            if well_mode == "Manual Entry":

                with st.container(border=True):

                    c1, c2, c3, c4 = st.columns(4)

                    with c1:
                        st.text_input(
                            "Well Name",
                            "WELL-01",
                            key="new_well_name"
                        )

                        st.selectbox(
                            "Parent Pad",
                            st.session_state.pad_config_df["Pad Name"]
                            .dropna()
                            .astype(str)
                            .tolist(),
                            key="selected_well_pad"
                        )

                    with c2:
                        st.selectbox(
                            "Coordinate Mode",
                            ["Lat/Lon", "UTM", "Local XY"],
                            key="well_coordinate"
                        )

                        st.selectbox(
                            "Linked Trajectory",
                            loaded_wells if loaded_wells else ["No trajectory loaded"],
                            key="selected_trajectory"
                        )

                    with c3:
                        if st.session_state.well_coordinate == "Lat/Lon":
                            st.number_input(
                                "Latitude",
                                value=0.0,
                                format="%.6f",
                                key="well_lat"
                            )

                            st.number_input(
                                "Longitude",
                                value=0.0,
                                format="%.6f",
                                key="well_lon"
                            )

                        elif st.session_state.well_coordinate == "UTM":
                            st.number_input(
                                "Easting",
                                value=0.0,
                                key="well_easting"
                            )

                            st.number_input(
                                "Northing",
                                value=0.0,
                                key="well_northing"
                            )

                        else:
                            st.number_input(
                                "Local X",
                                value=0.0,
                                key="well_local_x"
                            )

                            st.number_input(
                                "Local Y",
                                value=0.0,
                                key="well_local_y"
                            )

                            st.caption("Relative to PAD anchor")

                    with c4:
                        st.color_picker(
                            "Well Color Override",
                            value="#ffffff",
                            key="well_color"
                        )

                        st.color_picker(
                            "Trajectory Color Override",
                            value="#ffffff",
                            key="trajectory_color"
                        )

                wb1, wb2, wb3 = st.columns(3)

                with wb1:
                    if st.button(
                        "➕ Add Well",
                        use_container_width=True,
                        type="primary",
                        key="add_new_well"
                    ):
                        add_new_well()

                with wb2:
                    if st.button(
                        "➖ Remove Selected Wells",
                        use_container_width=True,
                        key="clear_well"
                    ):
                        delete_selected_wells()

                with wb3:
                    if st.button(
                        "🗑 Clear All Wells",
                        use_container_width=True,
                        key="clear_all_well"
                    ):
                        clear_all_wells()

            # =====================================================
            # MODE 2 — EXCEL BULK IMPORT (UPGRADED: NO DUPLICATE RERUN IMPORT)
            # =====================================================
            else:
                import hashlib
                import io
                import csv

                def smart_read_file(uploaded_file):

                    filename = uploaded_file.name.lower()

                    # =========================
                    # EXCEL
                    # =========================
                    if filename.endswith(".xlsx"):
                        uploaded_file.seek(0)
                        return pd.read_excel(uploaded_file)

                    # =========================
                    # TEXT FILES (CSV / TSV / TXT)
                    # =========================
                    raw = uploaded_file.getvalue()
                    text = raw.decode("utf-8-sig", errors="ignore")

                    # ---- detect delimiter safely
                    sample = text[:5000]

                    try:
                        dialect = csv.Sniffer().sniff(
                            sample,
                            delimiters=[",", "\t", ";", "|", " "]
                        )
                        sep = dialect.delimiter
                    except:
                        # fallback heuristic
                        if "\t" in sample:
                            sep = "\t"
                        elif ";" in sample:
                            sep = ";"
                        elif "|" in sample:
                            sep = "|"
                        else:
                            sep = r"\s+"  # space / multiple space

                    # ---- read
                    if sep == r"\s+":
                        return pd.read_csv(
                            io.StringIO(text),
                            sep=sep,
                            engine="python"
                        )
                    else:
                        return pd.read_csv(
                            io.StringIO(text),
                            sep=sep
                        )

                st.info(
                    "Bulk upload wells using Excel/CSV. "
                    "Pad Name and Trajectory must exactly match existing PAD and loaded trajectory names."
                )

                # ---------------------------------------------
                # SESSION TRACKER INITIALIZATION
                # ---------------------------------------------
                if "last_uploaded_well_file_hash" not in st.session_state:
                    st.session_state.last_uploaded_well_file_hash = None

                # ---------------------------------------------
                # TEMPLATE GENERATOR
                # ---------------------------------------------
                template_df = pd.DataFrame([
                    {
                        "Well": "WELL-01",
                        "Trajectory": loaded_wells[0] if loaded_wells else "",
                        "Pad Name": (
                            st.session_state.pad_config_df["Pad Name"].iloc[0]
                            if not st.session_state.pad_config_df.empty
                            else ""
                        ),
                        "Coord Mode": "Local XY",
                        "Easting": 0.0,
                        "Northing": 0.0,
                        "Local X": 100.0,
                        "Local Y": 50.0,
                        "Latitude": 0.0,
                        "Longitude": 0.0,
                        "KB Elevation": 0.0,
                        "Field": "",
                        "Platform": "",
                        "Well Color": "#ffffff",
                        "Trajectory Color": "#ffffff",
                        "Comment": "",
                        "Delete": False
                    }
                ])

                template_csv = template_df.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    label="⬇ Download Well Template CSV",
                    data=template_csv,
                    file_name="well_bulk_template.csv",
                    mime="text/csv",
                    use_container_width=True
                )

                st.caption(
                    "Required matching fields: Well, Trajectory, Pad Name, Coord Mode"
                )

                # ---------------------------------------------
                # FILE UPLOAD
                # ---------------------------------------------
                uploaded_well_file = st.file_uploader(
                    "Upload Completed Well Template",
                    type=["csv", "xlsx"],
                    key="well_bulk_upload"
                )

                # ---------------------------------------------
                # PROCESS ONLY NEW FILES
                # ---------------------------------------------
                if uploaded_well_file is not None:

                    file_hash = hashlib.md5(
                        uploaded_well_file.getvalue()
                    ).hexdigest()

                    if (
                        file_hash
                        != st.session_state.last_uploaded_well_file_hash
                    ):

                        try:

                            # Reset pointer after hashing
                            uploaded_well_file.seek(0)
                            bulk_df = smart_read_file(uploaded_well_file)

                            # ---------------------------------
                            # FORCE COLUMN DATA TYPES
                            # ---------------------------------
                            text_cols = [
                                "Well",
                                "Trajectory",
                                "Pad Name",
                                "Coord Mode",
                                "Field",
                                "Platform",
                                "Well Color",
                                "Trajectory Color",
                                "Comment"
                            ]

                            numeric_cols = [
                                "Easting",
                                "Northing",
                                "Local X",
                                "Local Y",
                                "Latitude",
                                "Longitude",
                                "KB Elevation"
                            ]

                            bool_cols = [
                                "Delete"
                            ]

                            # Text columns
                            for col in text_cols:
                                if col not in bulk_df.columns:
                                    bulk_df[col] = ""
                                bulk_df[col] = (
                                    bulk_df[col]
                                    .fillna("")
                                    .astype(str)
                                )

                            # Numeric columns
                            for col in numeric_cols:
                                if col not in bulk_df.columns:
                                    bulk_df[col] = 0.0
                                bulk_df[col] = pd.to_numeric(
                                    bulk_df[col],
                                    errors="coerce"
                                ).fillna(0.0)

                            # Boolean columns
                            for col in bool_cols:
                                if col not in bulk_df.columns:
                                    bulk_df[col] = False

                                bulk_df[col] = (
                                    bulk_df[col]
                                    .astype(str)
                                    .str.strip()
                                    .str.upper()
                                    .map({
                                        "TRUE": True,
                                        "FALSE": False,
                                        "1": True,
                                        "0": False,
                                        "YES": True,
                                        "NO": False
                                    })
                                    .fillna(False)
                                )

                            required_cols = [
                                "Well",
                                "Trajectory",
                                "Pad Name",
                                "Coord Mode"
                            ]

                            missing_cols = [
                                c for c in required_cols
                                if c not in bulk_df.columns
                            ]

                            if missing_cols:
                                st.error(
                                    f"Missing required columns: {missing_cols}"
                                )

                            else:

                                # ---------------------------------
                                # VALIDATE PAD LINK
                                # ---------------------------------
                                valid_pads = (
                                    st.session_state.pad_config_df["Pad Name"]
                                    .dropna()
                                    .astype(str)
                                    .str.strip()
                                    .replace("", np.nan)
                                    .dropna()
                                    .unique()
                                    .tolist()
                                )

                                bulk_df["Pad Name"] = (
                                    bulk_df["Pad Name"]
                                    .astype(str)
                                    .str.strip()
                                    .replace("", np.nan)
                                )

                                invalid_pads = bulk_df[
                                    bulk_df["Pad Name"].isna() |
                                    ~bulk_df["Pad Name"].isin(valid_pads)
                                ]

                                # ---------------------------------
                                # VALIDATE TRAJ LINK
                                # ---------------------------------
                                valid_traj = [
                                    str(x)
                                    for x in loaded_wells
                                ]

                                invalid_traj = bulk_df[
                                    ~bulk_df["Trajectory"]
                                    .astype(str)
                                    .isin(valid_traj)
                                ]

                                if not invalid_pads.empty:
                                    st.error(
                                        f"Invalid Pad Names detected: "
                                        f"{invalid_pads['Pad Name'].unique().tolist()}"
                                    )

                                elif not invalid_traj.empty:
                                    st.error(
                                        f"Invalid Trajectory Names detected: "
                                        f"{invalid_traj['Trajectory'].unique().tolist()}"
                                    )

                                else:

                                    # ---------------------------------
                                    # ENSURE UI COLUMNS EXIST
                                    # ---------------------------------
                                    for col in [
                                        "Latitude",
                                        "Longitude",
                                        "Easting",
                                        "Northing",
                                        "Local X",
                                        "Local Y",
                                        "KB Elevation",
                                        "Field",
                                        "Platform",
                                        "Well Color",
                                        "Trajectory Color",
                                        "Comment",
                                        "Delete"
                                    ]:
                                        if col not in bulk_df.columns:
                                            bulk_df[col] = (
                                                False
                                                if col == "Delete"
                                                else ""
                                            )

                                    # ---------------------------------
                                    # DUPLICATE WELL FILTER
                                    # Prevent same wells from same upload
                                    # ---------------------------------
                                    existing_df = st.session_state.get(
                                        "pad_manual_metadata",
                                        pd.DataFrame()
                                    )

                                    if (
                                        not existing_df.empty
                                        and "Well" in existing_df.columns
                                    ):
                                        existing_wells = (
                                            existing_df["Well"]
                                            .astype(str)
                                            .str.strip()
                                            .tolist()
                                        )

                                        bulk_df = bulk_df[
                                            ~bulk_df["Well"]
                                            .astype(str)
                                            .str.strip()
                                            .isin(existing_wells)
                                        ]

                                    # ---------------------------------
                                    # APPEND ONLY NEW WELLS
                                    # ---------------------------------
                                    if not bulk_df.empty:

                                        st.session_state.pad_manual_metadata = pd.concat(
                                            [
                                                st.session_state.get(
                                                    "pad_manual_metadata",
                                                    pd.DataFrame()
                                                ),
                                                bulk_df
                                            ],
                                            ignore_index=True
                                        )

                                        st.success(
                                            f"Successfully imported {len(bulk_df)} new wells."
                                        )

                                    else:
                                        st.warning(
                                            "No new wells imported. All uploaded wells already exist."
                                        )

                                    # ---------------------------------
                                    # SAVE HASH
                                    # ---------------------------------
                                    st.session_state.last_uploaded_well_file_hash = file_hash

                        except Exception as e:
                            st.error(
                                f"Upload failed: {e}"
                            )
                    

                # =====================================================
                # BULK ACTION BUTTONS
                # =====================================================
                bw1, bw2, bw3 = st.columns(3)

                with bw1:
                    if st.button(
                        "🗑 Clear All Wells",
                        use_container_width=True,
                        key="bulk_clear_all_wells"
                    ):
                        clear_all_wells()
                        st.session_state.last_uploaded_well_file_hash = None
                        st.success("All wells cleared.")

                with bw2:
                    if st.button(
                        "➖ Remove Selected Wells",
                        use_container_width=True,
                        key="bulk_remove_selected_wells"
                    ):
                        delete_selected_wells()
                        st.success("Selected wells removed.")

                with bw3:
                    if st.button(
                        "🧹 Clear Uploaded Batch Only",
                        use_container_width=True,
                        key="clear_uploaded_batch"
                    ):
                        st.session_state.pad_manual_metadata = pd.DataFrame(
                            columns=[
                                "Well",
                                "Trajectory",
                                "Pad Name",
                                "Coord Mode",
                                "Easting",
                                "Northing",
                                "Local X",
                                "Local Y",
                                "Latitude",
                                "Longitude",
                                "KB Elevation",
                                "Field",
                                "Platform",
                                "Well Color",
                                "Trajectory Color",
                                "Comment",
                                "Delete"
                            ]
                        )

                        st.session_state.last_uploaded_well_file_hash = None

                        st.success(
                            "Uploaded well batch cleared."
                        )

            # =====================================================
            # COMMON WELL TABLE
            # =====================================================
            st.info(
                "Trajectory paths automatically anchor to matching WELL surface coordinates."
            )

            st.markdown("### 📋 Well Metadata")

            df = st.session_state.get("pad_manual_metadata", pd.DataFrame()).copy()

            # FORCE FIX TYPE
            if "Comment" in df.columns:
                df["Comment"] = df["Comment"].astype(str).fillna("")

            manual_df = st.data_editor(
                df,
                use_container_width=True,
                num_rows="dynamic",
                height=300,
                key="well_metadata_editor_v4",
                column_config={
                    "Pad Name": st.column_config.SelectboxColumn(
                        "Pad Name",
                        options=(
                            st.session_state.pad_config_df["Pad Name"]
                            .dropna()
                            .astype(str)
                            .unique()
                            .tolist()
                        )
                    ),

                    "Trajectory": st.column_config.SelectboxColumn(
                        "Trajectory",
                        options=loaded_wells
                    ),

                    "Coord Mode": st.column_config.SelectboxColumn(
                        "Coord Mode",
                        options=["Local XY", "Lat/Lon", "UTM"]
                    ),

                    "Latitude": st.column_config.NumberColumn(
                        format="%.6f"
                    ),

                    "Longitude": st.column_config.NumberColumn(
                        format="%.6f"
                    ),

                    "Comment": st.column_config.TextColumn(
                        width="large"
                    ),

                    "Delete": st.column_config.CheckboxColumn(
                        "Delete"
                    )
                }
            )

            st.session_state.pad_manual_metadata = manual_df.copy()

        # ---------------------------------------------
        # ACTIVE WELL TABLE
        # ---------------------------------------------
        active_well_df = st.session_state.get(
            "pad_manual_metadata",
            pd.DataFrame()
        ).copy()

        # Clean deleted rows if user checked Delete
        if (
            not active_well_df.empty
            and "Delete" in active_well_df.columns
        ):
            active_well_df = active_well_df[
                active_well_df["Delete"] != True
            ]

        # ---------------------------------------------
        # ACTIVE TRAJECTORY LINKED TO CURRENT WELLS ONLY
        # ---------------------------------------------
        active_trajectory_count = 0

        if (
            not active_well_df.empty
            and "Trajectory" in active_well_df.columns
        ):
            active_trajectory_count = (
                active_well_df["Trajectory"]
                .dropna()
                .astype(str)
                .str.strip()
                .replace("", np.nan)
                .dropna()
                .nunique()
            )

        # ---------------------------------------------
        # ACTIVE WELL COUNT
        # ---------------------------------------------
        active_well_count = 0

        if (
            not active_well_df.empty
            and "Well" in active_well_df.columns
        ):
            active_well_count = (
                active_well_df["Well"]
                .dropna()
                .astype(str)
                .str.strip()
                .replace("", np.nan)
                .dropna()
                .nunique()
            )

        # ---------------------------------------------
        # METRICS CARDS
        # ---------------------------------------------
        metrics = {
            "Pads": (
                st.session_state.pad_config_df["Pad Name"]
                .dropna()
                .astype(str)
                .nunique()
                if not st.session_state.pad_config_df.empty
                else 0
            ),

            "Slots": len(df_slots),

            # OLD:
            # "Trajectory Wells": len(loaded_wells),

            # NEW:
            "Active Wells": active_well_count,

            "Linked Trajectories": active_trajectory_count,

            "Visible Pads": (
                int(
                    st.session_state.pad_config_df["Show Pad"]
                    .fillna(False)
                    .sum()
                )
                if (
                    not st.session_state.pad_config_df.empty
                    and "Show Pad" in st.session_state.pad_config_df.columns
                )
                else 0
            )
        }

        render_cards(
            metrics,
            cols_per_row=5
        )

    with tab2:
        st.subheader("🛰 Factory Visualization")
        vc1, vc2 = st.columns(2)
        with vc1:
            show_slots = st.checkbox("Show Planned Slots", value=True)
        with vc2:
            show_boundaries = st.checkbox("Show Boundaries", value=True)
        if df_slots.empty and (manual_df is None or manual_df.empty):
            st.info("No visualization data available.")
        else:
            st.plotly_chart(
                plot_pad_map(
                    df_slots,
                    manual_df,
                    show_slots,
                    show_boundaries
                ),
                use_container_width=True,
                key="multi_pad_map_v2"
            )

        st.divider()
        st.subheader("🗺 Surface Coordinate Map")
        vc1, vc2, vc3 = st.columns(3)
        with vc1:
            show_slots = st.checkbox("Show Planned Slots", value=True, key="slot_coor")
        with vc2:
            show_surface = st.checkbox("Show Surface Wells", value=True, key="surface_coor")
        with vc3:
            show_boundaries = st.checkbox("Show Boundaries", value=True, key="boundaires_coor")
        st.plotly_chart(
            build_surface_coordinate_map(
                df_slots,
                manual_df,
                show_slots,
                show_surface,
                show_boundaries
            ),
            use_container_width=True,
            key="surface_coordinate_map_v1"
        )

    # =========================================================
    # TAB 3 UI UPGRADE
    # =========================================================
    with tab3:
        st.subheader("🌍 Real Geographic Overlay")

        map_style = st.selectbox(
            "Map Style",
            [
                "carto-darkmatter",
                "open-street-map",
                "carto-positron",
                "satellite-streets"
            ]
        )

        rc1, rc2, rc3, rc4 = st.columns(4)

        with rc1:
            show_real_pads = st.checkbox(
                "Show Pads",
                value=True,
                key="real_show_pads"
            )

        with rc2:
            show_real_boundaries = st.checkbox(
                "Show Boundaries",
                value=True,
                key="real_show_boundaries"
            )

        with rc3:
            show_real_wells = st.checkbox(
                "Show Wells",
                value=True,
                key="real_show_wells"
            )

        with rc4:
            show_real_traj = st.checkbox(
                "Show Trajectories",
                value=True,
                key="real_show_traj"
            )

        st.plotly_chart(
            plot_real_map_overlay(
                df_slots,
                manual_df,
                df_trajectory,
                map_style,
                ref_lat,
                ref_lon,
                show_real_pads,
                show_real_boundaries,
                show_real_wells,
                show_real_traj
            ),
            use_container_width=True,
            key="real_pad_map_v3"
        )

    with tab4:
        st.subheader("🧪 Advanced QA/QC Control Center")

        if df_slots.empty and st.session_state.get("pad_manual_metadata", pd.DataFrame()).empty:
            st.warning("No PAD / WELL data available for QA/QC.")
        else:

            # =====================================================
            # FILTERS
            # =====================================================
            q1, q2, q3 = st.columns(3)

            available_pads = (
                sorted(df_slots["Pad Name"].dropna().unique().tolist())
                if not df_slots.empty else []
            )

            with q1:
                selected_pads = st.multiselect(
                    "Filter Pads",
                    options=available_pads,
                    default=available_pads
                )

            with q2:
                min_safe_spacing = st.number_input(
                    "Global Minimum Safe Spacing",
                    value=30.0,
                    min_value=0.0
                )

            with q3:
                surface_tolerance = st.number_input(
                    "Surface Match Tolerance",
                    value=5.0,
                    min_value=0.0
                )

            filtered_slots = (
                df_slots[df_slots["Pad Name"].isin(selected_pads)].copy()
                if not df_slots.empty else pd.DataFrame()
            )

            well_df = st.session_state.get(
                "pad_manual_metadata",
                pd.DataFrame()
            ).copy()

            if not well_df.empty and "Pad Name" in well_df.columns:
                well_df = well_df[
                    well_df["Pad Name"].astype(str).isin(selected_pads)
                ]


            # =========================================================
            # HELPER
            # =========================================================
            def _safe_col(df, candidates):
                for c in candidates:
                    if c in df.columns:
                        return c
                return None


            def _distance(x1, y1, x2, y2):
                try:
                    return float(sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2))
                except:
                    return np.nan


            # =========================================================
            # 1. PAD MASTER VALIDATION
            # =========================================================
            def validate_pad_master(pad_df, selected_pads=None):

                if pad_df is None or pad_df.empty:
                    return pd.DataFrame()

                df = pad_df.copy()

                if selected_pads:
                    df = df[df["Pad Name"].astype(str).isin(selected_pads)]

                issues = []

                # Duplicate pad names
                duplicates = df[df["Pad Name"].astype(str).duplicated(keep=False)]

                for _, row in duplicates.iterrows():
                    issues.append({
                        "Pad Name": row.get("Pad Name"),
                        "Issue": "Duplicate Pad Name",
                        "Severity": "Critical"
                    })

                # Row checks
                for _, row in df.iterrows():

                    pad_name = row.get("Pad Name", "Unknown")
                    coord_mode = str(row.get("Coord Mode", "")).strip()

                    if coord_mode not in ["Lat/Lon", "UTM", "Local XY"]:
                        issues.append({
                            "Pad Name": pad_name,
                            "Issue": "Invalid Coordinate Mode",
                            "Severity": "Critical"
                        })

                    if pd.to_numeric(row.get("Spacing X", 0), errors="coerce") <= 0:
                        issues.append({
                            "Pad Name": pad_name,
                            "Issue": "Invalid Spacing X",
                            "Severity": "Warning"
                        })

                    if pd.to_numeric(row.get("Spacing Y", 0), errors="coerce") <= 0:
                        issues.append({
                            "Pad Name": pad_name,
                            "Issue": "Invalid Spacing Y",
                            "Severity": "Warning"
                        })

                    if pd.to_numeric(row.get("Number of Slots", 0), errors="coerce") <= 0:
                        issues.append({
                            "Pad Name": pad_name,
                            "Issue": "Invalid Slot Count",
                            "Severity": "Critical"
                        })

                    if coord_mode == "Lat/Lon":
                        lat = pd.to_numeric(row.get("Latitude", np.nan), errors="coerce")
                        lon = pd.to_numeric(row.get("Longitude", np.nan), errors="coerce")

                        if pd.isna(lat) or pd.isna(lon):
                            issues.append({
                                "Pad Name": pad_name,
                                "Issue": "Missing Lat/Lon Anchor",
                                "Severity": "Critical"
                            })

                    elif coord_mode == "UTM":
                        east = pd.to_numeric(row.get("Easting", np.nan), errors="coerce")
                        north = pd.to_numeric(row.get("Northing", np.nan), errors="coerce")
                        zone = str(row.get("Zone", "")).strip()

                        if pd.isna(east) or pd.isna(north):
                            issues.append({
                                "Pad Name": pad_name,
                                "Issue": "Missing UTM Anchor",
                                "Severity": "Critical"
                            })

                        if zone == "":
                            issues.append({
                                "Pad Name": pad_name,
                                "Issue": "Missing UTM Zone",
                                "Severity": "Critical"
                            })

                return pd.DataFrame(issues)


            # =========================================================
            # 2. DUPLICATE SLOT VALIDATION
            # =========================================================
            def validate_duplicate_slots(df_slots):

                if df_slots is None or df_slots.empty:
                    return pd.DataFrame()

                slot_col = _safe_col(df_slots, ["Slot", "Slot Name", "Well Slot"])

                if slot_col is None:
                    return pd.DataFrame()

                duplicates = df_slots[df_slots[slot_col].astype(str).duplicated(keep=False)]

                issues = []

                for _, row in duplicates.iterrows():
                    issues.append({
                        "Pad Name": row.get("Pad Name", ""),
                        "Slot": row.get(slot_col),
                        "Issue": "Duplicate Slot Name",
                        "Severity": "Critical"
                    })

                return pd.DataFrame(issues)


            # =========================================================
            # 3. CROSS PAD COLLISION
            # =========================================================
            def validate_cross_pad_collisions(df_slots, min_spacing=30.0):

                if df_slots is None or df_slots.empty:
                    return pd.DataFrame()

                df_slots = build_global_slot_coordinates(df_slots)

                if "Global X" not in df_slots.columns or "Global Y" not in df_slots.columns:
                    return pd.DataFrame()

                issues = []
                rows = df_slots.reset_index(drop=True)

                for i in range(len(rows)):
                    for j in range(i + 1, len(rows)):

                        pad_a = str(rows.loc[i, "Pad Name"])
                        pad_b = str(rows.loc[j, "Pad Name"])

                        if pad_a == pad_b:
                            continue

                        dist = _distance(
                            rows.loc[i, "Global X"],
                            rows.loc[i, "Global Y"],
                            rows.loc[j, "Global X"],
                            rows.loc[j, "Global Y"]
                        )

                        if pd.notna(dist) and dist < min_spacing:
                            issues.append({
                                "Pad A": pad_a,
                                "Pad B": pad_b,
                                "Slot A": rows.loc[i, "Slot"],
                                "Slot B": rows.loc[j, "Slot"],
                                "Distance": round(dist, 2),
                                "Issue": "Cross-Pad Collision",
                                "Severity": "Critical"
                            })

                return pd.DataFrame(issues)

            # =========================================================
            # 4. WELL VALIDATION
            # =========================================================
            def validate_well_integrity(well_df, loaded_wells, surface_tolerance=5.0):

                if well_df is None or well_df.empty:
                    return pd.DataFrame()

                issues = []

                # Duplicate wells
                if "Well" in well_df.columns:
                    duplicates = well_df[
                        well_df["Well"].astype(str).duplicated(keep=False)
                    ]

                    for _, row in duplicates.iterrows():
                        issues.append({
                            "Well": row.get("Well"),
                            "Issue": "Duplicate Well Name",
                            "Severity": "Critical"
                        })

                valid_traj = [str(x).strip() for x in loaded_wells]

                for _, row in well_df.iterrows():

                    well = row.get("Well", "Unknown")
                    traj = str(row.get("Trajectory", "")).strip()
                    pad = str(row.get("Pad Name", "")).strip()
                    coord_mode = str(row.get("Coord Mode", "")).strip()

                    if pad == "":
                        issues.append({
                            "Well": well,
                            "Issue": "Missing Parent Pad",
                            "Severity": "Critical"
                        })

                    if traj == "":
                        issues.append({
                            "Well": well,
                            "Issue": "Missing Trajectory",
                            "Severity": "Critical"
                        })

                    elif traj not in valid_traj:
                        issues.append({
                            "Well": well,
                            "Issue": "Trajectory Not Loaded",
                            "Severity": "Critical"
                        })

                    if coord_mode not in ["Lat/Lon", "UTM", "Local XY"]:
                        issues.append({
                            "Well": well,
                            "Issue": "Invalid Coordinate Mode",
                            "Severity": "Critical"
                        })

                return pd.DataFrame(issues)


            # =========================================================
            # 5. TRAJECTORY LINK VALIDATION
            # =========================================================
            def validate_trajectory_links(well_df, loaded_wells):

                if well_df is None:
                    return pd.DataFrame()

                issues = []

                valid_loaded = [str(x).strip() for x in loaded_wells]

                # Duplicate trajectory assignment
                if not well_df.empty and "Trajectory" in well_df.columns:

                    duplicated = well_df[
                        well_df["Trajectory"].astype(str).duplicated(keep=False)
                    ]

                    for traj_name, grp in duplicated.groupby("Trajectory"):
                        if str(traj_name).strip() == "":
                            continue

                        if len(grp) > 1:
                            issues.append({
                                "Trajectory": traj_name,
                                "Issue": "Trajectory Linked To Multiple Wells",
                                "Severity": "Warning",
                                "Linked Wells": ", ".join(
                                    grp["Well"].astype(str).tolist()
                                ) if "Well" in grp.columns else ""
                            })

                    # Orphan loaded trajectory
                    used_traj = (
                        well_df["Trajectory"]
                        .dropna()
                        .astype(str)
                        .str.strip()
                        .tolist()
                    )

                    for traj in valid_loaded:
                        if traj not in used_traj:
                            issues.append({
                                "Trajectory": traj,
                                "Issue": "Loaded But Unused Trajectory",
                                "Severity": "Info"
                            })

                return pd.DataFrame(issues)

            # =====================================================
            # RUN VALIDATIONS
            # =====================================================
            pad_issues = validate_pad_master(
                st.session_state.pad_config_df,
                selected_pads
            )

            slot_spacing_issues = validate_slot_spacing(
                filtered_slots,
                min_safe_spacing
            )

            slot_duplicate_issues = validate_duplicate_slots(
                filtered_slots
            )

            cross_pad_issues = validate_cross_pad_collisions(
                filtered_slots,
                min_safe_spacing
            )

            well_issues = validate_well_integrity(
                well_df,
                loaded_wells,
                surface_tolerance
            )

            trajectory_issues = validate_trajectory_links(
                well_df,
                loaded_wells
            )

            # =====================================================
            # SUMMARY
            # =====================================================
            total_issues = sum([
                len(pad_issues),
                len(slot_spacing_issues),
                len(slot_duplicate_issues),
                len(cross_pad_issues),
                len(well_issues),
                len(trajectory_issues)
            ])

            metrics = {
                "Pads Checked": len(selected_pads),
                "Pad Issues": len(pad_issues),
                "Slot Issues": len(slot_spacing_issues) + len(slot_duplicate_issues),
                "Cross-Pad Issues": len(cross_pad_issues),
                "Well Issues": len(well_issues),
                "Trajectory Issues": len(trajectory_issues)
            }

            render_cards(metrics, cols_per_row=6)

            if total_issues == 0:
                st.success("✅ Full system passed QA/QC with no detected issues.")
            else:
                st.error(f"⚠️ {total_issues} total QA/QC issues detected.")

            # =====================================================
            # DETAIL TABLES
            # =====================================================
            qa_tabs = st.tabs([
                "🏭 PAD QA",
                "🎯 SLOT QA",
                "🟩 WELL QA",
                "🛰 TRAJECTORY QA",
                "📋 FULL SLOT TABLE"
            ])

            with qa_tabs[0]:
                st.dataframe(
                    pad_issues if not pad_issues.empty else pd.DataFrame({"Status": ["No issues"]}),
                    use_container_width=True,
                    height=300
                )

            with qa_tabs[1]:
                combined_slot_issues = pd.concat(
                    [
                        slot_spacing_issues,
                        slot_duplicate_issues,
                        cross_pad_issues
                    ],
                    ignore_index=True
                )

                st.dataframe(
                    combined_slot_issues if not combined_slot_issues.empty else pd.DataFrame({"Status": ["No issues"]}),
                    use_container_width=True,
                    height=300
                )

            with qa_tabs[2]:
                st.dataframe(
                    well_issues if not well_issues.empty else pd.DataFrame({"Status": ["No issues"]}),
                    use_container_width=True,
                    height=300
                )

            with qa_tabs[3]:
                st.dataframe(
                    trajectory_issues if not trajectory_issues.empty else pd.DataFrame({"Status": ["No issues"]}),
                    use_container_width=True,
                    height=300
                )

            with qa_tabs[4]:
                st.dataframe(
                    filtered_slots,
                    use_container_width=True,
                    height=500
                )

            # =====================================================
            # EXPORTABLE REPORT
            # =====================================================
            st.session_state.pad_map_report = build_pad_map_report(
                df_slots=filtered_slots,
                well_df=well_df,
                pad_issues=pad_issues,
                slot_spacing_issues=slot_spacing_issues,
                slot_duplicate_issues=slot_duplicate_issues,
                cross_pad_issues=cross_pad_issues,
                well_issues=well_issues,
                trajectory_issues=trajectory_issues
            )