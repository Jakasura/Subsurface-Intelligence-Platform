from io import BytesIO
import plotly.io as pio
from zipfile import ZipFile
import streamlit as st


def export_figures_zip(selected_keys=None):

    buffer = BytesIO()
    figs = {}

    registry = st.session_state.get("fig_registry", {})

    for key, item in registry.items():

        if selected_keys and key not in selected_keys:
            continue

        figs[key] = item["figure"]

    with ZipFile(buffer, "w") as zipf:

        if not figs:
            zipf.writestr("empty.txt", "No figures selected")
        else:
            for name, fig in figs.items():

                try:
                    # =========================
                    # CASE MULTI-FIGURE (DICT)
                    # =========================
                    if isinstance(fig, dict):
                        for subname, subfig in fig.items():
                            img_bytes = pio.to_image(subfig, format="png", scale=2)
                            zipf.writestr(f"{name}_{subname}.png", img_bytes)
                    else:
                        img_bytes = pio.to_image(fig, format="png", scale=2)
                        zipf.writestr(f"{name}.png", img_bytes)

                except Exception as e:
                    zipf.writestr(f"{name}_error.txt", str(e))

    buffer.seek(0)
    return buffer