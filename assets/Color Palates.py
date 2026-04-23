    # ===============================
    # START BUTTON STYLE (4 GRADIENT OPTIONS)
    # ===============================
    st.markdown("""
    <style>

    /* ========== 1. Deep Blue → Indigo ========== */
    .start-btn-blue div.stButton > button {
        background: linear-gradient(135deg,#1e3a8a,#4338ca) !important;
        color: white !important;
        font-size:18px !important;
        font-weight:600 !important;
        padding:14px 28px !important;
        border-radius:14px !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(67,56,202,0.35) !important;
        transition: all 0.25s ease !important;
    }
    .start-btn-blue div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 30px rgba(67,56,202,0.55) !important;
        background: linear-gradient(135deg,#4338ca,#1e3a8a) !important;
    }
    .start-btn-blue div.stButton > button:active {
        transform: scale(0.97);
    }

    /* ========== 2. Sunset Orange → Pink ========== */
    .start-btn-sunset div.stButton > button {
        background: linear-gradient(135deg,#f97316,#ec4899) !important;
        color: white !important;
        font-size:18px !important;
        font-weight:600 !important;
        padding:14px 28px !important;
        border-radius:14px !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(249,115,22,0.35) !important;
        transition: all 0.25s ease !important;
    }
    .start-btn-sunset div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 30px rgba(249,115,22,0.55) !important;
        background: linear-gradient(135deg,#ec4899,#f97316) !important;
    }
    .start-btn-sunset div.stButton > button:active {
        transform: scale(0.97);
    }

    /* ========== 3. Aqua → Light Cyan ========== */
    .start-btn-aqua div.stButton > button {
        background: linear-gradient(135deg,#06b6d4,#67e8f9) !important;
        color: white !important;
        font-size:18px !important;
        font-weight:600 !important;
        padding:14px 28px !important;
        border-radius:14px !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(6,182,212,0.35) !important;
        transition: all 0.25s ease !important;
    }
    .start-btn-aqua div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 30px rgba(6,182,212,0.55) !important;
        background: linear-gradient(135deg,#67e8f9,#06b6d4) !important;
    }
    .start-btn-aqua div.stButton > button:active {
        transform: scale(0.97);
    }

    /* ========== 4. Magenta → Purple ========== */
    .start-btn-magenta div.stButton > button {
        background: linear-gradient(135deg,#d946ef,#8b5cf6) !important;
        color: white !important;
        font-size:18px !important;
        font-weight:600 !important;
        padding:14px 28px !important;
        border-radius:14px !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(139,92,246,0.35) !important;
        transition: all 0.25s ease !important;
    }
    .start-btn-magenta div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 30px rgba(139,92,246,0.55) !important;
        background: linear-gradient(135deg,#8b5cf6,#d946ef) !important;
    }
    .start-btn-magenta div.stButton > button:active {
        transform: scale(0.97);
    }

    </style>
    """, unsafe_allow_html=True)