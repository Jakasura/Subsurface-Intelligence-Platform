import streamlit as st
import os, re, requests, zipfile, tempfile, shutil
from pathlib import Path
from .project_folder_loader import scan_project_folder, build_file_table
from .project_file_selector import render_file_selector
import gdown


def render_project_folder_selector():

    st.markdown("### 📁 Project Data Loader")

    mode = st.radio(
        "Select Data Mode",
        [
            "📁 Local Project Folder (DEV ONLY)",
            "☁️ Cloud Folder Path",
            "📦 ZIP Upload",
            "📂 Demo Dataset"
        ],
        horizontal=False
    )

    # =========================
    # MODE 1 - LOCAL FOLDER
    # =========================
    if mode.startswith("📁"):

        st.info("⚠️ Use this only when running dashboard locally (Windows/Linux machine).")

        base_path = st.text_input(
            "Project folder path",
            value="G:/My Drive/ProjectData"
        )

        if st.button("Scan Folder"):
            try:
                scan_result = scan_project_folder(base_path)
                st.session_state["project_files"] = scan_result

                df = build_file_table(scan_result)
                st.success(f"{len(df)} files found")
                st.dataframe(df, use_container_width=True)

            except Exception as e:
                st.error(str(e))

    # =========================
    # MODE 2 - CLOUD FOLDER
    # =========================
    elif mode.startswith("☁️"):

        st.info("""
    Cloud Folder Mode supports:

    • Google Drive folder
    • Google Drive zip
    • Dropbox link
    • OneDrive share link
    • GitHub repository zip
    • Mounted cloud path

    Examples:

    Google Drive folder
    https://drive.google.com/drive/folders/XXXXX

    Dropbox
    https://www.dropbox.com/scl/fi/XXXXX/project.zip

    GitHub
    https://github.com/user/repo
    """)

        cloud_input = st.text_input("Cloud link OR mounted path")

        if st.button("Scan Cloud Folder"):

            tmpdir = tempfile.mkdtemp()

            # =====================================
            # HELPERS
            # =====================================
            def download_file(url, save_path):
                r = requests.get(url, stream=True)
                if r.status_code != 200:
                    raise ValueError(f"Download failed: {url}")
                with open(save_path, "wb") as f:
                    for chunk in r.iter_content(8192):
                        f.write(chunk)
                return save_path

            def unzip_to_folder(zip_path, extract_to):
                with zipfile.ZipFile(zip_path, "r") as zip_ref:
                    zip_ref.extractall(extract_to)
                return extract_to

            # =====================================
            # CASE 1 — LOCAL OR MOUNTED PATH
            # =====================================
            if os.path.exists(cloud_input):
                base_path = cloud_input

            # =====================================
            # GOOGLE DRIVE ZIP LINK
            # =====================================
            elif "drive.google.com" in cloud_input and "export=download" in cloud_input:
                zip_path = Path(tmpdir) / "gdrive.zip"
                with st.spinner("Downloading from Google Drive..."):
                    download_file(cloud_input, zip_path)
                base_path = unzip_to_folder(zip_path, tmpdir)

            # =====================================
            # GOOGLE DRIVE FOLDER LINK
            # =====================================
            elif "drive.google.com/drive/folders" in cloud_input:
                folder_id = re.search(
                    r"folders/([a-zA-Z0-9_-]+)",
                    cloud_input
                )

                if not folder_id:
                    st.error("Invalid Google Drive folder link")
                    return
                import gdown
                folder_id = folder_id.group(1)
                with st.spinner("Downloading Google Drive folder..."):
                    gdown.download_folder(
                        id=folder_id,
                        output=tmpdir,
                        quiet=False,
                        use_cookies=False
                    )

                base_path = tmpdir
                st.success("Google Drive folder downloaded")

            # =====================================
            # DROPBOX
            # =====================================
            elif "dropbox.com" in cloud_input:
                url = cloud_input.replace("?dl=0", "?dl=1")
                zip_path = Path(tmpdir) / "dropbox.zip"
                with st.spinner("Downloading Dropbox zip..."):
                    download_file(url, zip_path)
                base_path = unzip_to_folder(zip_path, tmpdir)

            # =====================================
            # ONEDRIVE
            # =====================================
            elif "onedrive.live.com" in cloud_input:
                url = cloud_input.replace("redir?", "download?")
                zip_path = Path(tmpdir) / "onedrive.zip"
                with st.spinner("Downloading OneDrive zip..."):
                    download_file(url, zip_path)
                base_path = unzip_to_folder(zip_path, tmpdir)

            # =====================================
            # GITHUB REPO
            # =====================================
            elif "github.com" in cloud_input:
                if not cloud_input.endswith(".zip"):
                    cloud_input = cloud_input.rstrip("/") + "/archive/refs/heads/main.zip"
                zip_path = Path(tmpdir) / "github.zip"
                with st.spinner("Downloading GitHub repo..."):
                    download_file(cloud_input, zip_path)
                base_path = unzip_to_folder(zip_path, tmpdir)

            else:

                st.error("""
    Unsupported link.

    Supported:
    • Google Drive folder
    • Google Drive zip
    • Dropbox zip
    • OneDrive zip
    • GitHub repo
    • mounted path
    """)
                return

            # =====================================
            # SCAN PROJECT
            # =====================================
            try:
                scan_result = scan_project_folder(base_path)
                st.session_state["project_files"] = scan_result
                df = build_file_table(scan_result)

                if df.empty:
                    st.warning("No supported files detected")

                else:
                    st.success(f"{len(df)} files detected")
                    st.dataframe(df, use_container_width=True)
                    with st.expander("📂 Extracted folder"):
                        st.write(base_path)

            except Exception as e:
                st.error(str(e))

    # =========================
    # MODE 3 - ZIP UPLOAD
    # =========================
    elif mode.startswith("📦"):

        st.info("""
    Upload ZIP project containing:
    LAS / Trajectory / Seismic / Horizon / Fault files

    Supported archive:
    ✔ ZIP (recommended)
    ❌ RAR not supported in web deployment
    """)

        uploaded_file = st.file_uploader(
            "Upload ZIP Project",
            type=["zip"],
            help="RAR not supported. Please upload ZIP."
        )

        # =========================
        # persist extracted folder in session
        # =========================
        if "zip_project_path" not in st.session_state:
            st.session_state["zip_project_path"] = None

        if uploaded_file is not None:

            # create persistent temp dir once
            if st.session_state["zip_project_path"] is None:

                tmpdir = tempfile.mkdtemp()
                zip_path = Path(tmpdir) / uploaded_file.name

                try:
                    # save zip
                    with open(zip_path, "wb") as f:
                        f.write(uploaded_file.read())

                    # extract
                    with zipfile.ZipFile(zip_path, "r") as z:
                        z.extractall(tmpdir)

                    st.session_state["zip_project_path"] = tmpdir

                    st.success("ZIP extracted successfully")

                except zipfile.BadZipFile:
                    st.error("Invalid ZIP file")
                    return

                except Exception as e:
                    st.error(f"Extraction failed: {e}")
                    return

            # =========================
            # scan extracted folder
            # =========================
            base_path = st.session_state["zip_project_path"]

            try:
                scan_result = scan_project_folder(base_path)
                st.session_state["project_files"] = scan_result
                df = build_file_table(scan_result)

                if df.empty:
                    st.warning("No supported files detected inside ZIP")

                else:
                    st.success(f"{len(df)} files loaded from ZIP")
                    st.dataframe(df, use_container_width=True)

                    with st.expander("📂 Extracted folder structure"):
                        st.write(base_path)

            except Exception as e:
                st.error(str(e))

    # =========================
    # MODE 4 - DEMO DATA (GITHUB / LOCAL)
    # =========================
    # elif mode.startswith("📂"):
    #     st.info("Loading demo dataset from GitHub...")

    #     repo_zip = "https://raw.githubusercontent.com/Jakasura/Demo-Data---Subsurface-Intelligence-Platform/f37d62581d800696493478b00fdc9ea19b80e3e9/Demo%20Files.zip"
    #     tmpdir = tempfile.mkdtemp()
    #     zip_path = Path(tmpdir) / "demo.zip"
    #     with st.spinner("Downloading demo dataset..."):
    #         r = requests.get(repo_zip)
    #         with open(zip_path, "wb") as f:
    #             f.write(r.content)
    #         with zipfile.ZipFile(zip_path, "r") as z:
    #             z.extractall(tmpdir)

    #     # folder name biasanya repo-main
    #     extracted_folder = list(Path(tmpdir).glob("*"))[0]
    #     base_path = extracted_folder
    #     try:
    #         scan_result = scan_project_folder(base_path)
    #         st.session_state["project_files"] = scan_result
    #         df = build_file_table(scan_result)
    #         st.success(f"Demo dataset loaded: {len(df)} files")
    #         st.dataframe(df, use_container_width=True)
    #         with st.expander("📂 Demo source"):
    #             st.write(repo_zip)

    #     except Exception as e:
    #         st.error(str(e))

    # =========================
    # MODE 4 - DEMO DATA (GITHUB)
    # =========================
    elif mode.startswith("📂"):
        st.info("Loading demo dataset from GitHub...")
        repo_zip = "https://raw.githubusercontent.com/Jakasura/Demo-Data---Subsurface-Intelligence-Platform/f37d62581d800696493478b00fdc9ea19b80e3e9/Demo%20Files.zip"
        tmpdir = Path(tempfile.mkdtemp())
        zip_path = tmpdir / "demo.zip"

        with st.spinner("Downloading demo dataset..."):
            r = requests.get(repo_zip)

            if r.status_code != 200:
                st.error("Failed to download demo data")
                st.stop()

            with open(zip_path, "wb") as f:
                f.write(r.content)

        # extract
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(tmpdir)

        # find extracted folder
        folders = [p for p in tmpdir.iterdir() if p.is_dir()]

        if len(folders) == 1:
            base_path = folders[0]
        else:
            base_path = tmpdir

        try:

            scan_result = scan_project_folder(base_path)
            st.session_state["project_files"] = scan_result
            df = build_file_table(scan_result)

            st.success(f"Demo dataset loaded: {len(df)} files")
            st.dataframe(df, use_container_width=True)

            with st.expander("📂 Demo source"):
                st.write(repo_zip)

        except Exception as e:
            st.error(str(e))    
    
    # =========================
    # FILE SELECTOR
    # =========================
    if "project_files" in st.session_state:
        render_file_selector(st.session_state["project_files"])
