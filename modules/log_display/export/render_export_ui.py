# =========================================================
# UPDATE DI modules/log_display/ui/export_ui.py
# Tambahkan FITUR PILIH PDF MODE + hubungkan ke export_figure
# TANPA MERUBAH FITUR EXISTING
# =========================================================

import io
import re
import zipfile
import streamlit as st
from datetime import datetime
import plotly.graph_objects as go
from utils.state_manager import get_meta
from modules.log_display.export.export_utils import export_figure


def sanitize_filename(name: str) -> str:
    return re.sub(r'[\\/*?:"<>|]', "", name)


def render_export_ui():

    with st.expander("📤 Export Figure", expanded=False):

        fig_ready = (
            isinstance(st.session_state.get("current_fig"), go.Figure)
            and st.session_state.get("config") is not None
            and st.session_state.get("df") is not None
            and isinstance(st.session_state.get("tracks_ui"), list)
            and len(st.session_state.get("tracks_ui")) > 0
        )

        status = "🟢 Ready" if fig_ready else "🟡 Waiting for log rendering"
        st.caption(f"Export Status: {status}")

        if not fig_ready:
            st.info(" ℹ️ Figure is not available yet. Export will be enabled once the log display is rendered.")

        # =========================
        # MODE SELECTION
        # =========================
        export_mode = st.radio(
            "Depth Mode",
            ["Same as Display", "Full Depth"],
            horizontal=True,
            disabled=not fig_ready
        )

        is_full_depth = export_mode == "Full Depth"

        export_format = st.radio(
            "Export Format",
            ["PNG", "PDF", "SVG"],
            horizontal=True,
            disabled=not fig_ready
        )

        # =====================================================
        # 🔥 NEW → PDF EXPORT MODE SELECTION
        # =====================================================
        pdf_mode = "multi"  # default lama tetap aman

        if is_full_depth and export_format == "PDF":
            pdf_mode = st.radio(
                "PDF Mode",
                [
                    "Multi File PDF (ZIP - 1 page per file)",
                    "Single PDF (Multi-page)"
                ],
                index=0,
                help=(
                    "Multi File PDF = ZIP berisi banyak PDF terpisah.\n"
                    "Single PDF = 1 file PDF dengan banyak halaman."
                ),
                disabled=not fig_ready
            )

            pdf_mode = (
                "multi"
                if "Multi File" in pdf_mode
                else "single"
            )

        # =========================
        # ADVANCED SETTINGS
        # =========================
        with st.expander("⚙️ Advanced Depth Settings", expanded=False):

            if "chunk_size_pdf" not in st.session_state:
                st.session_state.chunk_size_pdf = 500

            if "chunk_size_png" not in st.session_state:
                st.session_state.chunk_size_png = 500

            if "chunk_size_svg" not in st.session_state:
                st.session_state.chunk_size_svg = 500

            chunk_size_pdf = 500
            chunk_size_png = 500
            chunk_size_svg = 500

            if not is_full_depth:
                st.caption("Using current display depth (chunking not applied)")

            else:
                if export_format == "PDF":
                    chunk_size_pdf = st.slider(
                        "Depth per Page (PDF)",
                        100,
                        1000,
                        500,
                        key="chunk_size_pdf",
                        help="Controls how much depth is included per PDF page"
                    )

                elif export_format == "PNG":
                    chunk_size_png = st.slider(
                        "Depth per Image (PNG)",
                        100,
                        1000,
                        500,
                        key="chunk_size_png",
                        help="Controls how much depth is included per image"
                    )

                elif export_format == "SVG":
                    chunk_size_svg = st.slider(
                        "Depth per Image (SVG)",
                        100,
                        1000,
                        500,
                        key="chunk_size_svg",
                        help="Controls how much depth is included per image"
                    )

        # =========================
        # FILE NAME INPUT
        # =========================
        well_info = get_meta("well_info", {})
        well_name = well_info.get("Well Name", "Well")

        theme = st.selectbox(
            "Theme",
            ["dark", "light"],
            index=0,
            disabled=not fig_ready
        )

        file_name_input = st.text_input(
            "File name",
            value=f"{well_name}_log",
            disabled=not fig_ready
        )

        # =========================
        # EXTRA CARDS
        # =========================
        enable_cards = st.checkbox(
            "Enable extra cards (Optional)",
            value=False
        )

        extra_cards = []

        if enable_cards:
            for i in range(3):
                col1, col2 = st.columns(2)

                title = col1.text_input(
                    f"Card {i+1} Title",
                    key=f"card_title_{i}"
                )

                value = col2.text_input(
                    f"Card {i+1} Value",
                    key=f"card_value_{i}"
                )

                if title and value:
                    extra_cards.append((title, value))

        # =========================
        # TIMESTAMP
        # =========================
        use_timestamp = st.checkbox(
            "🕒 Add timestamp",
            value=True,
            disabled=not fig_ready
        )

        clean_name = sanitize_filename(file_name_input)

        if use_timestamp:
            ts = datetime.now().strftime("%Y%m%d_%H%M")
            final_name = f"{clean_name}_{ts}"
        else:
            final_name = clean_name

        st.caption(f"Final file name: `{final_name}`")

        # =========================
        # GENERATE EXPORT
        # =========================
        if st.button("Generate Export", disabled=not fig_ready):

            config = st.session_state.get("config")
            df = st.session_state.get("df")
            fig = st.session_state.get("current_fig")

            if fig is None or config is None or df is None:
                st.error("❌ Missing fig/config/df in session_state")
                return

            format_map = {
                "PNG": "png",
                "PDF": "pdf",
                "SVG": "svg"
            }

            result = export_figure(
                fig=fig,
                config=config,
                df=df,
                format=format_map.get(export_format),
                theme=theme,
                full_depth=is_full_depth,
                chunk_size=(
                    chunk_size_png
                    if export_format == "PNG"
                    else chunk_size_pdf
                    if export_format == "PDF"
                    else chunk_size_svg
                ),
                extra_cards=extra_cards if enable_cards else None,

                # =====================================================
                # 🔥 NEW CONNECTION
                # =====================================================
                pdf_mode=pdf_mode
            )

            if result is None:
                st.error("❌ Export failed: result is empty or invalid figure")
                return

            st.session_state["export_data"] = result
            st.session_state["export_name"] = final_name
            st.success("✅ Export generated successfully")

        # =========================
        # DOWNLOAD SECTION
        # =========================
        data = st.session_state.get("export_data")

        if not fig_ready:
            st.warning("⏳ Waiting for figure to be generated...")

        if data:

            # =====================================================
            # MULTI FILE MODE (LIST)
            # =====================================================
            if isinstance(data, list):

                zip_buffer = io.BytesIO()

                with zipfile.ZipFile(zip_buffer, "w") as zipf:
                    for i, d in enumerate(data):

                        ext = (
                            "png"
                            if export_format == "PNG"
                            else "pdf"
                            if export_format == "PDF"
                            else "svg"
                        )

                        zipf.writestr(
                            f"{final_name}_{i+1}.{ext}",
                            d
                        )

                zip_buffer.seek(0)

                st.download_button(
                    "Download ZIP",
                    data=zip_buffer,
                    file_name=f"{final_name}.zip",
                    mime="application/zip"
                )

            # =====================================================
            # SINGLE FILE MODE
            # =====================================================
            else:

                ext = (
                    "png"
                    if export_format == "PNG"
                    else "pdf"
                    if export_format == "PDF"
                    else "svg"
                )

                mime = (
                    "image/png"
                    if ext == "png"
                    else "application/pdf"
                    if ext == "pdf"
                    else "image/svg+xml"
                )

                st.download_button(
                    f"Download {ext.upper()}",
                    data=data,
                    file_name=f"{final_name}.{ext}",
                    mime=mime
                )