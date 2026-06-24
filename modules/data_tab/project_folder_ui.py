import streamlit as st
import os
import re
import requests
import zipfile
import tempfile
import shutil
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
            "☁️ Google Drive ZIP",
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
    # MODE 2 - GOOGLE DRIVE ZIP
    # =========================
    elif mode.startswith("☁️"):

        st.info("""
    ### Google Drive ZIP Loader

    Recommended workflow:

    1. Create project ZIP
    2. Upload ZIP to Google Drive
    3. Share as:
    Anyone with the link → Viewer / Editor
    4. Paste Google Drive file link below

    Supported:

    ✔ Google Drive ZIP file
    ✔ Large project archive
    ✔ Streamlit Cloud deployment

    Not Supported:

    ✖ Google Drive Folder
    ✖ Dropbox
    ✖ GitHub
    ✖ OneDrive
    """)

        cloud_input = st.text_input(
            "Google Drive ZIP Link",
            placeholder="https://drive.google.com/file/d/XXXXX/view"
        )

        if "gdrive_project_path" not in st.session_state:
            st.session_state["gdrive_project_path"] = None
        if "gdrive_file_id" not in st.session_state:
            st.session_state["gdrive_file_id"] = None

        cache_key = None
        if cloud_input.strip():
            file_match = re.search(
                r"/file/d/([a-zA-Z0-9_-]+)",
                cloud_input
            )

            if file_match:
                cache_key = file_match.group(1)

        if st.button("Download Project"):
            if not cloud_input.strip():
                if (
                    st.session_state["gdrive_project_path"] is not None
                    and
                    st.session_state["gdrive_file_id"] == cache_key
                ):
                    st.success("Using cached project.")
                    base_path = st.session_state["gdrive_project_path"]
                    scan_result = scan_project_folder(base_path)

                    st.session_state["project_files"] = scan_result
                    df = build_file_table(scan_result)
                    st.dataframe(df, use_container_width=True)

                    return
                st.warning("Please provide a Google Drive ZIP link.")

                st.stop()
            tmpdir = tempfile.mkdtemp()

            try:
                file_id = None
                patterns = [
                    r"/file/d/([a-zA-Z0-9_-]+)",
                    r"id=([a-zA-Z0-9_-]+)"
                ]

                for pattern in patterns:
                    match = re.search(pattern, cloud_input)
                    if match:
                        file_id = match.group(1)
                        break

                if file_id is None:
                    st.error("""
    Invalid Google Drive link.

    Examples:

    https://drive.google.com/file/d/FILE_ID/view

    or

    https://drive.google.com/open?id=FILE_ID
    """)

                    st.stop()
                zip_path = Path(tmpdir) / "project.zip"
                with st.spinner("Downloading project from Google Drive..."):
                    gdown.download(
                        id=file_id,
                        output=str(zip_path),
                        quiet=False,
                        fuzzy=True
                    )

                if not zip_path.exists():
                    st.error("Download failed. ZIP file not found.")
                    st.stop()

                size_mb = (zip_path.stat().st_size / 1024 / 1024)
                st.info(f"Downloaded ZIP size: {size_mb:.1f} MB")

                if zip_path.stat().st_size == 0:

                    st.error(
                        "Downloaded ZIP is empty."
                    )

                    st.stop()

                # =====================================
                # VALIDATE ZIP
                # =====================================

                try:

                    with zipfile.ZipFile(
                        zip_path,
                        "r"
                    ) as z:

                        z.testzip()

                except Exception:

                    st.error("""
    Downloaded file is not a valid ZIP.

    Possible causes:

    • Google Drive file is not ZIP
    • File is private
    • Download quota exceeded
    • Wrong sharing permission

    Required:

    Anyone with the link → Viewer
    """)
                    st.stop()

                extract_dir = (Path(tmpdir) / "project")
                extract_dir.mkdir(exist_ok=True)
                with st.spinner("Extracting project..."):
                    with zipfile.ZipFile(zip_path, "r") as z:
                        z.extractall(extract_dir)

                st.success("Project downloaded successfully.")

                base_path = extract_dir

                st.session_state["gdrive_project_path"] = str(base_path)
                st.session_state["gdrive_file_id"] = file_id

                scan_result = scan_project_folder(base_path)

                st.session_state["project_files"] = scan_result
                df = build_file_table(scan_result)

                if df.empty:

                    st.warning("""
    ZIP extracted successfully
    but no supported files detected.

    Supported:

    • LAS
    • CSV
    • TXT
    • SEGY
    • Horizon
    • Fault
    • Trajectory
    """)
                else:
                    st.success(f"{len(df)} files detected")
                    st.dataframe(df, use_container_width=True)

                    with st.expander("📂 Download Information"):
                        st.write(f"Google Drive File ID: {file_id}")
                        st.write(f"Files detected: {len(df)}")

            except Exception as e:
                st.error(f"Google Drive download failed:\n{e}")
                st.info("""
    Troubleshooting:

    1. ZIP must be shared:
    Anyone with the link → Viewer

    2. File must be ZIP

    3. Google Drive quota must not be exceeded

    4. Try downloading manually
    from browser first

    5. Large project:
    compress using ZIP before upload
    """)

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
    # MODE 4 - DEMO DATA (GITHUB)
    # =========================
    elif mode.startswith("📂"):
        st.info("Loading demo dataset from GitHub...")
        repo_zip = "https://raw.githubusercontent.com/Jakasura/Demo-Data---Subsurface-Intelligence-Platform/806910847a2c6dc82b6603b0b6e9354e25eac6b9/Demo%20Dataset.zip"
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
