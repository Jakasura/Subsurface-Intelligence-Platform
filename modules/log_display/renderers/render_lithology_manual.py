import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import io
from modules.log_display.utils.library_pattern import LITH_LIBRARY
# =========================================================
# LITHOLOGY RENDERING
# =========================================================

def render_lithology_manual(df, depth_window=None):
    fig, ax = plt.subplots(figsize=(2,8))

    ax.set_xlim(0,1)
    ax.set_xlabel("Lithology")
    ax.xaxis.label.set_color("black")
    ax.tick_params(axis='x', colors="black")
    ax.spines["top"].set_edgecolor("black")

    # Depth window scroll
    if depth_window:
        depth_min = depth_window["top"]
        depth_max = depth_min + depth_window["size"]
        ax.set_ylim(depth_max, depth_min)
    else:
        ax.set_ylim(df["Bottom"].max(), df["Top"].min())

    for _, row in df.iterrows():
        top = row["Top"]
        bottom = row["Bottom"]
        lith_code = row["Lithology"]
        volume = row["Volume"]/100

        # Support mixed lithology in same interval
        x_start = 0
        for l_code, frac in zip([lith_code], [volume]):
            color = LITH_LIBRARY.get(l_code, {}).get("color","#cccccc")
            hatch = LITH_LIBRARY.get(l_code, {}).get("hatch","")
            width = frac
            rect = Rectangle((x_start, top), width, bottom-top, facecolor=color, hatch=hatch, edgecolor="black")
            ax.add_patch(rect)
            x_start += width

    st.pyplot(fig)
    
import pandas as pd
import plotly.graph_objects as go
from modules.log_display.utils.library_pattern import LITH_LIBRARY


