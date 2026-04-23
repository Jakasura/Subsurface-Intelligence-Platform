import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from PIL import Image
import io
from math import ceil

# =========================================================
# LOAD CSV
# =========================================================
def load_lithology_csv(file):
    df = pd.read_csv(file)
    lith_data = []
    for _, row in df.iterrows():
        lith = {}
        for col in df.columns:
            if col not in ["top", "bottom"]:
                if row[col] > 0:
                    lith[col] = row[col]

        lith_data.append({
            "top": row["top"],
            "bottom": row["bottom"],
            "lith": lith
        })
    return lith_data


def load_lithology_from_df(df):
    lith_data = []
    for _, row in df.iterrows():
        entry = {
            "top": float(row["top"]),
            "bottom": float(row["bottom"]),
            "lith": {}
        }
        for col in df.columns:
            if col not in ["top", "bottom"]:
                val = row[col]
                if pd.notna(val):
                    entry["lith"][col] = float(val)
        lith_data.append(entry)
    return lith_data


# =========================================================
# PLOT TRACK
# =========================================================
def plot_lithology_track(
    fig,
    lith_data,
    pattern_images,
    track_col,
    track_row,
    total_tracks
):

    if not lith_data:
        return


    # ✅ dummy trace supaya subplot axis dibuat
    fig.add_trace(
        go.Scatter(
            x=[0,1],
            y=[lith_data[0]["top"], lith_data[0]["bottom"]],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip"
        ),
        row=track_row,
        col=track_col
    )


    axis_number = (track_row-1)*total_tracks + track_col


    if axis_number == 1:

        xref="x domain"
        yref="y"

    else:

        xref=f"x{axis_number} domain"
        yref=f"y{axis_number}"



    # ✅ LOOP ZONE
    for zone in lith_data:


        top=zone["top"]
        bottom=zone["bottom"]

        x0=0
        tile_px = 10000  # ukuran PNG

        # ✅ LOOP LITHOLOGY
        for lith, data in zone["lith"].items():
            pct = data["volume"]  # ambil volume
            desc = data.get("description", "")
            
            if pct is None or pct <= 0:
                continue


            if lith not in pattern_images:

                st.warning(f"No pattern found for lithology: {lith}")

                continue



            # ✅ hover text disini
            hover_name = LITH_LIBRARY.get(lith, {}).get("name", lith)
            hover_text = (
                f"<b>{hover_name}</b><br>"
                f"{desc}<br>"
                f"Top: {top}<br>"
                f"Bottom: {bottom}<br>"
                f"Volume: {pct}%"
            )


            img=Image.open(pattern_images[lith])


            from math import ceil

            # x_domain_width = pct / 100
            # n_tiles = max(1, ceil(x_domain_width / (tile_px/100)))
            # sizex = x_domain_width / n_tiles  # otomatis menyesuaikan

            # ======= HORIZONTAL
            x_domain_width = pct/100
            n_tiles_x = max(1, ceil(x_domain_width / (tile_px/10)))
            sizex = x_domain_width / n_tiles_x

            # ======= VERTICAL
            zone_height = bottom - top
            n_tiles_y = max(1, ceil(zone_height / tile_px))
            sizey = zone_height / n_tiles_y

            for i in range(n_tiles_x):
                for j in range(n_tiles_y):
                    fig.add_layout_image(
                        dict(
                            source=img,
                            xref=xref,
                            yref=yref,
                            x=x0 + i*sizex,
                            y=bottom - j*sizey,  # mulai dari top ke bottom
                            sizex=sizex,
                            sizey=sizey,
                            sizing="contain",
                            layer="below"
                        )
                    )

            x0 += pct

            # ✅ invisible hover trace
            fig.add_trace(

                go.Bar(

                    x=[pct/100],

                    y=[(top+bottom)/2],

                    base=x0,

                    width=[bottom-top],

                    orientation="h",

                    marker=dict(color="rgba(0,0,0,0)"),

                    hovertemplate=hover_text,

                    showlegend=False

                ),

                row=track_row,
                col=track_col

            )


            x0 += x_domain_width



    fig.update_xaxes(range=[0,100], visible=True, title="Volume", row=track_row, col=track_col)

    fig.update_yaxes(autorange="reversed", row=track_row, col=track_col)


