import streamlit as st
import pandas as pd

from .witsml_loader import (
    get_wells,
    get_wellbores,
    get_log_list,
    get_logs,
    get_trajectory
)

from utils.state_manager import set_df, set_meta


def render_witsml_loader():

    st.subheader("🌐 WITSML Explorer")

    # =============================
    # CONNECTION
    # =============================
    url = st.text_input("WITSML URL")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    version = st.selectbox(
        "WITSML Version",
        ["1.3.1.1", "1.4.1.1"],
        index=0
    )

    if st.button("🔌 Connect"):

        try:
            from .witsml_loader import get_capabilities, detect_witsml_server, get_wells_smart

            cap = get_capabilities(url, username, password)
            server_type = detect_witsml_server(cap)

            st.session_state["witsml_server_type"] = server_type

            with st.expander("🔍 Server Info"):
                st.write(f"Server Type: {server_type}")
                st.code(cap[:1500])

            wells_df = get_wells_smart(url, username, password, version)

            if wells_df.empty:
                if server_type == "petrovault":
                    st.warning("⚠️ PetroVault detected → use manual Well UID")
                else:
                    st.warning("No wells found")
            else:
                st.session_state["witsml_wells"] = wells_df
                st.success(f"{len(wells_df)} wells loaded")

        except Exception as e:
            st.error(str(e))

    server_type = st.session_state.get("witsml_server_type")

    if server_type == "petrovault":

        st.markdown("### ⚙️ Manual Mode (PetroVault)")

        manual_uid = st.text_input("Enter Well UID")

        if manual_uid:
            df = pd.DataFrame([{
                "well_name": manual_uid,
                "uid": manual_uid
            }])

            st.session_state["witsml_wells"] = df

    wells_df = st.session_state.get("witsml_wells")


    # =============================
    # WELL SELECT
    # =============================
    if wells_df is not None and not wells_df.empty:

        if "well_name" not in wells_df.columns:
            st.error("Invalid wells data (missing column)")
            return

        selected_well = st.selectbox(
            "Well",
            wells_df["well_name"].fillna("Unknown Well")
        )

        well_uid = wells_df.loc[
            wells_df["well_name"] == selected_well, "uid"
        ].values[0]

        if st.button("Load Wellbores"):
            wb_df = get_wellbores(url, username, password, well_uid, version)
            st.session_state["witsml_wb"] = wb_df

        wb_df = st.session_state.get("witsml_wb")

        # =============================
        # WELLBORE SELECT
        # =============================
        if wb_df is not None and not wb_df.empty:

            st.markdown("### 🧱 Select Wellbore")

            selected_wb = st.selectbox("Wellbore", wb_df["wellbore_name"])
            wellbore_uid = wb_df.loc[
                wb_df["wellbore_name"] == selected_wb, "uid"
            ].values[0]

            colA, colB = st.columns(2)

            # =============================
            # TRAJECTORY
            # =============================
            with colA:
                if st.button("📡 Preview Trajectory"):
                    df = get_trajectory(url, username, password, well_uid, wellbore_uid, version)

                    if df.empty:
                        st.warning("No trajectory data")
                    else:
                        st.session_state["preview_df"] = df
                        st.dataframe(df.head(), use_container_width=True)

            # =============================
            # LOG LIST
            # =============================
            with colB:
                if st.button("🧾 Load Log List"):
                    logs_df = get_log_list(
                        url, username, password,
                        well_uid, wellbore_uid,
                        version
                    )
                    st.session_state["witsml_logs"] = logs_df

            logs_df = st.session_state.get("witsml_logs")

            # =============================
            # LOG SELECT
            # =============================
            if logs_df is not None and not logs_df.empty:

                st.markdown("### 📊 Select Log")

                selected_log = st.selectbox("Log", logs_df["log_name"])
                log_uid = logs_df.loc[
                    logs_df["log_name"] == selected_log, "uid"
                ].values[0]

                col1, col2 = st.columns(2)

                # =============================
                # PREVIEW
                # =============================
                with col1:
                    if st.button("👁 Preview Log"):
                        df = get_logs(
                            url, username, password,
                            well_uid, wellbore_uid, log_uid,
                            version
                        )

                        if df.empty:
                            st.warning("No log data")
                        else:
                            st.session_state["preview_df"] = df
                            st.dataframe(df.head(), use_container_width=True)

                # =============================
                # IMPORT
                # =============================
                with col2:
                    if st.button("⬇ Import to Dashboard"):
                        df = st.session_state.get("preview_df")

                        if df is None or df.empty:
                            st.warning("No preview data")
                        else:
                            set_df(df, source="witsml")
                            set_meta("active_data_source", "witsml")

                            st.success("Imported to dashboard 🚀")