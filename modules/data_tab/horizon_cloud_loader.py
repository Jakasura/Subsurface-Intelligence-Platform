import io
import re
import requests
import streamlit as st


# ==========================================
# Google Drive Helper
# ==========================================
def extract_gdrive_file_id(url):
    patterns = [
        r"/file/d/([a-zA-Z0-9_-]+)",
        r"id=([a-zA-Z0-9_-]+)"
    ]

    for p in patterns:
        m = re.search(p,url)
        if m:
            return m.group(1)
    return None



def convert_gdrive_url(url):
    file_id = extract_gdrive_file_id(url)
    if not file_id:
        raise ValueError(
            "Invalid Google Drive URL"
        )
    return (
        "https://drive.google.com/"
        f"uc?export=download&id={file_id}"
    )



def download_file(url):
    if "drive.google.com" in url:
        url = convert_gdrive_url(url)

    r = requests.get(url)
    if r.status_code != 200:
        raise ValueError(
            f"Download failed {r.status_code}"
        )

    content_disposition = r.headers.get(
        "Content-Disposition",
        ""
    )

    m = re.search(
        r'filename="?([^"]+)"?',
        content_disposition
    )

    if m:
        filename = m.group(1)

    else:
        filename = (extract_gdrive_file_id(url) or "cloud_file")

    file_obj = io.BytesIO(r.content)
    file_obj.name = filename
    return file_obj

# ==========================================
# Horizon Cloud Loader
# ==========================================
def render_cloud_horizon_uploader(key_prefix="horizon_cloud"):
    st.markdown("### ☁️ Upload Horizon From Cloud")

    st.info(
        "⚠️ Please make sure the Google Drive link is **shared as 'Anyone with the link can view'**. "
        "Restricted links will not work."
    )

    urls = st.text_area(
        "Paste Horizon File Link(s) - one per line",
        key=f"{key_prefix}_url"
    )

    if f"{key_prefix}_files" not in st.session_state:
        st.session_state[f"{key_prefix}_files"] = []

    col1, col2 = st.columns(2)
    with col1:
        download_clicked = st.button(
            "Download Horizon",
            key=f"{key_prefix}_btn",
            use_container_width=True
        )

    with col2:
        if st.button(
            "Clear Downloads",
            key=f"{key_prefix}_clear",
            use_container_width=True
        ):

            st.session_state[f"{key_prefix}_files"] = []
            st.rerun()

    if download_clicked:
        st.session_state[f"{key_prefix}_files"] = []

        links = [
            x.strip()
            for x in urls.split("\n")
            if x.strip()
        ]

        for url in links:
            try:
                file_obj = download_file(url)
                existing_names = [
                    getattr(f, "name", "")
                    for f in st.session_state[
                        f"{key_prefix}_files"
                    ]
                ]

                if file_obj.name not in existing_names:
                    st.session_state[
                        f"{key_prefix}_files"
                    ].append(
                        file_obj
                    )

                st.success(f"Loaded {file_obj.name}")

            except Exception as e:
                st.error(str(e))

    st.caption(
        f"Downloaded files: "
        f"{len(st.session_state[f'{key_prefix}_files'])}"
    )

    return (
        st.session_state[
            f"{key_prefix}_files"
        ]
        if st.session_state[f"{key_prefix}_files"]
        else None
    )