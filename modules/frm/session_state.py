# session_state.py
import streamlit as st

# ======================================
# Inisialisasi session state untuk FRM
# ======================================
def init_frm_session_state():
    # Dataframe utama (persistent)
    if "frm_df_full" not in st.session_state:
        st.session_state["frm_df_full"] = None  # master dataframe
    if "frm_result_df" not in st.session_state:
        st.session_state["frm_result_df"] = None  # dataframe hasil kalkulasi

    # Grafik / plot yang ingin disimpan
    if "frm_plots" not in st.session_state:
        st.session_state["frm_plots"] = {}  # key = nama grafik, value = figure/data

    # Hasil kalkulasi per subtab
    if "frm_advanced_results" not in st.session_state:
        st.session_state["frm_advanced_results"] = {}  # key = nama subsubtab

    if "frm_analysis_results" not in st.session_state:
        st.session_state["frm_analysis_results"] = {}  # key = nama subsubtab

    # Track tombol run persistent per subsubtab
    if "frm_run_state" not in st.session_state:
        st.session_state["frm_run_state"] = {}  # key = tombol, value = True/False

# ======================================
# Helper untuk update dataframe
# ======================================
def update_frm_result_df(new_df, merge=True):
    """
    Merge new_df ke frm_result_df / frm_df_full
    merge=True -> merge kolom baru saja
    merge=False -> overwrite semua
    """
    if st.session_state["frm_result_df"] is None:
        st.session_state["frm_result_df"] = new_df.copy()
    elif merge:
        master_df = st.session_state["frm_result_df"]
        for col in new_df.columns:
            if col not in master_df.columns:
                master_df[col] = new_df[col]
        st.session_state["frm_result_df"] = master_df
    else:
        st.session_state["frm_result_df"] = new_df.copy()

    # Selalu update master df full
    st.session_state["frm_df_full"] = st.session_state["frm_result_df"].copy()

# ======================================
# Helper untuk menyimpan plot
# ======================================
def save_plot(name, plot_obj):
    """
    Simpan figure / grafik agar persistent
    """
    st.session_state["frm_plots"][name] = plot_obj

def get_plot(name):
    return st.session_state["frm_plots"].get(name, None)

# ======================================
# Helper untuk subtab advanced
# ======================================
def save_advanced_result(subtab_name, df=None, plots=None):
    st.session_state["frm_advanced_results"][subtab_name] = {
        "df": df,
        "plots": plots
    }

def get_advanced_result(subtab_name):
    return st.session_state["frm_advanced_results"].get(subtab_name, {"df": None, "plots": None})

# ======================================
# Helper untuk subtab analysis
# ======================================
def save_analysis_result(subtab_name, df=None, plots=None):
    st.session_state["frm_analysis_results"][subtab_name] = {
        "df": df,
        "plots": plots
    }

def get_analysis_result(subtab_name):
    return st.session_state["frm_analysis_results"].get(subtab_name, {"df": None, "plots": None})