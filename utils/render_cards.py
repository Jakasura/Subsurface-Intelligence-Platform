import streamlit as st

# ======================================
# 🔥 CARD STYLE (GLOBAL)
# ======================================
card_style = """
    background: linear-gradient(180deg, #0b1220, #060a18);
    border-radius: 16px;
    border: 1px solid rgba(249,115,22,0.35);
    text-align: center;
    padding: 20px;
    box-shadow: 2px 2px 8px rgba(0,0,0,0.2);
"""

def render_cards(metrics_dict, cols_per_row=3):
    metrics_list = list(metrics_dict.items())

    for i in range(0, len(metrics_list), cols_per_row):
        row = metrics_list[i:i+cols_per_row]
        cols = st.columns(len(row), gap="large")

        for col, (title, value) in zip(cols, row):
            with col:
                st.markdown(
                    f"""
                    <div style="{card_style}">
                        <div style="font-size:14px; font-weight:600; color:#f97316;">
                            {title}
                        </div>
                        <div style="font-size:26px; font-weight:700; color:#e5e7eb; margin-top:5px;">
                            {value}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )