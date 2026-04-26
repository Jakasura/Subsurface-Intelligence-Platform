import streamlit as st
import pandas as pd
from io import BytesIO
import numpy as np

from reportlab.platypus import (
    SimpleDocTemplate, Image, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from datetime import datetime
import tempfile
import os
from io import BytesIO
import streamlit as st

from reportlab.lib.utils import ImageReader

def safe_num(x):
    try:
        if x is None:
            return 0
        if isinstance(x, float) and (np.isnan(x) or np.isinf(x)):
            return 0
        return float(x)
    except:
        return 0

def draw_header_first(canvas, doc):
    canvas.saveState()

    width, height = doc.pagesize

    # =========================
    # LOGO (FIX POSITION)
    # =========================
    LOGO_X = 50
    LOGO_Y = height - 95
    LOGO_W = 60
    LOGO_H = 60
    from PIL import Image
    img = Image.open("assets/petrophysics_logo.png")

    # convert ke RGBA biar transparency proper
    img = img.convert("RGBA")

    canvas.drawImage(
        ImageReader(img),
        x=LOGO_X,
        y=LOGO_Y,
        width=LOGO_W,
        height=LOGO_H,
        mask='auto'
    )

    # =========================
    # TITLE (FIX POSITION)
    # =========================
    canvas.setFont("Helvetica-Bold", 16)

    canvas.drawString(
        175,                  # 🔥 X TITLE (atur sendiri)
        height - 75,          # 🔥 Y TITLE (atur sendiri)
        "Subsurface Intelligence Platform"
    )

    # =========================
    # DATE (KANAN ATAS)
    # =========================
    date_str = datetime.now().strftime("%d %b %Y | %H:%M")

    canvas.setFont("Helvetica", 10)

    canvas.drawRightString(
        width - 30,
        height - 30,
        f"Generated: {date_str}"
    )

    # =========================
    # 🔥 FOOTER
    # =========================
    FOOTER_Y = 20  # 🔥 kontrol tinggi footer

    # garis atas footer
    canvas.setStrokeColorRGB(0.2, 0.2, 0.2)
    canvas.setLineWidth(0.5)
    canvas.line(30, FOOTER_Y + 10, width - 30, FOOTER_Y + 10)

    # text kiri
    canvas.setFont("Helvetica", 9)
    canvas.drawString(
        30,
        FOOTER_Y,
        "Confidential - Prepared by Subsurface Intelligence Platform"
    )

    # page number kanan
    canvas.drawRightString(
        width - 30,
        FOOTER_Y,
        f"Page {doc.page}"
    )

    canvas.restoreState()

def draw_header_later(canvas, doc):
    canvas.saveState()

    width, height = doc.pagesize

    # =========================
    # LOGO (FIX POSITION)
    # =========================
    LOGO_X = 50
    LOGO_Y = height - 83
    LOGO_W = 60
    LOGO_H = 60
    from PIL import Image
    img = Image.open("assets/petrophysics_logo.png")

    # convert ke RGBA biar transparency proper
    img = img.convert("RGBA")

    canvas.drawImage(
        ImageReader(img),
        x=LOGO_X,
        y=LOGO_Y,
        width=LOGO_W,
        height=LOGO_H,
        mask='auto'
    )

    # =========================
    # TITLE (FIX POSITION)
    # =========================
    canvas.setFont("Helvetica-Bold", 16)

    canvas.drawString(
        175,                  # 🔥 X TITLE (atur sendiri)
        height - 65,          # 🔥 Y TITLE (atur sendiri)
        "Subsurface Intelligence Platform"
    )

    # =========================
    # DATE (KANAN ATAS)
    # =========================
    date_str = datetime.now().strftime("%d %b %Y | %H:%M")

    canvas.setFont("Helvetica", 10)

    canvas.drawRightString(
        width - 30,
        height - 30,
        f"Generated: {date_str}"
    )

    # =========================
    # 🔥 HEADER SEPARATOR LINE
    # =========================
    LINE_Y = height - 87   # 🔥 atur posisi (di bawah header)

    canvas.setStrokeColorRGB(0.07, 0.09, 0.16)  # ≈ #111827
    canvas.setLineWidth(1)

    canvas.line(
        doc.leftMargin, 
        LINE_Y, 
        width - doc.rightMargin, 
        LINE_Y
    )

    # =========================
    # 🔥 FOOTER
    # =========================
    FOOTER_Y = 20  # 🔥 kontrol tinggi footer

    # garis atas footer
    canvas.setStrokeColorRGB(0.2, 0.2, 0.2)
    canvas.setLineWidth(0.5)
    canvas.line(30, FOOTER_Y + 10, width - 30, FOOTER_Y + 10)

    # text kiri
    canvas.setFont("Helvetica", 9)
    canvas.drawString(
        30,
        FOOTER_Y,
        "Confidential - Prepared by Subsurface Intelligence Platform"
    )

    # page number kanan
    canvas.drawRightString(
        width - 30,
        FOOTER_Y,
        f"Page {doc.page}"
    )

    canvas.restoreState()

def export_figures_pdf(selected_keys, extra_cards):

    fig_registry = st.session_state.get("fig_registry", {})

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=92,      # 🔥 kecilkan ini
        bottomMargin=20,
        leftMargin=30,
        rightMargin=30
    )
    styles = getSampleStyleSheet()

    elements = []
    temp_files = []

    # =================================================
    # EXTRA CARDS (FIXED - VERTICAL LAYOUT)
    # =================================================
    if extra_cards:
        card_row = []
        for title, value in extra_cards[:3]:

            card_table = Table(
                [
                    [Paragraph(
                        f"<para align='center'><font color='#0151ff'><b>{title}</b></font></para>",
                        styles["Normal"]
                    )],
                    [Paragraph(
                        f"<para align='center'><font size=14><b>{value}</b></font></para>",
                        styles["Normal"]
                    )]
                ],
                colWidths=[2.2*inch]
            )

            card_table.setStyle(TableStyle([

                # BOX & BG
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#22d3ee")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f9fafb")),

                # 🔥 CENTER FIX (IMPORTANT)
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

                # 🔥 BALANCED SPACING
                ("TOPPADDING", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 4),

                ("TOPPADDING", (0, 1), (-1, 1), 4),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 10),

            ]))

            card_row.append(card_table)

        card_container = Table(
            [card_row],
            colWidths=[2.3*inch] * len(card_row),
            hAlign="CENTER"
        )

        elements.append(card_container)
        elements.append(Spacer(1, 5))

    # =========================
    # 🔥 HORIZONTAL LINE
    # =========================
    elements.append(
        HRFlowable(
            width="100%",
            thickness=1,
            color=colors.HexColor("#111827"),  # sesuai theme
            spaceBefore=2,
            spaceAfter=10
        )
    )

    # =================================================
    # FIGURES
    # =================================================
    for key in selected_keys:

        item = fig_registry.get(key)
        if not item:
            continue

        fig = item.get("figure")

        # =========================
        # 🔥 SAFETY CHECK
        # =========================
        if fig is None:
            continue

        if not hasattr(fig, "write_image"):
            print(f"⚠️ Skip {key} (invalid figure type: {type(fig)})")
            continue

        # =========================
        # EXPORT IMAGE
        # =========================
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        tmp.close()

        fig.write_image(tmp.name, scale=2)

        temp_files.append(tmp.name)

        elements.append(Image(tmp.name, width=6.5*inch, height=4*inch))
        elements.append(Spacer(1, 20))

    # =================================================
    # BUILD PDF
    # =================================================
    doc.build(
        elements,
        onFirstPage=draw_header_first,
        onLaterPages=draw_header_later
    )

    # =================================================
    # CLEANUP
    # =================================================
    for f in temp_files:
        try:
            os.remove(f)
        except:
            pass

    buffer.seek(0)
    return buffer

