import numpy as np
import streamlit as st

import zipfile
from io import BytesIO

# ==========================================================
# EXPORT SINGLE VIEW HORIZON
# ==========================================================
def export_2d_view_horizon(horizon, header=None):
    rows = []
    direction = horizon.get("direction", "Inline")
    section = horizon.get("section", 0)
    hz_id = horizon.get("id", 1)

    x = np.asarray(horizon["x"])
    y = np.asarray(horizon["y"])

    for xx, yy in zip(x, y):
        if direction == "Inline":
            inline = section
            crossline = xx
        else:
            inline = xx
            crossline = section
        rows.append(
            f"{int(inline)} "
            f"{int(crossline)} "
            f"{yy:.2f}"
        )

    text = (
        f"HORIZON_{hz_id}\n"
        "INLINE CROSSLINE TWT_MS\n"
        + "\n".join(rows)
    )

    return text



# ==========================================================
# STREAMLIT EXPORT PANEL
# ==========================================================
def render_horizon_export_2d(header):
    st.subheader("📤 Export 2D Horizon")
    horizons = st.session_state.get(
        "rgt_horizon_2d",
        []
    )

    if len(horizons) == 0:
        st.info("Please display horizons first")
        return


    # metadata dari viewer

    viewer = horizons[0]

    direction = viewer.get("direction", "Inline")
    section = viewer.get("section", "-")
    smooth = viewer.get("smooth", False)


    st.info(
        f"""
Viewer Source

Section  : {direction}

Position : {section}

Horizons : {len(horizons)}

Smooth   : {smooth}
"""
    )

    filename = st.text_input(
        "Filename Prefix",
        "RGT_Horizon"
    )

    hz_options = [h["id"] for h in horizons]
    selected = st.multiselect(
        "Select Horizon",
        hz_options,
        default=hz_options
    )

    export_list = [
        h
        for h in horizons
        if h["id"] in selected
    ]


    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "🚀 Extract Selected Horizon",
            type="primary",
            use_container_width=True
        ):
            st.session_state["export_horizon_ready"] = export_list
            st.success(f"{len(export_list)} horizon extracted")

    with col2:
        if "export_horizon_ready" in st.session_state:
            export_ready = st.session_state["export_horizon_ready"]

            # ======================================
            # SINGLE HORIZON
            # ======================================
            if len(export_ready) == 1:
                hz = export_ready[0]
                txt = export_2d_view_horizon(hz, header)

                st.download_button(
                    label=
                    f"⬇ Download Horizon {hz['id']}",
                    data=txt,
                    file_name= f"{filename}_{hz['id']:03d}.txt",
                    mime="text/plain",
                    use_container_width=True
                )

            # ======================================
            # MULTI HORIZON ZIP
            # ======================================
            elif len(export_ready) >= 2:
                zip_buffer = BytesIO()
                with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as z:
                    for hz in export_ready:
                        txt = export_2d_view_horizon(hz, header)
                        z.writestr(
                            f"{filename}_{hz['id']:03d}.txt",
                            txt
                        )
                zip_buffer.seek(0)
                st.download_button(
                    label=f"⬇ Download {len(export_ready)} Horizons (.ZIP)",
                    data=zip_buffer,
                    file_name=f"{filename}_Horizons.zip",
                    mime="application/zip",
                    use_container_width=True
                )

import numpy as np
import zipfile
from io import BytesIO

def export_3d_horizon(
    horizon,
    header=None
):

    rows = []

    inline = horizon["inline"]
    crossline = horizon["crossline"]
    twt = horizon["twt_ms"]

    for i in range(inline.shape[0]):

        for j in range(inline.shape[1]):

            rows.append(
                f"{int(inline[i,j])} "
                f"{int(crossline[i,j])} "
                f"{float(twt[i,j]):.2f}"
            )

    text = (
        f"HORIZON_{horizon['id']}\n"
        "INLINE CROSSLINE TWT_MS\n"
        + "\n".join(rows)
    )

    return text

def render_horizon_export_3d(header=None):

    st.subheader(
        "📤 Export 3D Horizons"
    )


    horizons = st.session_state.get(
        "rgt_horizon_3d",
        {}
    )


    # ===============================
    # Registry dict -> list
    # ===============================

    if isinstance(horizons, dict):

        horizons = list(
            horizons.values()
        )


    if len(horizons) == 0:

        st.info(
            "Please display 3D horizons first"
        )

        return


    smooth = horizons[0].get(
        "smooth",
        False
    )


    st.info(
        f"""
3D Horizon Viewer

Horizons : {len(horizons)}

Smooth   : {smooth}
"""
    )

    filename = st.text_input(
        "Filename Prefix",
        "RGT_3D_Horizon",
        key="hz3d_export_name"
    )

    options = [
        h["id"]
        for h in horizons
    ]

    selected = st.multiselect(
        "Select Horizons",
        options,
        default=options,
        key="hz3d_export_select"
    )

    export_list = [
        h
        for h in horizons
        if h["id"] in selected
    ]

    col1,col2 = st.columns(2)

    with col1:

        if st.button(
            "🚀 Extract Selected Horizons",
            use_container_width=True,
            type="primary"
        ):

            st.session_state[
                "hz3d_export_ready"
            ] = export_list

            st.success(
                f"{len(export_list)} horizon extracted"
            )

    with col2:

        if "hz3d_export_ready" not in st.session_state:
            return

        export_ready = st.session_state[
            "hz3d_export_ready"
        ]

        # =====================================
        # SINGLE FILE
        # =====================================

        if len(export_ready) == 1:

            hz = export_ready[0]

            txt = export_3d_horizon(
                hz,
                header
            )

            st.download_button(
                label=f"⬇ Download Horizon {hz['id']}",
                data=txt,
                file_name=f"{filename}_{hz['id']:03d}.txt",
                mime="text/plain",
                use_container_width=True
            )

        # =====================================
        # ZIP
        # =====================================

        elif len(export_ready) >= 2:

            zip_buffer = BytesIO()

            with zipfile.ZipFile(
                zip_buffer,
                "w",
                zipfile.ZIP_DEFLATED
            ) as z:

                for hz in export_ready:

                    txt = export_3d_horizon(
                        hz,
                        header
                    )

                    z.writestr(
                        f"{filename}_{hz['id']:03d}.txt",
                        txt
                    )

            zip_buffer.seek(0)

            st.download_button(
                label=f"⬇ Download {len(export_ready)} Horizons (.ZIP)",
                data=zip_buffer,
                file_name=f"{filename}_Horizons.zip",
                mime="application/zip",
                use_container_width=True
            )