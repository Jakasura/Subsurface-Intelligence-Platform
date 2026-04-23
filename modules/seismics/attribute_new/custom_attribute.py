import streamlit as st
import numpy as np
import re
from ..attribute_new.att_helpers import match_shape

def render_custom_attribute_tab():

    st.subheader("⚡ Custom Attribute")

    attr_dict = st.session_state.get("attr_results", {})

    if not attr_dict:
        st.warning("No attribute available")
        return

    attr_names = list(attr_dict.keys())

    # =====================================================
    # MODE
    # =====================================================
    mode = st.radio("Mode", ["Simple", "Advanced"], horizontal=True)

    # =====================================================
    # 🔹 SIMPLE MODE
    # =====================================================
    if mode == "Simple":

        col1, col2 = st.columns(2)

        with col1:
            attr_a = st.selectbox("Attribute A", attr_names, key="cust_A")

        with col2:
            attr_b = st.selectbox("Attribute B", attr_names, key="cust_B")

        operation = st.selectbox(
            "Operation",
            ["A + B", "A - B", "A * B", "A / B", "A > B", "A < B"]
        )

        name = st.text_input("Output Name", value="Custom Attribute")

        if st.button("▶ Apply Simple Formula"):

            A = attr_dict[attr_a]["data"]
            B = attr_dict[attr_b]["data"]

            if A.shape != B.shape:
                st.warning(f"Shape mismatch: {A.shape} vs {B.shape} → auto-cropping")

                A, B = match_shape(A, B)

            try:
                if operation == "A + B":
                    result = A + B
                elif operation == "A - B":
                    result = A - B
                elif operation == "A * B":
                    result = A * B
                elif operation == "A / B":
                    result = np.divide(A, B, where=B != 0)
                elif operation == "A > B":
                    result = (A > B).astype(float)
                elif operation == "A < B":
                    result = (A < B).astype(float)

                st.session_state["attr_results"][name] = {
                    "data": result
                }

                st.success(f"Saved: {name}")

            except Exception as e:
                st.error(f"Error: {e}")

    # =====================================================
    # 🔹 ADVANCED MODE
    # =====================================================
    else:

        st.markdown("### Formula Example:")
        st.code("NewAttr = (A * B) + np.sqrt(C)")

        st.markdown("### Available Attributes:")
        st.write(attr_names)

        formula = st.text_input("Formula")

        def extract_variables(expr):
            return set(re.findall(r"[A-Za-z_]\w*", expr))

        user_inputs = {}

        if formula and "=" in formula:

            col_name, expr = formula.split("=", 1)
            col_name = col_name.strip()
            expr = expr.strip()

            variables = extract_variables(expr)

            allowed_funcs = {
                "np", "log", "log10", "exp", "sqrt", "abs",
                "sin", "cos", "tan", "maximum", "minimum"
            }

            missing_vars = [
                v for v in variables
                if v not in attr_names and v not in allowed_funcs
            ]

            for var in missing_vars:
                user_inputs[var] = st.number_input(
                    f"{var}",
                    value=0.0,
                    key=f"cust_{var}"
                )

        if st.button("▶ Apply Advanced Formula"):

            if not formula or "=" not in formula:
                st.error("Format: NewAttr = expression")
                return

            try:
                col_name, expr = formula.split("=", 1)
                col_name = col_name.strip()
                expr = expr.strip()

                # =========================
                # SAFE DICT
                # =========================
                safe_dict = {
                    name: attr_dict[name]["data"]
                    for name in attr_names
                }

                safe_dict.update(user_inputs)

                safe_dict.update({
                    "np": np,
                    "log": np.log,
                    "log10": np.log10,
                    "exp": np.exp,
                    "sqrt": np.sqrt,
                    "abs": np.abs,
                    "sin": np.sin,
                    "cos": np.cos,
                    "tan": np.tan,
                    "maximum": np.maximum,
                    "minimum": np.minimum
                })

                shapes = [attr_dict[name]["data"].shape for name in attr_names]

                min_il = min(s[0] for s in shapes)
                min_xl = min(s[1] for s in shapes)
                min_t  = min(s[2] for s in shapes)

                safe_dict = {
                    name: attr_dict[name]["data"][:min_il, :min_xl, :min_t]
                    for name in attr_names
                }

                result = eval(expr, {"__builtins__": {}}, safe_dict)

                st.session_state["attr_results"][col_name] = {
                    "data": result
                }

                st.success(f"Saved: {col_name}")

            except Exception as e:
                st.error(f"Error: {e}")