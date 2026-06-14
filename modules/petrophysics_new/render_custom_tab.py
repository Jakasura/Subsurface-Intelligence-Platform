from .debug.debug_custom_tab import debug_custom_tab
import streamlit as st
import pandas as pd
import numpy as np
from modules.petrophysics_new.helpers import _display_table_new
from utils.plot_petrophysics import create_log_plot

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_masked_df,
    add_column,
    set_result,
    get_result,
    get_meta,
    get_grouped_curve_options,
    build_col_name,
)

def render_custom_tab():

    st.subheader("🧮 Custom Formula / Manual Calculation")

    # ===============================
    # GET MASTER DATA (CRITICAL)
    # ===============================
    df = get_masked_df()
    options = get_grouped_curve_options()
    if df.empty:
        st.info("⬅️ Upload LAS file first.")
        return

    # ===============================
    # CHEAT SHEET FORMULA
    # ===============================
    formula_list = [
        {
            "name": "Volume Shale",
            "example": "Volume_Shale = (GR - GR_min) / (GR_max - GR_min)",
            "description": "Hitung volume shale berdasarkan gamma ray log"
        },
        {
            "name": "Bulk Modulus",
            "example": "Bulk_Modulus = RHOB * (1 - NPHI)",
            "description": "Bulk modulus sederhana menggunakan density dan porositas"
        },
        {
            "name": "Porosity Adjusted",
            "example": "Porosity_Adj = NPHI * factor",
            "description": "Koreksi porositas dengan faktor tertentu"
        },
        {
            "name": "Saturation",
            "example": "Saturation = (RHOB - RHOB_fluid) / (RHOB_matrix - RHOB_fluid)",
            "description": "Hitung saturasi air dari densitas matriks dan fluida"
        },
        {
            "name": "Mixed Curve Example",
            "example": "MixedCurve = (RHOB - NPHI)**2 + GR*factor",
            "description": "Menggabungkan beberapa log/kurva dengan konstanta"
        },
        {
            "name": "Effective Porosity",
            "example": "Phi_eff = NPHI * (1 - Volume_Shale)",
            "description": "Porositas efektif yang dikoreksi volume shale"
        },
        {
            "name": "Water Saturation Archie",
            "example": "Sw = ((a * Rw) / (Rt * Phi**m))**(1/n)",
            "description": "Saturasi air menggunakan persamaan Archie"
        },
        {
            "name": "Bulk Density Porosity",
            "example": "Porosity_BD = (RHOB_matrix - RHOB) / (RHOB_matrix - RHOB_fluid)",
            "description": "Porositas dari log densitas"
        }
    ]

    st.subheader("ℹ️ Formula Cheat Sheet")

    with st.expander("📋 Interactive Formula Cheat Sheet"):
        for formula in formula_list:
            if st.button(f"🔹 {formula['name']}", key=f"cs_{formula['name']}"):
                st.code(formula['example'])
                st.markdown(f"**Description:** {formula['description']}")
                st.success("Copy formula into input below")

    # with st.expander("📘 Available Operators & Functions"):
    # ===============================
    # CUSTOM FORMULA INFO POPUP
    # ===============================
    with st.expander("Click here to see the list of available calculations and examples"):
        st.markdown("""
        ##✅ Operators
        | Operator | Example | Description |
        |----------|--------|-------------|
        | `+` | `New = RHOB + NPHI` | Penjumlahan antar kolom |
        | `-` | `New = RHOB - NPHI` | Pengurangan antar kolom |
        | `*` | `New = RHOB * NPHI` | Perkalian antar kolom |
        | `/` | `New = RHOB / NPHI` | Pembagian antar kolom |
        | `**` | `New = NPHI ** 2` | Pangkat / eksponensial |
        | `()` | `New = (RHOB - 1.0) / NPHI` | Grup operasi |

        ##✅ NumPy Functions (Available in formula)
        | Function | Example | Description |
        |----------|--------|-------------|
        | `log()` | `New = log(RHOB)` | Logaritma natural |
        | `log10()` | `New = log10(RHOB)` | Logaritma basis 10 |
        | `exp()` | `New = exp(NPHI)` | Eksponensial |
        | `sqrt()` | `New = sqrt(RHOB)` | Akar kuadrat |
        | `sin()` / `cos()` / `tan()` | `New = sin(RHOB)` | Fungsi trigonometri |
        | `abs()` | `New = abs(RHOB - NPHI)` | Nilai absolut |
        | `maximum()` / `minimum()` | `New = maximum(RHOB, NPHI)` | Nilai maksimum/minimum antar kolom |

        ##✅ Example Formulas for Petrophysics
        | Formula | Description |
        |---------|-------------|
        | `Porosity_Adj = NPHI * 0.85` | Koreksi porositas |
        | `Density_Corr = RHOB - 0.3*NPHI` | Density corrected |
        | `Volume_Shale = (GR - GR_min) / (GR_max - GR_min)` | Hitung volume shale |
        | `Bulk_Modulus = RHOB * (1 - NPHI)` | Bulk modulus sederhana |
        | `Log_Ratio = log(RHOB / NPHI)` | Logaritma rasio |
        | `Density_Sq = RHOB ** 2` | Density kuadrat |
        | `Abs_Diff = abs(RHOB - NPHI)` | Perbedaan absolut |
        | `Sine_Log = sin(log(RHOB))` | Kombinasi fungsi |
        """)
    # ===============================
    # CURVE LIST (AUTO INCLUDE SEMUA)
    # ===============================
    # curve_list = df.columns.tolist()

    # ===============================
    # CUSTOM FORMULA
    # ===============================
    st.subheader("⚡Custom Calculations")

    st.markdown("Select reference curves (optional):")
    selected_cols = st.multiselect(
        "Reference Curves",
        options=options,
        default=[]
    )

    custom_formula = st.text_input(
        "Formula (e.g. NewCurve = (RHOB - NPHI)**2 + GR*factor):"
    )

    col1, col2, col3 = st.columns([1,2,1])

    # ===============================
    # VARIABLE DETECTION
    # ===============================
    import re

    def extract_variables(expr):
        return set(re.findall(r"[A-Za-z_]\w*", expr))

    user_inputs = {}

    with col1:
        if "custom_calculated" not in st.session_state:
            st.session_state["custom_calculated"] = False
        if custom_formula and "=" in custom_formula:

            col_name, expr = custom_formula.split("=", 1)
            col_name = col_name.strip()
            expr = expr.strip()

            # pakai SEMUA kolom (ini kunci)
            safe_dict = {c: df[c] for c in df.columns}

            variables = extract_variables(expr)

            # exclude numpy functions
            allowed_funcs = {
                "log","log10","exp","sqrt","abs",
                "sin","cos","tan","maximum","minimum"
            }

            missing_vars = [
                v for v in variables
                if v not in safe_dict and v not in allowed_funcs
            ]

            # input manual parameter
            for var in missing_vars:
                user_inputs[var] = st.number_input(
                    f"{var}",
                    value=0.0,
                    step=0.01,
                    key=f"custom_{var}"
                )

        # ===============================
        # APPLY FORMULA
        # ===============================
        if st.button("Apply Custom Formula"):

            if not custom_formula or "=" not in custom_formula:
                st.error("⚠️ Format: NewCol = expression")
                return

            try:
                col_name, expr = custom_formula.split("=", 1)
                col_name = col_name.strip()
                expr = expr.strip()

                df = get_masked_df()

                # ===============================
                # SAFE DICT
                # ===============================
                safe_dict = {c: df[c] for c in df.columns}
                safe_dict.update(user_inputs)

                safe_dict.update({
                    'np': np,
                    'log': np.log,
                    'log10': np.log10,
                    'exp': np.exp,
                    'sqrt': np.sqrt,
                    'abs': np.abs,
                    'sin': np.sin,
                    'cos': np.cos,
                    'tan': np.tan,
                    'maximum': np.maximum,
                    'minimum': np.minimum
                })

                # ===============================
                # EVALUATE
                # ===============================
                result = pd.eval(expr, local_dict=safe_dict)

                # ===============================
                # SAVE (CRITICAL FIX)
                # ===============================
                actual_col = add_column(
                    col_name,
                    result,
                    source="custom_formula",
                    overwrite=True
                )

                debug_custom_tab(
                    depth_m=df["DEPT"] if "DEPT" in df.columns else np.arange(len(result)),
                    result=result,
                    formula_name=col_name,
                    expr=expr,
                    base_cols=selected_cols
                )

                set_result("custom", "last_formula", {
                    "name": actual_col,
                    "expr": expr
                })
                st.session_state["custom_calculated"] = True
                st.success(f"✅ {actual_col} created")

            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                return

    # ===============================
    # DISPLAY
    # ===============================
    with col2:
        st.subheader("📈 Log Display")

        df = get_masked_df()
        last = get_result("custom", "last_formula", {})
        col_name = last.get("name")

        if not st.session_state["custom_calculated"]:
            st.info("Apply Custom Formula First")
        else:
            if col_name and col_name in df.columns:

                plot_cols = [col_name] + selected_cols
                title=f"{col_name}"
                fig = create_log_plot(
                    df,
                    {"Custom": plot_cols},
                    title=title
                )

                # =========================
                # 🎨 CUSTOM STYLE
                # =========================
                fig.update_layout(
                    # Background canvas
                    paper_bgcolor="#0e1117",   # luar plot
                    plot_bgcolor="#393E46",    # area dalam plot

                    # Title center
                    title={
                        "text": title,
                        "x": 0.5,              # center
                        "xanchor": "center",
                        "yanchor": "top"
                    },

                    # Font warna putih biar kontras
                    font=dict(color="white")
                )

                st.plotly_chart(fig, use_container_width=True)

    with col3:
        st.subheader("📊 Table")

        df = get_masked_df()
        last = get_result("custom", "last_formula", {})
        col_name = last.get("name")

        if not st.session_state["custom_calculated"]:
            st.info("Apply Custom Formula First")
        else:
            if col_name and col_name in df.columns:

                display_cols = ["DEPT", col_name] + selected_cols
                display_cols = list(dict.fromkeys(display_cols))

                _display_table_new(df, display_cols)