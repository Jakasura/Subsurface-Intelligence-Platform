import streamlit as st
import torch
import numpy as np

if torch.cuda.is_available():
    gpu_name = torch.cuda.get_device_name(0)
else:
    gpu_name = "CPU"
from .rgt_inference import run_rgt_estimation
from .rgt_horizon import extract_rgt_horizons
from .rgt_visualization import render_rgt_viewer
from utils.render_cards import render_cards

MODEL_NAME = "RGT-Est_CIG-Benchmark.pt"
ULTRA_INFER_SHAPE      = (400,512,512)
HIGH_INFER_SHAPE       = (320,384,384)
MEDIUM_INFER_SHAPE     = (192,256,256)
LOW_INFER_SHAPE        = (128,128,128)
PREVIEW_INFER_SHAPE    = (96,96,96)

def estimate_memory_gb(shape):
    voxels = np.prod(shape)
    estimated = (
        voxels *
        3 *
        4 *
        8
    ) / (1024 ** 3)

    return round(estimated, 2)

def get_infer_shape(mode):

    mapping = {
        "Preview": PREVIEW_INFER_SHAPE,
        "Low": LOW_INFER_SHAPE,
        "Medium": MEDIUM_INFER_SHAPE,
        "High": HIGH_INFER_SHAPE,
        "Ultra": ULTRA_INFER_SHAPE
    }

    return mapping[mode]