# =========================================================
# LEGEND
# =========================================================
def plot_lithology_legend(fig,pattern_images):
    x=0
    for lith,path in pattern_images.items():
        img=Image.open(path)
        fig.add_layout_image(
            dict(
                source=img,
                xref="paper",
                yref="paper",

                x=x,
                y=1.05,

                sizex=0.05,
                sizey=0.05
            )
        )
        fig.add_annotation(
            x=x+0.06,
            y=1.07,

            text=lith,
            showarrow=False,

            xref="paper",
            yref="paper"
        )
        x+=0.15
        

# =========================================================
# STREAMLIT EDITOR WITH USER DESCRIPTION
# =========================================================
# LITH_LIBRARY = {
    # "SAND": {"name": "Sandstone", "pattern": "patterns/sand.png"},
    # "LIME": {"name": "Limestone", "pattern": "patterns/lime.png"},
    # "SHALE": {"name": "Shale / Mudstone", "pattern": "patterns/shale.png"},
    # "COAL": {"name": "Coal", "pattern": "patterns/coal.png"},
    # "DOLO": {"name": "Dolomite", "pattern": "patterns/dolo.png"},
    # "SILT": {"name": "Siltstone", "pattern": "patterns/silt.png"},
    # "CLAY": {"name": "Claystone / Argillite", "pattern": "patterns/clay.png"},
    # "GRAV": {"name": "Gravel / Conglomerate", "pattern": "patterns/grav.png"},
    # "MUD": {"name": "Mudstone", "pattern": "patterns/mud.png"},
    # "BAS": {"name": "Basalt", "pattern": "patterns/bas.png"},
    # "CHERT": {"name": "Chert / Flint", "pattern": "patterns/chert.png"},
    # "SANDYSH": {"name": "Sandy Shale", "pattern": "patterns/sandysh.png"},
    # "LIMYSH": {"name": "Limestone Shale", "pattern": "patterns/limysh.png"},
    # "MARL": {"name": "Marl", "pattern": "patterns/marl.png"},
    # "FOSSIL": {"name": "Fossiliferous Limestone", "pattern": "patterns/fossil.png"},
    # "TILL": {"name": "Glacial Till / Diamictite", "pattern": "patterns/till.png"},
    # "GYP": {"name": "Gypsum / Evaporite", "pattern": "patterns/gyp.png"},
    # "ANHY": {"name": "Anhydrite", "pattern": "patterns/anhy.png"},
    # "SILTCLAY": {"name": "Silty Clay", "pattern": "patterns/siltclay.png"},
    # "SANDLIME": {"name": "Sand-Limestone Mix", "pattern": "patterns/sandlime.png"},
# }

LITH_LIBRARY = {

    "SAND": {
        "name": "Sandstone",
        "pattern": ".",
        "color": "#f4d03f"
    },

    "LIME": {
        "name": "Limestone",
        "pattern": "x",
        "color": "#3498db"
    },

    "SHALE": {
        "name": "Shale / Mudstone",
        "pattern": "-",
        "color": "#95a5a6"
    },

    "COAL": {
        "name": "Coal",
        "pattern": "+",
        "color": "#2c3e50"
    },

    "DOLO": {
        "name": "Dolomite",
        "pattern": "/",
        "color": "#e67e22"
    },

    "SILT": {
        "name": "Siltstone",
        "pattern": "|",
        "color": "#d35400"
    },

    "CLAY": {
        "name": "Claystone / Argillite",
        "pattern": "\\",
        "color": "#a569bd"
    },

    "GRAV": {
        "name": "Gravel / Conglomerate",
        "pattern": "x",
        "color": "#7f8c8d"
    },

    "MUD": {
        "name": "Mudstone",
        "pattern": "-",
        "color": "#5d6d7e"
    },

    "BAS": {
        "name": "Basalt",
        "pattern": "+",
        "color": "#17202a"
    },

    "CHERT": {
        "name": "Chert / Flint",
        "pattern": ".",
        "color": "#1abc9c"
    },

    "SANDYSH": {
        "name": "Sandy Shale",
        "pattern": "x",
        "color": "#b7950b"
    },

    "LIMYSH": {
        "name": "Limestone Shale",
        "pattern": "/",
        "color": "#2e86c1"
    },

    "MARL": {
        "name": "Marl",
        "pattern": "-",
        "color": "#52be80"
    },

    "FOSSIL": {
        "name": "Fossiliferous Limestone",
        "pattern": "+",
        "color": "#48c9b0"
    },

    "TILL": {
        "name": "Glacial Till",
        "pattern": "x",
        "color": "#af7ac5"
    },

    "GYP": {
        "name": "Gypsum",
        "pattern": "|",
        "color": "#f7dc6f"
    },

    "ANHY": {
        "name": "Anhydrite",
        "pattern": "/",
        "color": "#f0b27a"
    },

    "SILTCLAY": {
        "name": "Silty Clay",
        "pattern": "\\",
        "color": "#85929e"
    },

    "SANDLIME": {
        "name": "Sand-Limestone Mix",
        "pattern": "x",
        "color": "#f5b041"
    }

}

