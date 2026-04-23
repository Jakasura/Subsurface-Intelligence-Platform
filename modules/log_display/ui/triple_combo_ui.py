import streamlit as st
from modules.log_display.core.config_models import CurveConfig
from modules.log_display.renderers.shading_renderer import shade_between_curves
from modules.log_display.ui.shading_ui import render_shading_ui

def render_triple_combo_ui(df, track_index=0, prefix="triple"):

    available_curves = list(df.columns)

    def default_if_exists(candidates):
        return [c for c in candidates if c in available_curves]

    with st.expander(f"🧱 Triple Combo Track {track_index+1}", expanded=True):

        # =====================================================
        # 🔵 TRACK 1
        # =====================================================
        with st.expander("Track 1: GR / SP / CALI", expanded=True):
            default_curves = default_if_exists(['GR','SP','CALI'])
            track1_curves = st.multiselect(
                "Select Curves",
                available_curves,
                default=default_curves,
                key=f"{prefix}_t1_curves_{track_index}"
            )

            track1_cfg = []
            for i, c in enumerate(track1_curves):
                st.markdown(f"**{c} Settings**")
                col1, col2, col3 = st.columns(3)
                with col1:
                    color = st.color_picker(f"{c} Color",
                                            "#00FF00" if c=="GR" else "#0000FF",
                                            key=f"{prefix}_t1_color_{track_index}_{c}")
                    reverse = st.checkbox(
                        "Reverse X",
                        value=False,
                        key=f"{prefix}_t1_reverse_{track_index}_{c.lower()}"
                    )
                with col2:
                    xmin = st.number_input(f"{c} Min",
                                           value=float(df[c].min()) if c in df else 0.0,
                                           key=f"{prefix}_t1_xmin_{track_index}_{c}")
                    xmax = st.number_input(f"{c} Max",
                                           value=float(df[c].max()) if c in df else 100.0,
                                           key=f"{prefix}_t1_xmax_{track_index}_{c}")
                with col3:
                    line_style = st.selectbox("Line Style", ["Solid","Dash","Dot"],
                                              key=f"{prefix}_t1_line_style_{track_index}_{i}")
                    line_width = st.slider("Line Width", 1,6,2,
                                           key=f"{prefix}_t1_line_width_{track_index}_{i}")

                track1_cfg.append({
                    "name": c,
                    "color": color,
                    "xmin": xmin,
                    "xmax": xmax,
                    "style": line_style.lower(),
                    "width": line_width,
                    "reverse": reverse
                })

        # =====================================================
        # 🔴 TRACK 2 (LOG)
        # =====================================================
        with st.expander("Track 2: Resistivity (Log Scale)", expanded=True):
            default_curves = default_if_exists(['ILD','ILM','LL8'])
            track2_curves = st.multiselect(
                "Select Resistivity Curves",
                available_curves,
                default=default_curves,
                key=f"{prefix}_t2_curves_{track_index}"
            )

            track2_cfg = []
            for i, c in enumerate(track2_curves):
                st.markdown(f"**{c} Settings**")
                col1, col2, col3 = st.columns(3)
                with col1:
                    color = st.color_picker(f"{c} Color", "#FF0000",
                                            key=f"{prefix}_t2_color_{track_index}_{c}")
                with col2:
                    xmin = st.number_input(f"{c} Min",
                                           value=max(float(df[c].min()),0.01) if c in df else 0.1,
                                           key=f"{prefix}_t2_xmin_{track_index}_{c}")
                    xmax = st.number_input(f"{c} Max",
                                           value=float(df[c].max()) if c in df else 100.0,
                                           key=f"{prefix}_t2_xmax_{track_index}_{c}")
                with col3:
                    line_style = st.selectbox("Line Style", ["Solid","Dash","Dot"],
                                              key=f"{prefix}_t2_line_style_{track_index}_{i}")
                    line_width = st.slider("Line Width", 1,6,2,
                                           key=f"{prefix}_t2_line_width_{track_index}_{i}")

                track2_cfg.append(
                    CurveConfig(
                        name=c,
                        unit="",
                        color=color,
                        xmin=xmin,       # <- langsung dari number_input
                        xmax=xmax,       # <- langsung dari number_input
                        style=line_style.lower(),
                        width=line_width,
                        scale_type="log"
                    )
                )

        # =====================================================
        # 🟢 TRACK 3 (Density / Neutron / Sonic)
        # =====================================================
        with st.expander("Track 3: Density / Neutron / Sonic", expanded=True):
            def default_if_exists(candidates):
                return [c for c in candidates if c in available_curves]

            track3_cfg = []

            def add_line_ui(track_name, curve_name, idx):
                col1, col2, col3 = st.columns(3)
                with col1:
                    color = st.color_picker(
                        f"{track_name} Color",
                        "#FF0000" if track_name=="Density" else "#0000FF",
                        key=f"{prefix}_{track_name.lower()}_color_{track_index}_{idx}_{curve_name.lower()}"
                    )
                    reverse = st.checkbox(
                        "Reverse X",
                        value=False,
                        key=f"{prefix}_t3_reverse_{track_index}_{idx}_{curve_name.lower()}"
                    )

                with col2:
                    xmin = st.number_input(
                        f"{track_name} Min",
                        value=float(df[curve_name].min()),
                        key=f"{prefix}_{track_name.lower()}_min_{track_index}_{idx}_{curve_name.lower()}"
                    )
                    xmax = st.number_input(
                        f"{track_name} Max",
                        value=float(df[curve_name].max()),
                        key=f"{prefix}_{track_name.lower()}_max_{track_index}_{idx}_{curve_name.lower()}"
                    )
                with col3:
                    line_style = st.selectbox(
                        "Line Style", ["Solid","Dash","Dot"],
                        key=f"{prefix}_{track_name.lower()}_line_style_{track_index}_{idx}_{curve_name.lower()}"
                    )
                    line_width = st.slider(
                        "Line Width", 1,6,2,
                        key=f"{prefix}_{track_name.lower()}_line_width_{track_index}_{idx}_{curve_name.lower()}"
                    )

                return {
                    "name": curve_name,
                    "color": color,
                    "xmin": xmin,
                    "xmax": xmax,
                    "style": line_style.lower(),
                    "width": line_width,
                    "reverse": reverse
                }

            dens_selection = st.multiselect(
                "Density Curve",
                options=available_curves,
                default=default_if_exists(["DENS","DENSITY","Density"]),
                max_selections=1,
                key=f"{prefix}_t3_dens_{track_index}"
            )
            if dens_selection:
                track3_cfg.append(add_line_ui("Density", dens_selection[0], idx=0))

            neut_selection = st.multiselect(
                "Neutron Curve",
                options=available_curves,
                default=default_if_exists(["NEUT","NEUTRON"]),
                max_selections=1,
                key=f"{prefix}_t3_neut_{track_index}")
            if neut_selection:
                track3_cfg.append(add_line_ui("Neutron", neut_selection[0], idx=1))

            dt_selection = st.multiselect(
                "Sonic / DT Curve",
                options=available_curves,
                default=default_if_exists(["DT","SONIC"]),
                max_selections=1,
                key=f"{prefix}_t3_dt_{track_index}")
            if dt_selection:
                track3_cfg.append(add_line_ui("DT", dt_selection[0], idx=2))

    return track1_cfg, track2_cfg, track3_cfg