import io, re, requests, streamlit as st
from io import BytesIO
# =============================
# URL helpers
# =============================
def extract_gdrive_file_id(url):
    patterns = [r"/file/d/([a-zA-Z0-9_-]+)", r"id=([a-zA-Z0-9_-]+)"]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None

def convert_gdrive_url(url):
    file_id = extract_gdrive_file_id(url)
    if not file_id:
        raise ValueError("Invalid Google Drive URL")
    return f"https://drive.google.com/uc?export=download&id={file_id}"

def download_file(url):
    if "drive.google.com" in url:
        url = convert_gdrive_url(url)
    response = requests.get(url, stream=True)
    if response.status_code != 200:
        raise ValueError(f"Download failed ({response.status_code})")
    filename = None
    content_disp = response.headers.get("Content-Disposition")
    if content_disp:
        match = re.findall('filename="(.+)"', content_disp)
        if match:
            filename = match[0]
    if not filename:
        filename = url.split("/")[-1]
    file_obj = io.BytesIO(response.content)
    file_obj.name = filename
    return file_obj

# =============================
# Cloud uploader (general & seismic/las/trajectory)
# =============================
def render_cloud_uploader(supported_formats=None, key_prefix="cloud", multi=True, title="Import from Cloud"):
    """General cloud uploader with Google Drive support and usage notes."""
    if supported_formats is None:
        supported_formats = ["csv", "xlsx", "las", "sgy", "segy", "trajectory"]

    st.markdown(f"### ☁️ {title}")
    st.info("⚠️ Make sure the Google Drive link is **Anyone with the link can view**. Restricted links will not work.")

    if "las" in supported_formats:
        st.info("ℹ️ LAS well data: only single file upload allowed.")
    if "trajectory" in supported_formats:
        st.info("ℹ️ Trajectory data: multi-file upload supported.")

    urls_text = st.text_area("Paste file link(s)", height=120, key=f"{key_prefix}_urls")
    if f"{key_prefix}_files" not in st.session_state:
        st.session_state[f"{key_prefix}_files"] = []

    if st.button("Download files", key=f"{key_prefix}_btn"):
        urls = [u.strip() for u in urls_text.split("\n") if u.strip()]
        if not multi and len(urls) > 1:
            st.warning("⚠️ Only single file allowed for this uploader.")
            return None
        progress = st.progress(0)
        for i, url in enumerate(urls):
            try:
                file_obj = download_file(url)
                ext = file_obj.name.split(".")[-1].lower()
                if ext not in supported_formats:
                    st.warning(f"Unsupported format: {file_obj.name}")
                    continue
                st.session_state[f"{key_prefix}_files"].append(file_obj)
            except Exception as e:
                st.warning(f"Failed: {url}\n{e}")
            progress.progress((i + 1) / len(urls))
        if st.session_state[f"{key_prefix}_files"]:
            st.success(f"{len(st.session_state[f'{key_prefix}_files'])} file(s) ready")

    return st.session_state[f"{key_prefix}_files"] if st.session_state[f"{key_prefix}_files"] else None

def download_google_sheet(url):
    """
    Download Google Spreadsheet as XLSX.
    """

    match = re.search(
        r"/spreadsheets/d/([a-zA-Z0-9-_]+)",
        url
    )

    if not match:
        raise ValueError(
            "Invalid Google Spreadsheet URL"
        )

    file_id = match.group(1)

    export_url = (
        f"https://docs.google.com/spreadsheets/d/"
        f"{file_id}/export?format=xlsx"
    )

    r = requests.get(export_url)

    if r.status_code != 200:
        raise ValueError(
            "Cannot access spreadsheet. "
            "Make sure sharing is set to "
            "'Anyone with the link'."
        )

    file_obj = BytesIO(r.content)

    file_obj.name = f"{file_id}.xlsx"

    return file_obj

def render_excel_cloud_uploader():
    st.markdown("### ☁️ Import Excel From Google Sheets")

    st.info(
        "Google Sheet harus diset "
        "'Anyone with the link can view'"
    )

    url = st.text_input(
        "Google Spreadsheet URL",
        key="excel_cloud_url"
    )

    if st.button(
        "Download Spreadsheet",
        key="excel_cloud_btn"
    ):

        try:

            file_obj = download_google_sheet(url)

            st.session_state[
                "excel_cloud_file"
            ] = file_obj

            st.success(
                "Spreadsheet downloaded"
            )

        except Exception as e:

            st.error(str(e))

    return st.session_state.get(
        "excel_cloud_file"
    )