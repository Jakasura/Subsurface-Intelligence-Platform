import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from PIL import Image
import io
from math import ceil


pattern_images = {
    "SAND":"patterns/sand.png",
    "LIME":"patterns/lime.png",
    "SHALE":"patterns/shale.png",
    "COAL":"patterns/coal.png",
    "DOLO": "patterns/dolo.png",
    "SILT": "patterns/silt.png",
    "CLAY": "patterns/clay.png",
    "GRAV": "patterns/grav.png",
    "MUD": "patterns/mud.png",
    "BAS": "patterns/bas.png",
    "CHERT": "patterns/chert.png",
    "SANDYSH": "patterns/sandysh.png",
    "LIMYSH": "patterns/limysh.png",
    "MARL": "patterns/marl.png",
    "FOSSIL": "patterns/fossil.png",
    "TILL": "patterns/till.png",
    "GYP": "patterns/gyp.png",
    "ANHY": "patterns/anhy.png",
    "SILTCLAY": "patterns/siltclay.png",
    "SANDLIME": "patterns/sandlime.png"
}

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
# STREAMLIT EDITOR WITH PNG
# =========================================================
LITH_LIBRARY = {
    "SAND": {"name": "Sandstone", "pattern": "patterns/sand.png"},
    "LIME": {"name": "Limestone", "pattern": "patterns/lime.png"},
    "SHALE": {"name": "Shale", "pattern": "patterns/shale.png"},
    "COAL": {"name": "Coal", "pattern": "patterns/coal.png"},
    "DOLO": {"name": "Dolomite", "pattern": "patterns/dolo.png"},
    "SILT": {"name": "Siltstone", "pattern": "patterns/silt.png"},
    "CLAY": {"name": "Claystone", "pattern": "patterns/clay.png"},
    "GRAV": {"name": "Gravel", "pattern": "patterns/grav.png"},
    "MUD": {"name": "Mudstone", "pattern": "patterns/mud.png"},
    "BAS": {"name": "Basalt", "pattern": "patterns/bas.png"},
    "CHERT": {"name": "Chert", "pattern": "patterns/chert.png"},
    "SANDYSH": {"name": "Sandy Shale", "pattern": "patterns/sandysh.png"},
    "LIMYSH": {"name": "Limestone Shale", "pattern": "patterns/limysh.png"},
    "MARL": {"name": "Marl", "pattern": "patterns/marl.png"},
    "FOSSIL": {"name": "Fossiliferous Limestone", "pattern": "patterns/fossil.png"},
    "TILL": {"name": "Glacial Till", "pattern": "patterns/till.png"},
    "GYP": {"name": "Gypsum", "pattern": "patterns/gyp.png"},
    "ANHY": {"name": "Anhydrite", "pattern": "patterns/anhy.png"},
    "SILTCLAY": {"name": "Silty Clay", "pattern": "patterns/siltclay.png"},
    "SANDLIME": {"name": "Sand-Limestone", "pattern": "patterns/sandlime.png"},
}
    
    
# =========================================================
# STREAMLIT EDITOR PNG
# =========================================================
def lithology_editor_png():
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
# PLOT TRACK PNG
# =========================================================
def plot_lithology_track_png(fig, lith_data, pattern_images, track_col, track_row, total_tracks):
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
    
    

# =========================================================
# NEW VERSION LITHOLOGY TRACK WITHOUT PNG
# =========================================================  
LITH_LIBRARY_A = {
    "SAND": {"name":"Sandstone","color":"#f4d03f","pattern_style":"dots"},
    "LIME": {"name":"Limestone","color":"#3498db","pattern_style":"diagonal_lines"},
    "SHALE": {"name":"Shale","color":"#95a5a6","pattern_style":"horizontal_lines"},
    "COAL": {"name":"Coal","color":"#2c3e50","pattern_style":"dots"},
    "DOLO": {"name":"Dolomite","color":"#e67e22","pattern_style":"grid"},
    "SILT": {"name":"Siltstone","color":"#d35400","pattern_style":"small_dots"},
    "CLAY": {"name":"Claystone","color":"#a569bd","pattern_style":"dots_lines"},
    "GRAV": {"name":"Gravel","color":"#7f8c8d","pattern_style":"circles"},
    "MUD": {"name":"Mudstone","color":"#5d6d7e","pattern_style":"horizontal_dashes"},
    "BAS": {"name":"Basalt","color":"#17202a","pattern_style":"vertical_lines"},
    "CHERT": {"name":"Chert","color":"#1abc9c","pattern_style":"crosshatch"},
    "SANDYSH": {"name":"Sandy Shale","color":"#b7950b","pattern_style":"dots_diagonal"},
    "LIMYSH": {"name":"Limestone Shale","color":"#2e86c1","pattern_style":"diagonal_cross"},
    "MARL": {"name":"Marl","color":"#52be80","pattern_style":"dots_grid"},
    "FOSSIL": {"name":"Fossiliferous Limestone","color":"#48c9b0","pattern_style":"fossil_pattern"},
    "TILL": {"name":"Glacial Till","color":"#af7ac5","pattern_style":"mixed_circles"},
    "GYP": {"name":"Gypsum","color":"#f7dc6f","pattern_style":"diamond_grid"},
    "ANHY": {"name":"Anhydrite","color":"#f0b27a","pattern_style":"squares"},
    "SILTCLAY": {"name":"Silty Clay","color":"#85929e","pattern_style":"dots_small"},
    "SANDLIME": {"name":"Sand-Limestone Mix","color":"#f5b041","pattern_style":"dots_vertical"}
}