def render_lithology_manual_plotly(fig, df, row, col, depth_window=None):
    """
    Render lithology manual ke subplot Plotly:
    - warna exact sesuai x0-x1, top-bottom
    - pattern di atas warna
    - x reset per interval Top-Bottom
    - volume dinormalisasi per interval
    """

    if df is None or df.empty:
        return fig

    df = df.copy()
    df.columns = df.columns.str.strip()

    required_cols = ["Top", "Bottom", "Lithology", "Volume"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Columns missing. Required: {required_cols}. Missing: {missing}")

    # cleaning
    df["Top"] = pd.to_numeric(df["Top"], errors="coerce")
    df["Bottom"] = pd.to_numeric(df["Bottom"], errors="coerce")
    df["Volume"] = pd.to_numeric(df["Volume"], errors="coerce")
    df["Lithology"] = df["Lithology"].astype(str).str.strip()

    df = df.dropna(subset=["Top", "Bottom", "Lithology", "Volume"]).copy()
    df = df[df["Bottom"] > df["Top"]].copy()
    df = df[df["Volume"] > 0].copy()

    if df.empty:
        return fig

    # clip ke window
    if depth_window:
        depth_min = float(depth_window["top"])
        depth_max = depth_min + float(depth_window["size"])

        df = df[(df["Bottom"] >= depth_min) & (df["Top"] <= depth_max)].copy()
        df["Top"] = df["Top"].clip(lower=depth_min, upper=depth_max)
        df["Bottom"] = df["Bottom"].clip(lower=depth_min, upper=depth_max)
        df = df[df["Bottom"] > df["Top"]].copy()
    else:
        depth_min = float(df["Top"].min())
        depth_max = float(df["Bottom"].max())

    if df.empty:
        return fig

    # mapping hatch -> plotly pattern
    hatch_map = {
        "..": ".",
        "-.": "/",
        "--": "-",
        "-|": "|",
        "x": "x",
        "+": "+",
        "||": "|",
        "-/": "/",
        "": ""
    }

    # simpan urutan input user
    df["_order"] = range(len(df))
    df = df.sort_values(["Top", "Bottom", "_order"]).reset_index(drop=True)

    grouped = df.groupby(["Top", "Bottom"], sort=True)

    for (top, bottom), group in grouped:
        total_volume = float(group["Volume"].sum())
        if total_volume <= 0:
            continue

        x_start = 0.0

        for _, row_data in group.iterrows():
            lith_code = row_data["Lithology"]
            raw_volume = float(row_data["Volume"])
            frac = raw_volume / total_volume

            x0 = x_start
            x1 = x_start + frac
            width = x1 - x0
            x_center = (x0 + x1) / 2.0
            height = float(bottom - top)

            lib = LITH_LIBRARY.get(lith_code, {})
            color = lib.get("color", "#cccccc")
            hatch = lib.get("hatch", "")
            pattern_shape = hatch_map.get(hatch, "")

            # 1) warna dasar exact rectangle
            fig.add_shape(
                type="rect",
                x0=x0,
                x1=x1,
                y0=top,
                y1=bottom,
                line=dict(color="black", width=1),
                fillcolor=color,
                layer="below",
                row=row,
                col=col
            )

            # 2) pattern overlay di atas warna
            if pattern_shape:
                fig.add_trace(
                    go.Bar(
                        x=[x_center],
                        y=[height],
                        base=[top],
                        width=[width],
                        orientation="v",
                        marker=dict(
                            color="rgba(0,0,0,0)",   # transparan, biar warna shape tetap kelihatan
                            line=dict(color="black", width=1),
                            pattern=dict(
                                shape=pattern_shape,
                                size=7,
                                fgcolor="black",
                                bgcolor="rgba(0,0,0,0)",
                                solidity=0.35
                            )
                        ),
                        opacity=1.0,
                        showlegend=False,
                        hovertemplate=(
                            f"<b>{lith_code}</b><br>"
                            f"Top: {top}<br>"
                            f"Bottom: {bottom}<br>"
                            f"Volume: {raw_volume}<extra></extra>"
                        ),
                    ),
                    row=row,
                    col=col
                )

            # kalau solid/no hatch, tetap kasih hover via trace transparan tipis
            else:
                fig.add_trace(
                    go.Bar(
                        x=[x_center],
                        y=[height],
                        base=[top],
                        width=[width],
                        orientation="v",
                        marker=dict(
                            color="rgba(0,0,0,0)",
                            line=dict(color="black", width=1)
                        ),
                        opacity=1.0,
                        showlegend=False,
                        hovertemplate=(
                            f"<b>{lith_code}</b><br>"
                            f"Top: {top}<br>"
                            f"Bottom: {bottom}<br>"
                            f"Volume: {raw_volume}<extra></extra>"
                        ),
                    ),
                    row=row,
                    col=col
                )

            x_start = x1

    fig.update_xaxes(
        range=[0, 1],
        row=row,
        col=col,
        showticklabels=False,
        showgrid=False,
        zeroline=False,
        fixedrange=True,
        constrain="domain"
    )

    fig.update_yaxes(
        range=[depth_max, depth_min],
        showgrid=False,
        zeroline=False,
        row=row,
        col=col
    )

    fig.update_layout(
        barmode="overlay"
    )

    return fig




# Mapping pattern custom ke Plotly valid
PATTERN_MAP = {
    "solid": "",            # no pattern
    "dots": ".",            # titik
    "dot_dash": "-",        # gabungan dash-dot, simplifikasi jadi dash
    "horizontal_lines": "-", # garis horizontal
    "vertical_lines": "|",   # garis vertikal
    "cross": "x",           # cross
    "plus": "+",            # plus
    "grid": "+",            # grid, simplifikasi
    "parallel": "|",        # parallel lines
    "dash_bar": "-"         # gabungan dash+bar, simplifikasi jadi dash
}

# def render_lithology_manual_new_a(fig, depth, lith_codes, LITH_LIBRARY, x_width=1):
    # """
    # Render lithology track di Plotly
    
    # Parameters:
        # fig : go.Figure - figure Plotly
        # depth : array/list - array kedalaman
        # lith_codes : array/list - array kode lithology sesuai library
        # LITH_LIBRARY : dict - library lithology
        # x_width : float - lebar bar lithology
    # """
    # # Loop tiap lithology
    # for d, code in zip(depth, lith_codes):
        # if code not in LITH_LIBRARY:
            # continue
        
        # lib_entry = LITH_LIBRARY[code]
        # color = lib_entry.get("color", "#cccccc")
        # pattern_shape = PATTERN_MAP.get(lib_entry.get("pattern","solid"), "")
        
        # fig.add_trace(
            # go.Bar(
                # x=[x_width],
                # y=[1],  # untuk orientasi horizontal
                # base=[d],
                # width=0.9,
                # orientation="v",
                # marker=dict(
                    # color=color,
                    # line=dict(color="black", width=1),
                    # pattern=dict(
                        # shape=pattern_shape,
                        # size=6,
                        # fgcolor="black"
                    # ) if pattern_shape else None
                # ),
                # showlegend=False,
                # hovertemplate=f"<b>{lib_entry.get('name')}</b><br>Depth: {d}<extra></extra>"
            # )
        # )
    
    # # Update layout
    # fig.update_yaxes(autorange="reversed")
    # fig.update_xaxes(visible=False)
    # fig.update_layout(
        # barmode="stack",
        # margin=dict(l=10, r=10, t=10, b=10)
    # )
    # return fig
    
def render_lithology_manual_new(fig, depth, lith_codes, LITH_LIBRARY, x_width=1, row=3, col=1):
    import plotly.graph_objects as go

    for d, code in zip(depth, lith_codes):
        if code not in LITH_LIBRARY:
            continue
        
        lib_entry = LITH_LIBRARY[code]
        color = lib_entry.get("color", "#cccccc")
        pattern_shape = PATTERN_MAP.get(lib_entry.get("pattern","solid"), "")

        fig.add_trace(
            go.Bar(
                x=[x_width],
                y=[1],
                base=[d],
                width=0.9,
                orientation="v",
                marker=dict(
                    color=color,
                    line=dict(color="black", width=1),
                    pattern=dict(
                        shape=pattern_shape,
                        size=6,
                        fgcolor="black"
                    ) if pattern_shape else None
                ),
                showlegend=False,
                hovertemplate=f"<b>{lib_entry.get('name')}</b><br>Depth: {d}<extra></extra>"
            ),
            row=row,
            col=col
        )
    
    fig.update_yaxes(autorange="reversed", row=row, col=col)
    fig.update_xaxes(visible=False, row=row, col=col)
    fig.update_layout(
        barmode="stack",
        margin=dict(l=10, r=10, t=10, b=10)
    )
    return fig