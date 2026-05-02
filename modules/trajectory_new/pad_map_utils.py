import pandas as pd
import numpy as np

def build_global_slot_coordinates(df_slots):
    """
    Convert all slot positions into one unified global XY system
    for QAQC, collision, spacing, reporting.
    """
    if df_slots is None or df_slots.empty:
        return pd.DataFrame()

    df = df_slots.copy()

    global_x = []
    global_y = []

    for _, row in df.iterrows():

        coord_mode = str(row.get("Coord Mode", "")).strip()

        ox = pd.to_numeric(row.get("Offset X", 0), errors="coerce")
        oy = pd.to_numeric(row.get("Offset Y", 0), errors="coerce")

        # ----------------------------------------
        # LAT/LON PAD
        # ----------------------------------------
        if coord_mode == "Lat/Lon":

            lat = pd.to_numeric(row.get("Pad Latitude", np.nan), errors="coerce")
            lon = pd.to_numeric(row.get("Pad Longitude", np.nan), errors="coerce")

            if pd.notna(lat) and pd.notna(lon):

                # Convert lat/lon to meters using rough local projection
                base_x = lon * 111320 * np.cos(np.radians(lat))
                base_y = lat * 110540

            else:
                base_x, base_y = np.nan, np.nan

        # ----------------------------------------
        # UTM PAD
        # ----------------------------------------
        elif coord_mode == "UTM":

            base_x = pd.to_numeric(row.get("Pad Easting", np.nan), errors="coerce")
            base_y = pd.to_numeric(row.get("Pad Northing", np.nan), errors="coerce")

        # ----------------------------------------
        # LOCAL XY PAD
        # ----------------------------------------
        else:

            base_x = pd.to_numeric(row.get("Pad Local X", 0), errors="coerce")
            base_y = pd.to_numeric(row.get("Pad Local Y", 0), errors="coerce")

        global_x.append(base_x + ox if pd.notna(base_x) else np.nan)
        global_y.append(base_y + oy if pd.notna(base_y) else np.nan)

    df["Global X"] = global_x
    df["Global Y"] = global_y

    return df