def lithology_editor_pattern():
    st.subheader("Lithology Editor")
    required_cols = ["Top","Bottom","Lithology","Volume","Description"]

    # =========================================================
    # TEMPLATE
    # =========================================================
    template_df = pd.DataFrame({
        "Top":[300,300],
        "Bottom":[400,400],
        "Lithology":["SAND","SHALE"],
        "Volume":[60,40],
        "Description":["User description for SAND","User description for SHALE"]
    })

    # =========================================================
    # LIBRARY EXPORT
    # =========================================================
    library_df = pd.DataFrame({
        "Lithology": list(LITH_LIBRARY_A.keys()),
        "Name": [LITH_LIBRARY_A[k]["name"] for k in LITH_LIBRARY_A],
        "Pattern": [LITH_LIBRARY_A[k].get("pattern_style","") for k in LITH_LIBRARY_A],
        "Color": [LITH_LIBRARY_A[k].get("color","#cccccc") for k in LITH_LIBRARY_A],
        "Hatch": [LITH_LIBRARY_A[k].get("hatch","") for k in LITH_LIBRARY_A]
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
    st.info("Download template. Use Sheet 'Template' only.")

    # =========================================================
    # FILE UPLOAD
    # =========================================================
    uploaded_file = st.file_uploader("Upload Lithology File", type=["xlsx","csv"])
    if uploaded_file:
        try:
            if uploaded_file.name.lower().endswith(".csv"):
                df_upload = pd.read_csv(uploaded_file)
            else:
                excel = pd.ExcelFile(uploaded_file)
                sheet_name = "Template" if "Template" in excel.sheet_names else excel.sheet_names[0]
                df_upload = pd.read_excel(excel, sheet_name=sheet_name)
                if sheet_name!="Template":
                    st.warning(f"Sheet Template not found. Using {sheet_name}")
            df_upload.columns = df_upload.columns.str.strip()
            if not all(col in df_upload.columns for col in required_cols):
                st.error(f"File must contain columns:\n{', '.join(required_cols)}")
            else:
                st.session_state.lith_table = df_upload.copy()
                st.success("Lithology loaded successfully")
        except Exception as e:
            st.error(f"Error loading file: {e}")

    # =========================================================
    # INIT TABLE
    # =========================================================
    if "lith_table" not in st.session_state:
        st.session_state.lith_table = template_df.copy()

    # =========================================================
    # EDITOR
    # =========================================================
    df = st.data_editor(
        st.session_state.lith_table,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Lithology": st.column_config.SelectboxColumn(options=list(LITH_LIBRARY_A.keys()), required=False),
            "Description": st.column_config.TextColumn(max_chars=200)
        },
        key="lith_editor"
    )
    st.session_state.lith_table = df

    # =========================================================
    # CONVERT OUTPUT
    # =========================================================
    lith_data = []
    for (top,bottom), group in df.groupby(["Top","Bottom"]):
        group = group.dropna(subset=["Lithology","Volume"])
        if len(group)==0: continue
        total = group["Volume"].sum()
        if total!=100:
            st.warning(f"Volume must equal 100% at depth {top}-{bottom}")
            continue

        lith, x_cursor = {}, 0
        for _, row in group.iterrows():
            code = row["Lithology"]
            vol = row["Volume"]
            x_min, x_max = x_cursor, x_cursor+vol
            lith[code] = {
                "volume": vol,
                "description": row.get("Description",""),
                "color": LITH_LIBRARY_A.get(code,{}).get("color","#cccccc"),
                "hatch": LITH_LIBRARY_A.get(code,{}).get("pattern_style",""),  # ⚡ update ke pattern_style
                "x_min": x_min,
                "x_max": x_max
            }
            x_cursor += vol

        lith_data.append({"top":top,"bottom":bottom,"lith":lith})

    return lith_data

# def get_axis_ref(fig, row, col):

    # subplot_ref = fig._get_subplot_ref(row, col)

    # xaxis = subplot_ref[0]
    # yaxis = subplot_ref[1]

    # xref, yref = get_axis_ref(fig, track_row, track_col)

    # return xref, yref
 
# =========================================================
# PLOT LITHOLOGY TRACK WITHOUT PNG
# =========================================================
# def plot_lithology_track_pattern(fig, lith_data, track_col, track_row, total_tracks):
    # if not lith_data:
        # return
    
    # # Dummy trace untuk membuat subplot axis
    # fig.add_trace(go.Scatter(
        # x=[0, 100], y=[lith_data[0]["top"], lith_data[0]["bottom"]],
        # mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"
    # ), row=track_row, col=track_col)
    
    # xref = f"x{fig._get_subplot_ref(track_row, track_col)[0][1:]}"
    # yref = f"y{fig._get_subplot_ref(track_row, track_col)[1][1:]}"    
    # for zone in lith_data:
        # top, bottom = zone["top"], zone["bottom"]
        # zone_height = bottom - top
        
        # for lith, data in zone["lith"].items():
            # x_min, x_max = data["x_min"], data["x_max"]
            # width = x_max - x_min
            # color = data.get("color", "#cccccc")
            # pattern = LITH_LIBRARY_A.get(lith, {}).get("pattern_style", "")
            
            # # Rectangle utama
            # fig.add_shape(
                # type="rect",
                # x0=x_min,
                # x1=x_max,
                # y0=top,
                # y1=bottom,
                # line=dict(width=0.5, color="black"),
                # fillcolor=color,
                # layer="below",

                # row=track_row,
                # col=track_col
            # )
            
            # # =================================
            # # PATTERN STYLE
            # # =================================
            # spacing_x = max(2, width / 10)
            # spacing_y = max(2, zone_height / 10)
            
            # if pattern == "dots":
                # y = top
                # while y <= bottom:
                    # x = x_min
                    # while x <= x_max:
                        # fig.add_shape(
                            # type="circle",
                            # x0=x, x1=x+2, y0=y, y1=y+2,
                            # line=dict(color="black"),
                            # fillcolor="black",  # ⚡ tambahkan ini
                            # xref=xref, yref=yref
                        # )
                        # x += spacing_x
                    # y += spacing_y
            
            # if pattern == "small_dots":
                # y = top
                # while y <= bottom:
                    # x = x_min
                    # while x <= x_max:
                        # fig.add_shape(
                            # type="circle",
                            # x0=x, x1=x+1, y0=y, y1=y+1,
                            # line=dict(color="black"),
                            # fillcolor="black",  # ⚡ tambahkan ini
                            # xref=xref, yref=yref
                        # )
                        # x += spacing_x
                    # y += spacing_y
            
            # elif pattern == "horizontal_lines":
                # y = top
                # while y <= bottom:
                    # fig.add_shape(type="line",
                                  # x0=x_min, x1=x_max, y0=y, y1=y,
                                  # line=dict(color="black", width=1),
                                  # xref=xref, yref=yref)
                    # y += spacing_y
            
            # elif pattern == "vertical_lines":
                # x = x_min
                # while x <= x_max:
                    # fig.add_shape(type="line",
                                  # x0=x, x1=x, y0=top, y1=bottom,
                                  # line=dict(color="black", width=1),
                                  # xref=xref, yref=yref)
                    # x += spacing_x
            
            # elif pattern == "diagonal_lines":
                # fig.add_shape(type="line",
                              # x0=x_min, x1=x_max, y0=bottom, y1=top,
                              # line=dict(color="black", width=1),
                              # xref=xref, yref=yref)
            
            
            # elif pattern == "dots_lines":
                # # horizontal lines + dots
                # y = top
                # while y <= bottom:
                    # fig.add_shape(type="line",
                                  # x0=x_min, x1=x_max, y0=y, y1=y,
                                  # line=dict(color="black", width=1),
                                  # xref=xref, yref=yref)
                    # y += spacing_y
                # x = x_min
                # while x <= x_max:
                    # fig.add_shape(type="circle",
                                  # x0=x, x1=x+2, y0=top, y1=top+2,
                                  # line=dict(color="black"), xref=xref, yref=yref)
                    # x += spacing_x
            
            # elif pattern == "horizontal_dashes":
                # y = top
                # while y <= bottom:
                    # fig.add_shape(type="line",
                                  # x0=x_min, x1=x_min+width/2, y0=y, y1=y,
                                  # line=dict(color="black", width=1),
                                  # xref=xref, yref=yref)
                    # y += spacing_y
            
            # elif pattern == "crosshatch":
                # offset = 0
                # while offset <= width + zone_height:
                    # fig.add_shape(type="line",
                                  # x0=x_min+offset, y0=bottom,
                                  # x1=x_min+offset-zone_height, y1=top,
                                  # line=dict(color="black", width=1),
                                  # xref=xref, yref=yref)
                    # fig.add_shape(type="line",
                                  # x0=x_min+offset, y0=top,
                                  # x1=x_min+offset-zone_height, y1=bottom,
                                  # line=dict(color="black", width=1),
                                  # xref=xref, yref=yref)
                    # offset += spacing_x
            
            # elif pattern == "diagonal_cross":
                # offset = 0
                # while offset <= width + zone_height:
                    # fig.add_shape(type="line",
                                  # x0=x_min+offset, y0=bottom,
                                  # x1=x_min+offset-zone_height, y1=top,
                                  # line=dict(color="black", width=1),
                                  # xref=xref, yref=yref)
                    # fig.add_shape(type="line",
                                  # x0=x_min+offset, y0=top,
                                  # x1=x_min+offset-zone_height, y1=bottom,
                                  # line=dict(color="black", width=1),
                                  # xref=xref, yref=yref)
                    # offset += spacing_x
            
            # elif pattern == "dots_grid":
                # y = top
                # while y <= bottom:
                    # x = x_min
                    # while x <= x_max:
                        # fig.add_shape(type="circle",
                                      # x0=x, x1=x+2, y0=y, y1=y+2,
                                      # line=dict(color="black"), xref=xref, yref=yref)
                        # x += spacing_x
                    # y += spacing_y
            
            # elif pattern == "dots_diagonal":
                # x = x_min
                # while x <= x_max:
                    # fig.add_shape(type="circle",
                                  # x0=x, x1=x+2, y0=top+(x-x_min), y1=top+(x-x_min)+2,
                                  # line=dict(color="black"), xref=xref, yref=yref)
                    # x += spacing_x
            
            # elif pattern == "mixed_circles":
                # y = top
                # while y <= bottom:
                    # x = x_min
                    # while x <= x_max:
                        # fig.add_shape(type="circle",
                                      # x0=x, x1=x+3, y0=y, y1=y+3,
                                      # line=dict(color="black"), xref=xref, yref=yref)
                        # fig.add_shape(type="circle",
                                      # x0=x+2, x1=x+5, y0=y+2, y1=y+5,
                                      # line=dict(color="black"), xref=xref, yref=yref)
                        # x += spacing_x
                    # y += spacing_y
            
            # elif pattern == "fossil_pattern":
                # y = top
                # while y <= bottom:
                    # x = x_min
                    # while x <= x_max:
                        # fig.add_shape(type="circle",
                                      # x0=x, x1=x+4, y0=y, y1=y+4,
                                      # line=dict(color="black"), xref=xref, yref=yref)
                        # x += spacing_x*2
                    # y += spacing_y*2
            
            # elif pattern == "diamond_grid":
                # y = top
                # while y <= bottom:
                    # x = x_min
                    # while x <= x_max:
                        # fig.add_shape(type="path",
                                      # path=f"M {x},{y} L {x+4},{y+2} L {x},{y+4} L {x-4},{y+2} Z",
                                      # line=dict(color="black"), xref=xref, yref=yref)
                        # x += spacing_x
                    # y += spacing_y
            
            # elif pattern == "squares":
                # y = top
                # while y <= bottom:
                    # x = x_min
                    # while x <= x_max:
                        # fig.add_shape(type="rect",
                                      # x0=x, x1=x+3, y0=y, y1=y+3,
                                      # line=dict(color="black"), xref=xref, yref=yref)
                        # x += spacing_x
                    # y += spacing_y
            
            # elif pattern == "circles":
                # y = top
                # while y <= bottom:
                    # x = x_min
                    # while x <= x_max:
                        # fig.add_shape(type="circle",
                                      # x0=x, x1=x+4, y0=y, y1=y+4,
                                      # line=dict(color="black"), xref=xref, yref=yref)
                        # x += spacing_x
                    # y += spacing_y
            
            # elif pattern == "dots_vertical":
                # x = x_min
                # while x <= x_max:
                    # y = top
                    # while y <= bottom:
                        # fig.add_shape(type="circle",
                                      # x0=x, x1=x+2, y0=y, y1=y+2,
                                      # line=dict(color="black"), xref=xref, yref=yref)
                        # y += spacing_y
                    # x += spacing_x
            
            # elif pattern == "solid_black":
                # fig.add_shape(type="rect", x0=x_min, x1=x_max, y0=top, y1=bottom,
                              # line=dict(width=0), fillcolor="black",
                              # xref=xref, yref=yref)
            
            # # =================================
            # # HOVER TRACE
            # # =================================
            # hover_name = LITH_LIBRARY_A.get(lith, {}).get("name", lith)
            # hover_text = f"<b>{hover_name}</b><br>{data.get('description','')}<br>Top:{top}<br>Bottom:{bottom}<br>Volume:{data.get('volume',0)}%"
            # fig.add_trace(go.Bar(x=[width], y=[(top+bottom)/2], base=x_min,
                                 # width=[zone_height], orientation="h",
                                 # marker=dict(color="rgba(0,0,0,0)"),
                                 # hovertemplate=hover_text, showlegend=False),
                          # row=track_row, col=track_col)
    
    # # Update axis
    # min_top = min(z["top"] for z in lith_data)
    # max_bottom = max(z["bottom"] for z in lith_data)
    # fig.update_xaxes(range=[0,100], visible=True, title="Volume", row=track_row, col=track_col)
    # fig.update_yaxes(range=[min_top,max_bottom], autorange=False, row=track_row, col=track_col)
    


def plot_lithology_track_pattern(fig, lith_data, track_col, track_row, total_tracks, theme="dark"):
    if not lith_data:
        return

    fig.add_trace(go.Scatter(x=[0,100],y=[lith_data[0]["top"], lith_data[-1]["bottom"]],
                             mode="lines",line=dict(width=0),
                             showlegend=False,hoverinfo="skip"),
                  row=track_row,col=track_col)

    for zone in lith_data:
        top,bottom=zone["top"],zone["bottom"]
        zone_height=bottom-top

        for lith,data in zone["lith"].items():
            x_min,x_max=data["x_min"],data["x_max"]
            width=x_max-x_min
            color=data.get("color","#cccccc")
            pattern=LITH_LIBRARY_A.get(lith,{}).get("pattern_style","")

            fig.add_shape(type="rect",x0=x_min,x1=x_max,y0=top,y1=bottom,
                          line=dict(width=0.5,color="black"),fillcolor=color,
                          layer="below",row=track_row,col=track_col)

            spacing_x=max(2,width/10)
            spacing_y=max(2,zone_height/10)

            def add_circle(x,y,size=2):
                fig.add_shape(type="circle",x0=x,x1=x+size,y0=y,y1=y+size,
                              line=dict(color="black"),fillcolor="black",
                              row=track_row,col=track_col)

            def add_line(x0,y0,x1,y1):
                fig.add_shape(type="line",x0=x0,y0=y0,x1=x1,y1=y1,
                              line=dict(color="black",width=1),
                              row=track_row,col=track_col)

            if pattern in ["dots","small_dots"]:
                size=1 if pattern=="small_dots" else 2
                y=top
                while y<=bottom:
                    x=x_min
                    while x<=x_max:
                        add_circle(x,y,size); x+=spacing_x
                    y+=spacing_y

            elif pattern=="horizontal_lines":
                y=top
                while y<=bottom:
                    add_line(x_min,y,x_max,y); y+=spacing_y

            elif pattern=="vertical_lines":
                x=x_min
                while x<=x_max:
                    add_line(x,top,x,bottom); x+=spacing_x

            elif pattern=="diagonal_lines":
                add_line(x_min,bottom,x_max,top)

            elif pattern=="grid":
                y=top
                while y<=bottom:
                    add_line(x_min,y,x_max,y); y+=spacing_y
                x=x_min
                while x<=x_max:
                    add_line(x,top,x,bottom); x+=spacing_x

            elif pattern=="dots_lines":
                y=top
                while y<=bottom:
                    add_line(x_min,y,x_max,y); y+=spacing_y
                x=x_min
                while x<=x_max:
                    add_circle(x,top); x+=spacing_x

            elif pattern=="horizontal_dashes":
                y=top
                while y<=bottom:
                    add_line(x_min,y,x_min+width/2,y); y+=spacing_y

            elif pattern in ["crosshatch","diagonal_cross"]:
                offset=0
                while offset<=width+zone_height:
                    add_line(x_min+offset,bottom,x_min+offset-zone_height,top)
                    add_line(x_min+offset,top,x_min+offset-zone_height,bottom)
                    offset+=spacing_x

            elif pattern=="dots_grid":
                y=top
                while y<=bottom:
                    x=x_min
                    while x<=x_max:
                        add_circle(x,y); x+=spacing_x
                    y+=spacing_y

            elif pattern=="dots_diagonal":
                x=x_min
                while x<=x_max:
                    add_circle(x,top+(x-x_min)); x+=spacing_x

            elif pattern=="mixed_circles":
                y=top
                while y<=bottom:
                    x=x_min
                    while x<=x_max:
                        add_circle(x,y,3); add_circle(x+2,y+2,3)
                        x+=spacing_x
                    y+=spacing_y

            elif pattern=="fossil_pattern":
                y=top
                while y<=bottom:
                    x=x_min
                    while x<=x_max:
                        add_circle(x,y,4); x+=spacing_x*2
                    y+=spacing_y*2

            elif pattern=="diamond_grid":
                y=top
                while y<=bottom:
                    x=x_min
                    while x<=x_max:
                        fig.add_shape(type="path",
                                      path=f"M {x},{y} L {x+4},{y+2} L {x},{y+4} L {x-4},{y+2} Z",
                                      line=dict(color="black"),
                                      row=track_row,col=track_col)
                        x+=spacing_x
                    y+=spacing_y

            elif pattern=="squares":
                y=top
                while y<=bottom:
                    x=x_min
                    while x<=x_max:
                        fig.add_shape(type="rect",x0=x,x1=x+3,y0=y,y1=y+3,
                                      line=dict(color="black"),
                                      row=track_row,col=track_col)
                        x+=spacing_x
                    y+=spacing_y

            elif pattern=="circles":
                y=top
                while y<=bottom:
                    x=x_min
                    while x<=x_max:
                        add_circle(x,y,4); x+=spacing_x
                    y+=spacing_y

            elif pattern=="dots_vertical":
                x=x_min
                while x<=x_max:
                    y=top
                    while y<=bottom:
                        add_circle(x,y); y+=spacing_y
                    x+=spacing_x

            elif pattern=="solid_black":
                fig.add_shape(type="rect",x0=x_min,x1=x_max,y0=top,y1=bottom,
                              line=dict(width=0),fillcolor="black",
                              row=track_row,col=track_col)

            hover_name=LITH_LIBRARY_A.get(lith,{}).get("name",lith)
            hover_text=f"<b>{hover_name}</b><br>{data.get('description','')}<br>Top:{top}<br>Bottom:{bottom}<br>Volume:{data.get('volume',0)}%"

            fig.add_trace(go.Bar(x=[width],y=[(top+bottom)/2],base=x_min,
                                 width=[zone_height],orientation="h",
                                 marker=dict(color="rgba(0,0,0,0)"),
                                 hovertemplate=hover_text,showlegend=False),
                          row=track_row,col=track_col)

    min_top=min(z["top"] for z in lith_data)
    max_bottom=max(z["bottom"] for z in lith_data)
    theme = theme.lower()
    axis_color = "black" if theme == "light" else "white"
    fig.update_xaxes(
        range=[0,100],
        title=dict(
            text="Volume",
            font=dict(color=axis_color)
        ),

        tickfont=dict(color=axis_color),

        linecolor=axis_color,
        tickcolor=axis_color,

        showline=True,

        row=track_row,
        col=track_col
    )
    fig.update_yaxes(range=[max_bottom,min_top],autorange=False,row=track_row,col=track_col)


# =========================================================
# HEADER
# =========================================================
def add_lithology_header_pattern(fig, lith_data, track_col, track_row, total_tracks, fig_width_px=1000, theme="dark"):
    if not lith_data:
        return

    used_lith = set()
    for zone in lith_data:
        for lith in zone["lith"].keys():
            used_lith.add(lith)
    if not used_lith:
        return

    axis_index = track_col
    xaxis_name = "xaxis" if axis_index == 1 else f"xaxis{axis_index}"
    yaxis_name = "yaxis" if axis_index == 1 else f"yaxis{axis_index}"

    x_domain, y_domain = fig.layout[xaxis_name].domain, fig.layout[yaxis_name].domain
    x_start, x_end = x_domain
    y_bottom, y_top = y_domain

    track_width = x_end - x_start  # domain fraction
    track_width_px = track_width * fig_width_px  # lebar track dalam pixel

    BOX = 35
    SPACING_X = 15
    SPACING_Y = 2
    TEXT_HEIGHT = 12

    text_color = "white" if theme == "dark" else "black"

    # Hitung lebar kolom: BOX + jarak horizontal + perkiraan lebar teks
    COL_WIDTH = BOX + SPACING_X + 50  # 50px perkiraan lebar teks

    # Jumlah kolom sesuai lebar track subplot
    max_col = max(1, int(track_width_px // COL_WIDTH))

    start_x_px = SPACING_X
    start_y_px = -BOX - TEXT_HEIGHT - 5

    # Fungsi konversi pixel -> paper coordinate (track dinamis)
    def px_to_paper_x(px):
        return x_start + px / fig_width_px * track_width

    def px_to_paper_y(px):
        return y_top + px / fig_width_px

    for i, lith in enumerate(sorted(used_lith)):
        col = i % max_col
        row = i // max_col

        x_px = start_x_px + col * COL_WIDTH
        y_px = start_y_px - row * (BOX + TEXT_HEIGHT + SPACING_Y)

        x_pos = px_to_paper_x(x_px)
        y_pos = px_to_paper_y(y_px)

        lib = LITH_LIBRARY.get(lith, {})
        name = lib.get("name", lith)
        color = lib.get("color", "#cccccc")
        pattern = lib.get("pattern_style", "")

        # MAIN BOX
        fig.add_shape(
            type="rect",
            xref="paper", yref="paper",
            xsizemode="pixel", ysizemode="pixel",
            xanchor=x_pos, yanchor=y_pos,
            x0=0, x1=BOX, y0=0, y1=BOX,
            fillcolor=color, line=dict(color="black"), layer="above"
        )

        # Fungsi pattern
        def circle(px, py, r=2):
            fig.add_shape(
                type="circle",
                xref="paper", yref="paper",
                xsizemode="pixel", ysizemode="pixel",
                xanchor=x_pos, yanchor=y_pos,
                x0=px, x1=px + r, y0=py, y1=py + r,
                fillcolor="black", line=dict(width=0), layer="above"
            )

        def line(px0, py0, px1, py1):
            fig.add_shape(
                type="line",
                xref="paper", yref="paper",
                xsizemode="pixel", ysizemode="pixel",
                xanchor=x_pos, yanchor=y_pos,
                x0=px0, y0=py0, x1=px1, y1=py1,
                line=dict(color="black", width=1),
                layer="above"
            )

        # Gambar pattern sesuai style
        if pattern in ["dots", "dots_small", "small_dots"]:
            spacing = 6 if pattern == "dots" else 4
            radius = 2 if pattern == "dots" else 1
            for px in range(3, BOX, spacing):
                for py in range(3, BOX, spacing):
                    circle(px, py, radius)
        elif pattern == "horizontal_lines":
            for py in range(4, BOX, 5):
                line(0, py, BOX, py)
        elif pattern == "vertical_lines":
            for px in range(4, BOX, 5):
                line(px, 0, px, BOX)
        elif pattern == "diagonal_lines":
            line(0, BOX, BOX, 0)
        elif pattern == "horizontal_dashes":
            for py in range(4, BOX, 6):
                line(0, py, BOX//2, py)
        elif pattern == "grid":
            for py in range(4, BOX, 5):
                line(0, py, BOX, py)
            for px in range(4, BOX, 5):
                line(px, 0, px, BOX)
        elif pattern in ["crosshatch", "diagonal_cross"]:
            line(0, 0, BOX, BOX)
            line(0, BOX, BOX, 0)
        elif pattern == "dots_lines":
            for py in range(4, BOX, 5):
                line(0, py, BOX, py)
            for px in range(4, BOX, 6):
                circle(px, 4, 2)
        elif pattern == "dots_grid":
            for px in range(4, BOX, 6):
                for py in range(4, BOX, 6):
                    circle(px, py, 2)
        elif pattern == "dots_diagonal":
            for i in range(4, BOX, 6):
                circle(i, i, 2)
        elif pattern == "mixed_circles":
            for px in range(4, BOX, 8):
                for py in range(4, BOX, 8):
                    circle(px, py, 2)
                    circle(px + 3, py + 3, 2)
        elif pattern == "fossil_pattern":
            for px in range(5, BOX, 8):
                for py in range(5, BOX, 8):
                    circle(px, py, 3)
        elif pattern == "diamond_grid":
            for px in range(6, BOX, 8):
                for py in range(6, BOX, 8):
                    fig.add_shape(
                        type="path",
                        path=f"M {x_pos + px},{y_pos + py - 3} L {x_pos + px + 3},{y_pos + py} L {x_pos + px},{y_pos + py + 3} L {x_pos + px - 3},{y_pos + py} Z",
                        xref="paper", yref="paper",
                        xsizemode="pixel", ysizemode="pixel",
                        line=dict(color="black"),
                        layer="above"
                    )
        elif pattern == "squares":
            for px in range(4, BOX, 6):
                for py in range(4, BOX, 6):
                    fig.add_shape(
                        type="rect",
                        xref="paper", yref="paper",
                        xsizemode="pixel", ysizemode="pixel",
                        x0=x_pos + px,
                        x1=x_pos + px + 3,
                        y0=y_pos + py,
                        y1=y_pos + py + 3,
                        line=dict(color="black"),
                        layer="above"
                    )
        elif pattern == "circles":
            for px in range(5, BOX, 8):
                for py in range(5, BOX, 8):
                    circle(px, py, 3)
        elif pattern == "dots_vertical":
            for px in range(4, BOX, 6):
                for py in range(4, BOX, 6):
                    circle(px, py, 2)
        elif pattern == "solid_black":
            fig.add_shape(
                type="rect",
                xref="paper", yref="paper",
                xsizemode="pixel", ysizemode="pixel",
                x0=x_pos,
                x1=x_pos + BOX,
                y0=y_pos,
                y1=y_pos + BOX,
                fillcolor="black",
                line=dict(width=0),
                layer="above"
            )

        # TEXT LABEL
        fig.add_annotation(
            x=x_pos + BOX/2 / fig_width_px,
            y=y_pos + BOX / fig_width_px + 4 / fig_width_px,
            text=name,
            showarrow=False,
            xref="paper", yref="paper",
            xanchor="center", yanchor="top",
            font=dict(size=11, color=text_color)
        )
        
        
import base64
from PIL import Image
    
def add_lithology_header_png(
        fig, lith_data, pattern_images,
        track_col, track_row, total_tracks,
        png_size_px=40, cols=4,
        theme="dark",
        header_line_y=0.86   # <-- TAMBAHAN
):
    if not lith_data:
        return
    subplot = fig.get_subplot(track_row, track_col)
    x0, x1 = subplot.xaxis.domain
    y0, y1 = subplot.yaxis.domain


    FIG_W = fig.layout.width or 1200
    FIG_H = fig.layout.height or 800

    subplot = fig.get_subplot(track_row, track_col)

    track_width = x1 - x0
    track_height = y1 - y0

    track_width_px = track_width * FIG_W
    track_height_px = track_height * FIG_H

    # gunakan width sebagai base agar square
    BOX_W = png_size_px / FIG_W
    BOX_H = png_size_px / FIG_W


    STEP_X = BOX_W * 2.2
    STEP_Y = BOX_H * 2.0

    theme = theme.lower()

    text_color = "white" if theme == "dark" else "black"
    
    # =========================
    # GET HEADER TRACK DOMAIN (INI KUNCI NYA)
    # =========================
    # batas global header
    global_subplot = fig.get_subplot(1, 1)
    global_y0 = global_subplot.yaxis.domain[0]

    # batas lith header
    track_y0, track_y1 = subplot.yaxis.domain

    # gunakan ini sebagai batas atas
    # posisi tepat di bawah garis header
    y_start = y1 - BOX_H - 0.01

    # START POSITION
    x_start = x0 + BOX_W
    # y_start = y1 - BOX_H


    # =========================
    # GET UNIQUE LITH
    # =========================

    used_lith = []

    for zone in lith_data:

        for lith in zone.get("lith", {}):

            if lith not in used_lith:

                used_lith.append(lith)



    from PIL import Image


    # =========================
    # DRAW
    # =========================

    for i, lith in enumerate(used_lith):

        col = i % cols
        row = i // cols


        x = x_start + col * STEP_X
        y = y_start - row * STEP_Y


        lib = LITH_LIBRARY.get(lith, {})
        name = lib.get("name", lith)
        pattern_path = lib.get("pattern")


        # FRAME SQUARE PERFECT

        fig.add_shape(

            type="rect",

            x0=x - BOX_W/2,
            x1=x + BOX_W/2,

            y0=y - BOX_H/2,
            y1=y + BOX_H/2,

            xref="paper",
            yref="paper",

            line=dict(color="black", width=1),

            fillcolor="rgba(0,0,0,0)",

            layer="above"

        )


        # PNG PERFECT SQUARE

        if pattern_path and lith in pattern_images:

            img = Image.open(pattern_images[lith])

            fig.add_layout_image(

                dict(

                    source=img,

                    x=x,
                    y=y,

                    sizex=BOX_W,
                    sizey=BOX_H,

                    xref="paper",
                    yref="paper",

                    xanchor="center",
                    yanchor="middle",

                    sizing="contain",

                    layer="above"

                )

            )


        # TEXT

        fig.add_annotation(

            x=x,

            y=y - BOX_H/2 - (4 / FIG_H),

            xref="paper",
            yref="paper",

            text=name,

            showarrow=False,

            xanchor="center",
            yanchor="top",

            font=dict(size=11, color=text_color)

        )