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


import streamlit.components.v1 as components

def render_volumetrics_cards(all_scenarios, cols_per_row=3):

    for scenario, metrics in all_scenarios.items():

        st.markdown(f"### 🧪 {scenario}")

        cols = st.columns(cols_per_row)

        for i, (title, value) in enumerate(metrics.items()):

            if "OIIP" in title:
                color = "#f97316"
            elif "GIIP" in title:
                color = "#38bdf8"
            else:
                color = "#22c55e"

            card_html = f"""
            <div style="
                background:linear-gradient(180deg,#0b1220,#060a18);
                border:1px solid {color}55;
                border-radius:16px;
                padding:18px;
                text-align:center;
                box-shadow:2px 2px 8px rgba(0,0,0,0.25);
            ">

                <div style="
                    font-size:13px;
                    font-weight:600;
                    color:{color};
                    margin-bottom:10px;
                ">
                    {title}
                </div>

                <div style="
                    font-size:26px;
                    font-weight:700;
                    color:#e5e7eb;
                ">
                    {value:,.0f}
                </div>

            </div>
            """

            with cols[i % cols_per_row]:
                components.html(card_html, height=140)