def lithology_editor_updated():

    st.subheader("Lithology Editor")

    required_cols = [
        "Top",
        "Bottom",
        "Lithology",
        "Volume",
        "Description"
    ]


    # =========================================================
    # TEMPLATE
    # =========================================================

    template_df = pd.DataFrame({
        "Top":[300,300],
        "Bottom":[400,400],
        "Lithology":["SAND","SHALE"],
        "Volume":[60,40],
        "Description":[
            "User description for SAND",
            "User description for SHALE"
        ]
    })


    # =========================================================
    # LIBRARY EXPORT
    # =========================================================

    library_df = pd.DataFrame({

        "Lithology": list(LITH_LIBRARY.keys()),

        "Name":
        [LITH_LIBRARY[k]["name"] for k in LITH_LIBRARY],

        "Pattern":
        [LITH_LIBRARY[k]["pattern"] for k in LITH_LIBRARY],

        "Color":
        [LITH_LIBRARY[k].get("color","#cccccc")
         for k in LITH_LIBRARY],

        "Hatch":
        [LITH_LIBRARY[k].get("hatch","")
         for k in LITH_LIBRARY]
    })


    output = io.BytesIO()

    with pd.ExcelWriter(output,
                        engine="xlsxwriter") as writer:

        library_df.to_excel(
            writer,
            sheet_name="Library",
            index=False
        )

        template_df.to_excel(
            writer,
            sheet_name="Template",
            index=False
        )


    st.download_button(
        "⬇ Download Lithology Template",
        output.getvalue(),
        file_name="lithology_template.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


    st.info(
        "Download template. Use Sheet 'Template' only."
    )


    # =========================================================
    # FILE UPLOAD
    # =========================================================

    uploaded_file = st.file_uploader(
        "Upload Lithology File",
        type=["xlsx", "csv"]
    )


    if uploaded_file:

        try:

            if uploaded_file.name.lower().endswith(".csv"):

                df_upload = pd.read_csv(uploaded_file)

            else:

                excel = pd.ExcelFile(uploaded_file)

                if "Template" in excel.sheet_names:

                    df_upload = pd.read_excel(
                        excel,
                        sheet_name="Template"
                    )

                else:

                    first_sheet = excel.sheet_names[0]

                    df_upload = pd.read_excel(
                        excel,
                        sheet_name=first_sheet
                    )

                    st.warning(
                        f"Sheet Template not found. Using {first_sheet}"
                    )


            df_upload.columns = (
                df_upload.columns.str.strip()
            )


            if not all(
                col in df_upload.columns
                for col in required_cols
            ):

                st.error(
                    f"File must contain columns:\n\n"
                    f"{', '.join(required_cols)}"
                )

            else:

                st.session_state.lith_table = (
                    df_upload.copy()
                )

                st.success(
                    "Lithology loaded successfully"
                )

        except Exception as e:

            st.error(f"Error loading file: {e}")


    # =========================================================
    # INIT TABLE
    # =========================================================

    if "lith_table" not in st.session_state:

        st.session_state.lith_table = (
            template_df.copy()
        )


    # =========================================================
    # EDITOR
    # =========================================================

    df = st.data_editor(

        st.session_state.lith_table,

        num_rows="dynamic",

        use_container_width=True,

        column_config={

            "Lithology":

            st.column_config.SelectboxColumn(

                options=list(LITH_LIBRARY.keys()),

                required=False

            ),

            "Description":

            st.column_config.TextColumn(

                max_chars=200

            )
        },

        key="lith_editor"
    )


    st.session_state.lith_table = df


    # =========================================================
    # CONVERT OUTPUT
    # =========================================================

    lith_data = []


    for (top,bottom), group in df.groupby(["Top","Bottom"]):

        group = group.dropna(
            subset=["Lithology","Volume"]
        )


        if len(group)==0:
            continue


        total = group["Volume"].sum()


        if total != 100:

            st.warning(
                f"Volume must equal 100% "
                f"at depth {top}-{bottom}"
            )

            continue


        lith = {}


        for _, row in group.iterrows():

            code = row["Lithology"]


            lith[code] = {

                "volume": row["Volume"],

                "description":
                row.get("Description",""),


                # NEW
                "color":
                LITH_LIBRARY.get(code,{})
                .get("color","#cccccc"),


                "hatch":
                LITH_LIBRARY.get(code,{})
                .get("hatch","")
            }


        lith_data.append({

            "top": top,

            "bottom": bottom,

            "lith": lith
        })


    return lith_data

# =========================================================
# PLOT TRACK PNG
# =========================================================
def plot_lithology_track_with_png(fig, lith_data, pattern_images, track_row, track_col, total_tracks):
    """
    Plot lithology track menggunakan PNG untuk pattern fill.
    X-axis linear 0–100, volume langsung sesuai %.
    """

    if not lith_data:
        return

    for zone in lith_data:
        top, bottom = zone["top"], zone["bottom"]
        zone_height = bottom - top
        x0 = 0  # start horizontal tiap zone

        for lith, data in zone["lith"].items():
            pct = data["volume"]
            if pct <= 0 or lith not in pattern_images:
                continue

            img = Image.open(pattern_images[lith])

            # vertical tiling
            tile_height = 10  # bisa disesuaikan
            n_tiles_y = max(1, ceil(zone_height / tile_height))
            sizey = zone_height / n_tiles_y
            sizex = pct

            for j in range(n_tiles_y):
                fig.add_layout_image(
                    dict(
                        source=img,
                        xref="x",
                        yref="y",
                        x=x0,
                        y=bottom - j*sizey,
                        sizex=sizex,
                        sizey=sizey,
                        sizing="stretch",
                        layer="below"
                    )
                )

            # hover transparan bar
            hover_text = f"{lith}<br>Top: {top}<br>Bottom: {bottom}<br>Volume: {pct}%"
            fig.add_trace(
                go.Bar(
                    x=[sizex],
                    y=[(top+bottom)/2],
                    base=x0,
                    width=[zone_height],
                    orientation="h",
                    marker=dict(color="rgba(0,0,0,0)"),
                    hovertemplate=hover_text,
                    showlegend=False
                )
            )

            x0 += sizex  # geser ke lith berikutnya

    # update axis
    fig.update_xaxes(range=[0,100], title="Volume")
    fig.update_yaxes(autorange="reversed")



def plot_lithology_track_update(fig, lith_data, pattern_images, track_row, track_col, total_tracks):
    if not lith_data:
        return

    # Dummy trace supaya subplot dibuat
    first_zone = lith_data[0]
    fig.add_trace(
        go.Scatter(
            x=[0, 100],
            y=[first_zone["top"], first_zone["bottom"]],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip"
        ),
        row=track_row,
        col=track_col
    )

    x0 = 0  # posisi horizontal cumulative

    # Loop tiap zone (depth)
    for zone in lith_data:
        top = zone["top"]
        bottom = zone["bottom"]
        zone_height = bottom - top

        # Loop tiap lithology di zone
        for lith, data in zone["lith"].items():
            pct = data["volume"]  # volume horizontal
            desc = data.get("description", "")
            if lith not in pattern_images:
                continue
                
            img = Image.open(pattern_images[lith])

            # Hover text
            hover_name = lith
            hover_text = f"<b>{hover_name}</b><br>{desc}<br>Top: {top}<br>Bottom: {bottom}<br>Volume: {pct}"

            # vertical tiling
            tile_height = 10  # bisa disesuaikan
            n_tiles_y = max(1, ceil(zone_height / tile_height))
            sizey = zone_height / n_tiles_y
            sizex = pct

            for j in range(n_tiles_y):
                fig.add_layout_image(
                    dict(
                        source=img,
                        xref="x",
                        yref="y",
                        x=x0,
                        y=bottom - j*sizey,
                        sizex=sizex,
                        sizey=sizey,
                        sizing="stretch",
                        layer="below"
                    )
                )

            # Invisible bar untuk hover
            fig.add_trace(
                go.Bar(
                    x=[sizex],
                    y=[(top+bottom)/2],
                    base=x0,
                    width=[zone_height],
                    orientation="h",
                    marker=dict(color="rgba(0,0,0,0)"),
                    hovertemplate=hover_text,
                    showlegend=False
                ),
                row=track_row,
                col=track_col
            )

            x0 += pct  # cumulative x position

    # Update axis
    fig.update_xaxes(range=[0, 100], title="Volume", row=track_row, col=track_col)
    fig.update_yaxes(autorange="reversed", title="Depth", row=track_row, col=track_col)
    
    
    
# =========================================================
# STREAMLIT EDITOR WITH USER DESCRIPTION (UPDATED WITH XMIN/XMAX)
# =========================================================
def lithology_editor_new():
    st.subheader("Lithology Editor")
    required_cols = ["Top","Bottom","Lithology","Volume","Description"]

    # =========================================================
    # WARNING: xmin/xmax akan digunakan sebagai volume
    # =========================================================
    st.warning(
        "⚠ X_min and X_max akan dihitung otomatis dari Volume "
        "dan digunakan sebagai posisi horizontal (Volume %) di plot."
    )

    # =========================================================
    # DOWNLOAD TEMPLATE WITH LIBRARY
    # =========================================================
    template_df = pd.DataFrame({
        "Top":[300,300],
        "Bottom":[400,400],
        "Lithology":["SAND","SHALE"],
        "Volume":[60,40],
        "Description":["User description for SAND","User description for SHALE"]
    })

    library_df = pd.DataFrame({
        "Lithology": list(LITH_LIBRARY.keys()),
        "Name": [LITH_LIBRARY[k]["name"] for k in LITH_LIBRARY],
        "Pattern": [LITH_LIBRARY[k]["pattern"] for k in LITH_LIBRARY]
    })

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        library_df.to_excel(writer, sheet_name="Library", index=False)
        template_df.to_excel(writer, sheet_name="Template", index=False)

    st.download_button(
        "⬇ Download Lithology Template",
        output.getvalue(),
        file_name="lithology_template.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    st.info(
        "Download template. Use Sheet 'Template' only. "
        "Do NOT upload Library sheet."
    )

    # =========================================================
    # FILE UPLOAD
    # =========================================================
    uploaded_file = st.file_uploader(
        "Upload Lithology File",
        type=["xlsx","csv"]
    )

    if uploaded_file:
        try:
            if uploaded_file.name.endswith(".csv"):
                df_upload = pd.read_csv(uploaded_file)
            else:
                df_upload = pd.read_excel(uploaded_file, sheet_name="Template")
            if not all(col in df_upload.columns for col in required_cols):
                st.error(f"File must contain {', '.join(required_cols)}")
            else:
                st.session_state.lith_table = df_upload
                st.success("Lithology loaded")
        except Exception as e:
            st.error(f"Error loading file: {e}")

    # =========================================================
    # INIT TABLE
    # =========================================================
    if "lith_table" not in st.session_state or \
       not all(col in st.session_state.lith_table.columns for col in required_cols):
        st.session_state.lith_table = template_df.copy()

    # =========================================================
    # INTERACTIVE TABLE
    # =========================================================
    df = st.data_editor(
        st.session_state.lith_table,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Lithology":
            st.column_config.SelectboxColumn(
                options=list(LITH_LIBRARY.keys()),
                required=False
            ),
            "Description":
            st.column_config.TextColumn(
                max_chars=200,
                help="Masukkan deskripsi lithology"
            )
        },
        key="lith_editor"
    )

    st.session_state.lith_table = df

    # =========================================================
    # CONVERT TO lith_data WITH XMIN/XMAX
    # =========================================================
    lith_data = []
    for (top,bottom), group in df.groupby(["Top","Bottom"]):
        group = group.dropna(subset=["Lithology","Volume"])

        if len(group) == 0:
            continue

        total = group["Volume"].sum()
        if total != 100:
            st.warning(f"Volume must equal 100% at depth {top}-{bottom}")
            continue

        # hitung x_min/x_max
        accum = 0
        lith = {}
        for _, row in group.iterrows():
            vol = row["Volume"]
            lith_name = row["Lithology"]
            lith[lith_name] = {
                "volume": vol,
                "description": row.get("Description",""),
                "x_min": accum,
                "x_max": accum + vol
            }
            accum += vol

        lith_data.append({
            "top": top,
            "bottom": bottom,
            "lith": lith
        })

    return lith_data
    
    
