import io
import gdown
import tempfile
import os
import re
import requests
import streamlit as st

def download_file(url):
    """Download file from URL with automatic filename detection."""
    if "drive.google.com" in url:
        url = convert_gdrive_url(url)

    response = requests.get(url, stream=True)
    if response.status_code != 200:
        raise ValueError(f"Download failed ({response.status_code})")

    # Get filename from header
    filename = None
    content_disp = response.headers.get("Content-Disposition")
    if content_disp:
        match = re.findall('filename="(.+)"', content_disp)
        if match:
            filename = match[0]

    # Fallback filename
    if not filename:
        filename = url.split("/")[-1]

    file_obj = io.BytesIO(response.content)
    file_obj.name = filename
    return file_obj

def convert_gdrive_url(url):
    """Convert Google Drive URL to direct download link."""
    file_id = extract_gdrive_file_id(url)
    if not file_id:
        raise ValueError("Invalid Google Drive URL")
    return f"https://drive.google.com/uc?export=download&id={file_id}"

def extract_gdrive_file_id(url):
    patterns = [r"/file/d/([a-zA-Z0-9_-]+)", r"id=([a-zA-Z0-9_-]+)"]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None

def render_cloud_segy_uploader(key_prefix="segy_cloud"):
    """Cloud uploader khusus untuk seismic files (sgy/segy)"""
    st.markdown("### ☁️ Import Seismic SEG-Y from Cloud")
    
    # ⚠️ Informasi tambahan untuk user
    st.info(
        "⚠️ Please make sure the Google Drive link is **shared as 'Anyone with the link can view'**. "
        "Restricted links will not work."
    )

    mode = st.radio(
        "Download Mode",
        ["Auto (fast)", "Robust (gdown)"],
        horizontal=True,
        key=f"{key_prefix}_mode"
    )
    urls_text = st.text_area(
        "Paste file link",
        height=120,
        key=f"{key_prefix}_urls"
    )

    if f"{key_prefix}_files" not in st.session_state:
        st.session_state[f"{key_prefix}_files"] = []

    # Download button
    if st.button("Download SEG-Y files", key=f"{key_prefix}_btn"):
        urls = [u.strip() for u in urls_text.split("\n") if u.strip()]
        progress = st.progress(0)

        for i, url in enumerate(urls):
            try:
                if mode == "Robust (gdown)" and "drive.google.com" in url:
                    path, size_mb = download_file_gdown(url)
                    st.write(f"📦 Downloaded (gdown): {size_mb:.2f} MB")

                    st.session_state[f"{key_prefix}_files"].append(path)

                else:
                    file_obj = download_file(url)

                    ext = file_obj.name.split(".")[-1].lower()
                    if ext not in ["sgy", "segy"]:
                        st.warning(f"Unsupported format: {file_obj.name}")
                        continue

                    st.session_state[f"{key_prefix}_files"].append(file_obj)

            except Exception as e:
                st.warning(f"Failed: {url}\n{e}")

            progress.progress((i + 1) / len(urls))

        st.success(f"{len(st.session_state[f'{key_prefix}_files'])} file(s) ready")

    # Return list of files if any
    return st.session_state[f"{key_prefix}_files"] if st.session_state[f"{key_prefix}_files"] else None
    
    

# ================================
# ROBUST
# ================================
def get_gdrive_filename(file_id):
    """Ambil nama file dari Google Drive metadata"""
    url = f"https://drive.google.com/uc?id={file_id}"
    response = requests.get(url, stream=True)

    content_disp = response.headers.get("Content-Disposition")
    if content_disp:
        match = re.findall('filename="(.+)"', content_disp)
        if match:
            return match[0]

    return f"{file_id}.sgy"  # fallback

def download_file_gdown(url):
    file_id = extract_gdrive_file_id(url)
    if not file_id:
        raise ValueError("Invalid Google Drive URL")

    # ✅ ambil nama asli
    filename = get_gdrive_filename(file_id)

    # ✅ simpan dengan nama asli
    tmp_dir = tempfile.gettempdir()
    tmp_path = os.path.join(tmp_dir, filename)

    gdown.download(
        f"https://drive.google.com/uc?id={file_id}",
        tmp_path,
        quiet=False
    )

    size_mb = os.path.getsize(tmp_path) / (1024 * 1024)

    if size_mb < 1:
        raise ValueError("❌ File too small (download failed)")

    return tmp_path, size_mb