# =====================================================
# SCENARIO INTELLIGENCE
# =====================================================
def build_scenario_intelligence(mc_df, scenarios):
    rows = []

    for sc in scenarios:
        name = sc["name"]
        df_sc = mc_df[mc_df["scenario"] == name]

        if df_sc.empty:
            continue

        fluid = sc.get("fluid_system", "oil").lower()

        # =========================
        # OIIP / GIIP SELECTOR
        # =========================
        if fluid == "gas":
            value_col = "giip"
            qi_col = "qi_gas"

        elif fluid == "gas_oil":
            value_col = "giip"  # bisa diganti total kalau ada
            qi_col = "qi_total"

        else:
            value_col = "oiip"
            qi_col = "qi_oil"

        # fallback safety
        if value_col not in df_sc.columns:
            value_col = "oiip"

        if qi_col not in df_sc.columns:
            qi_col = "qi_total"

        value_series = df_sc[value_col]
        qi_series = df_sc[qi_col]

        # =========================
        # HANDLE EMPTY SAFETY
        # =========================
        if qi_series is None or len(qi_series) == 0:
            qi_series = pd.Series([0])

        rows.append({
            "Scenario": name,
            "Fluid": fluid,

            # =========================
            # OIIP / GIIP STATS
            # =========================
            "P10": np.percentile(value_series, 90),
            "P50": np.percentile(value_series, 50),
            "P90": np.percentile(value_series, 10),
            "Mean": value_series.mean(),

            # =========================
            # 🔥 QI FULL DISTRIBUTION (FIXED)
            # =========================
            "QI_P10": np.percentile(qi_series, 90),
            "QI_P50": np.percentile(qi_series, 50),
            "QI_P90": np.percentile(qi_series, 10),

            "QI_Mean": qi_series.mean(),
            "QI_Max": qi_series.max(),
            "QI_Min": qi_series.min(),

            # =========================
            # LEGACY FIELDS (KEEP COMPATIBILITY)
            # =========================
            "QI_OIL_Mean": df_sc.get("qi_oil", pd.Series([0])).mean(),
            "QI_GAS_Mean": df_sc.get("qi_gas", pd.Series([0])).mean(),
            "QI_TOTAL_Mean": df_sc.get("qi_total", pd.Series([0])).mean(),

            "QI_TOTAL_Max": df_sc.get("qi_total", pd.Series([0])).max(),
            "QI_TOTAL_Min": df_sc.get("qi_total", pd.Series([0])).min(),

            # =========================
            # FLAGS
            # =========================
            "Use_Phi": sc.get("use_phi", False),
            "Use_Perm": sc.get("use_perm", False),

            "Porosity_Range": str(sc.get("porosity", "")),
            "Perm_Range": str(sc.get("permeability", "")),

            "API_Range": str(sc.get("api", "")),
            "Rs_Range": str(sc.get("rs", "")),

            "Has_Flow_Model": all(k in sc for k in ["rw", "re", "skin"]),
        })

    return pd.DataFrame(rows)