# =========================================================
# PLOT TRACK NEW
# =========================================================
def plot_lithology_track_new(fig, lith_data, pattern_images, track_col, track_row, total_tracks):
    if not lith_data:
        return

    # dummy trace supaya subplot axis dibuat
    fig.add_trace(
        go.Scatter(
            x=[0, 100],
            y=[lith_data[0]["top"], lith_data[0]["bottom"]],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip"
        ),
        row=track_row,
        col=track_col
    )

    axis_number = (track_row-1)*total_tracks + track_col
    xref = "x" if axis_number==1 else f"x{axis_number}"
    yref = "y" if axis_number==1 else f"y{axis_number}"

    # LOOP ZONE
    for zone in lith_data:
        top = zone["top"]
        bottom = zone["bottom"]
        zone_height = bottom - top

        for lith, data in zone["lith"].items():
            if lith not in pattern_images:
                st.warning(f"No pattern found for lithology: {lith}")
                continue

            img = Image.open(pattern_images[lith])
            x_min = data.get("x_min",0)
            x_max = data.get("x_max",0)
            sizex_total = x_max - x_min

            img = Image.open(pattern_images[lith])

            # jumlah tile horizontal dan vertical
            n_tiles_x = max(1, ceil((x_max - x_min) / 8))  # bisa ganti 10 sesuai detail
            n_tiles_y = max(1, ceil((bottom - top) / 8))   # bisa ganti 10 sesuai detail

            sizex_tile = (x_max - x_min) / n_tiles_x
            sizey_tile = (bottom - top) / n_tiles_y

            for i in range(n_tiles_x):
                for j in range(n_tiles_y):
                    fig.add_layout_image(
                        dict(
                            source=img,
                            xref=xref,
                            yref=yref,
                            x=x_min + i*sizex_tile,
                            y=top + j*sizey_tile,
                            sizex=sizex_tile,
                            sizey=sizey_tile,
                            sizing="fill",
                            layer="below",
                            xanchor="left",
                            yanchor="top"
                        )
                    )
            # hover invisible bar
            hover_name = LITH_LIBRARY.get(lith, {}).get("name", lith)
            hover_text = (
                f"<b>{hover_name}</b><br>"
                f"{data.get('description','')}<br>"
                f"Top: {top}<br>"
                f"Bottom: {bottom}<br>"
                f"Volume: {data.get('volume',0)}%"
            )

            fig.add_trace(
                go.Bar(
                    x=[sizex_total],
                    y=[(top+bottom)/2],
                    base=x_min,
                    width=[zone_height],
                    orientation="h",
                    marker=dict(color="rgba(0,0,0,0)"),
                    hovertemplate=hover_text,
                    showlegend=False
                ),
                row=track_row,
                col=track_col
            )

    # update axis
    min_top = min([z["top"] for z in lith_data])
    max_bottom = max([z["bottom"] for z in lith_data])
    fig.update_xaxes(range=[0,100], visible=True, title="Volume", row=track_row, col=track_col)
    fig.update_yaxes(range=[min_top,max_bottom], autorange=False, row=track_row, col=track_col)