def render_rgt_tab():

    with st.expander(
        "📚 RGT-Est Research Attribution",
        expanded=False
    ):

        st.markdown("""
    **RGT-Est**

    Learning Stratigraphically Consistent Relative Geologic Time
    from 3D Seismic Data via Sinusoidal Mapping

    **Authors**

    • Yimin Dou  
    • Xinming Wu  
    • Hui Gao  
    • Zhengfa Bi

    **Publication**

    arXiv:2605.01273 (2026)

    **Model**

    RGT-Est_CIG-Benchmark.pt

    **License**

    • Source Code: MIT License  
    • Model Weights: CC BY 4.0

    This dashboard integrates the published RGT-Est model
    for seismic relative geologic time estimation.

    Please cite the original publication when using
    RGT-derived results in academic work.
    """)

    st.subheader("Relative Geologic Time (RGT)")
    cube = st.session_state.get("seismic_cube_3d")
    if cube is None:

        st.info(
            "📂 Please load a 3D seismic cube first to use Relative Geologic Time (RGT)"
        )

        st.markdown("""
        ### Relative Geologic Time (RGT)

        RGT transforms seismic reflectors into a continuous
        relative geologic time volume, enabling automatic horizon
        tracking, stratigraphic interpretation, and Wheeler-domain analysis.

        ### Available Features

        • RGT Volume Estimation  
        • Automatic Horizon Extraction  
        • Seismic + Horizon Overlay  
        • Inline / Crossline Interpretation  
        • Interactive 3D Visualization  
        • Horizon Smoothing  
        • Multi-Quality Inference (Preview → Ultra)  
        • GPU Accelerated Processing  

        ---

        ### Recommended Input

        • 3D Seismic Cube (Inline × Crossline × Time)  
        • SEG-Y Imported Volume  
        • Quality Controlled Seismic Data  

        ---

        ### Typical Applications

        • Horizon Interpretation  
        • Sequence Stratigraphy  
        • Wheeler Transform Analysis  
        • Depositional System Mapping  
        • Relative Chronostratigraphy  
        • Structural Interpretation  

        ---

        ### Research Attribution

        This module is based on the open-source **RGT-Est**
        (Relative Geologic Time Estimation) framework:

        **"Learning Stratigraphically Consistent Relative Geologic Time from 3D Seismic Data via Sinusoidal Mapping"**

        Yimin Dou, Xinming Wu, Hui Gao, Zhengfa Bi

        Released as part of the CIGBench benchmark.

        The original method introduces a sinusoidal mapping
        representation for stratigraphically consistent RGT estimation
        from 3D seismic volumes and supports optional horizon-guided inference.

        If you use RGT results in research publications,
        please cite the original authors.

        ---

        ### Citation

        Dou, Y., Wu, X., Gao, H., & Bi, Z. (2026)

        *Learning Stratigraphically Consistent Relative Geologic Time
        from 3D Seismic Data via Sinusoidal Mapping.*

        arXiv:2605.01273

        ---
        """)
        return

    if "rgt_volume" not in st.session_state:
        st.session_state.rgt_volume = None

    if "rgt_horizons" not in st.session_state:
        st.session_state.rgt_horizons = None

    if "rgt_mask" not in st.session_state:
        st.session_state.rgt_mask = None

    estimation_tab, viewer_tab = st.tabs(
        [
            "⚙️ Estimation",
            "👁 Viewer & Horizons"
        ]
    )

    with estimation_tab:

        mode = st.selectbox(
            "Inference Quality",
            [
                "Preview",
                "Low",
                "Medium",
                "High",
                "Ultra"
            ],
            index=2
        )

        shape = get_infer_shape(mode)
        voxels = np.prod(shape)

        quality_info = {
            "Preview": "Fast testing",
            "Low": "Quick interpretation",
            "Medium": "Balanced quality",
            "High": "Production quality",
            "Ultra": "Maximum quality"
        }

        device = "CUDA" if torch.cuda.is_available() else "CPU"

        gpu_required_modes = ["High", "Ultra"]

        gpu_available = torch.cuda.is_available()
        gpu_required = mode in gpu_required_modes

        actual_mode = mode

        if not gpu_available and mode in ["High", "Ultra"]:

            st.warning(
                f"{mode} requires CUDA GPU.\n"
                "Automatically switched to Medium."
            )

            actual_mode = "Medium"

        compatibility = "✅ Supported"

        if gpu_required and not gpu_available:
            compatibility = "❌ CUDA Required"
        render_cards(
            {
                "Quality": mode,
                "Inference Shape": str(shape),
                "Voxels": f"{voxels:,}",
                "Est. Memory": f"{estimate_memory_gb(shape)} GB",
                "Profile": quality_info[mode],
                "Compatibility": compatibility,
            },
            cols_per_row=6
        )

        gpu_mem_recommend = {
            "Preview": "CPU / Any GPU",
            "Low": "4 GB+",
            "Medium": "6 GB+",
            "High": "10 GB+",
            "Ultra": "16 GB+"
        }

        st.markdown(
            """
            <div style="height:35px;"></div>
            """,
            unsafe_allow_html=True
        )

        render_cards(
            {
                # "Input Shape": str(cube.shape),
                "Inline": cube.shape[0],
                "Crossline": cube.shape[1],
                "Samples": cube.shape[2],
                "Device": device,
                # "GPU": gpu_name,
                "Recommended VRAM": gpu_mem_recommend[mode]
            },
            cols_per_row=7
        )

        st.caption(
            f"Recommended GPU Memory: "
            f"{gpu_mem_recommend[mode]}"
        )

        st.markdown(
            """
            <div style="height:35px;"></div>
            """,
            unsafe_allow_html=True
        )

        run_clicked = st.button(
            "🚀 Run RGT Estimation",
            use_container_width=True,
            type="primary",
            disabled=(gpu_required and not gpu_available)
        )

        if run_clicked:

            if gpu_required and not gpu_available:

                st.error(
                    f"{mode} mode requires CUDA GPU.\n\n"
                    "Please select Preview, Low, or Medium."
                )

            try:
                with st.spinner(f"Running RGT-Est ({actual_mode})..."):
                    rgt = run_rgt_estimation(cube, mode=actual_mode)
                    st.session_state.rgt_volume = rgt
                st.success("RGT estimation complete")

            except Exception as e:
                st.error(str(e))

        if mode == "Ultra":
            st.warning(
                "Ultra mode may require significant GPU memory "
                "and can take several minutes."
            )

        elif mode == "High":
            st.info("High mode recommended for final interpretation.")

    with viewer_tab:
        if st.session_state.rgt_volume is None:
            st.info("Run RGT estimation first.")

        else:
            seismic = st.session_state.get("seismic_cube_3d")
            rgt = st.session_state.get("rgt_volume")
            header = st.session_state.get("seismic_header")
            n_il, n_xl, n_t = seismic.shape
            sample_interval = header.get("sample_interval_ms", 1.0)
            times = np.arange(n_t) * sample_interval
            inlines = np.asarray(header.get("inlines", np.arange(n_il)))
            crosslines = np.asarray(header.get("crosslines", np.arange(n_xl)))

            render_cards(
                {
                    "Inline Range":
                        f"{inlines.min()} - {inlines.max()}",
                    "Crossline Range":
                        f"{crosslines.min()} - {crosslines.max()}",
                    "Time Range":
                        f"{times.min():.0f} - {times.max():.0f} ms",
                    "Total Inlines":
                        len(inlines),
                    "Total Crosslines":
                        len(crosslines),
                    "Samples":
                        n_t
                },
                cols_per_row=6
            )
            st.divider()
            render_rgt_viewer()