def extract_engine_trace(scenarios):
    return pd.DataFrame([
        {
            "Scenario": sc["name"],
            "Use_Phi": sc.get("use_phi", False),
            "Use_Perm": sc.get("use_perm", False),
            "Has_Bo": "bo" in sc,
            "Has_Pressure": "pressure" in sc,
            "Has_Flow_Model": all(k in sc for k in ["rw", "re", "skin"])
        }
        for sc in scenarios
    ])

def get_metric_labels(fluid_type):
    if fluid_type == "oil":
        return {
            "key_title": "OIIP Metric",
            "primary": "OIIP",
            "qi_gas_label": "Avg QI Gas",
            "qi_oil_label": "Avg QI Oil",
            "qi_total_label": "Average QI (Total)"
        }

    elif fluid_type == "gas":
        return {
            "key_title": "GIIP Metric",
            "primary": "GIIP",
            "qi_gas_label": "Avg QI Gas",
            "qi_oil_label": "Avg QI Oil",
            "qi_total_label": "Average QI (Total)"
        }

    elif fluid_type == "gas_oil":
        return {
            "key_title": "Total Metric",
            "primary": "TOTAL",
            "qi_gas_label": "Avg QI Gas",
            "qi_oil_label": "Avg QI Oil",
            "qi_total_label": "Average QI (Total)"
        }
