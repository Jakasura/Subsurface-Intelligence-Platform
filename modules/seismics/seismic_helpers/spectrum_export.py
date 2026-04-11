import pandas as pd
import numpy as np
from io import BytesIO
import streamlit as st

# =====================================================
# EXPORT SINGLE SPECTRUM
# =====================================================
def export_spectrum_csv(freq, spec, label):
    """
    Export single frequency spectrum to CSV
    """

    df = pd.DataFrame({
        "frequency_hz": freq,
        "amplitude": spec,
        "source": label
    })

    buffer = BytesIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)

    st.download_button(
        label=f"⬇ Export Spectrum CSV ({label})",
        data=buffer,
        file_name=f"spectrum_{label.replace(' ', '_').lower()}.csv",
        mime="text/csv",
        key=f"export_spectrum_{label}"
    )


# =====================================================
# EXPORT OVERLAY SPECTRUM (FULL METRICS + DATA)
# =====================================================
def export_overlay_spectrum_csv(spectra):
    """
    Export overlay spectra including:
    - frequency
    - amplitude
    - peak
    - centroid
    - rms
    - bandwidth
    - vertical resolution
    """

    rows = []

    for s in spectra:

        name = s.get("name", "Unknown")

        peak = s.get("peak")
        centroid = s.get("centroid")
        rms = s.get("rms")
        bw_low = s.get("bw_low")
        bw_high = s.get("bw_high")
        resolution = s.get("resolution")

        freq = s.get("freq")
        spec = s.get("spec")

        # ------------------------------------------------
        # CASE 1: Spectrum has frequency-amplitude data
        # ------------------------------------------------
        if freq is not None and spec is not None:

            for f, a in zip(freq, spec):
                rows.append({
                    "Spectrum": name,
                    "Frequency (Hz)": f,
                    "Amplitude": a,
                    "Peak (Hz)": peak,
                    "Centroid (Hz)": centroid,
                    "RMS (Hz)": rms,
                    "BW Low (Hz)": bw_low,
                    "BW High (Hz)": bw_high,
                    "Vertical Resolution (m)": resolution
                })

        # ------------------------------------------------
        # CASE 2: Only metrics available (no freq array)
        # ------------------------------------------------
        else:
            rows.append({
                "Spectrum": name,
                "Frequency (Hz)": None,
                "Amplitude": None,
                "Peak (Hz)": peak,
                "Centroid (Hz)": centroid,
                "RMS (Hz)": rms,
                "BW Low (Hz)": bw_low,
                "BW High (Hz)": bw_high,
                "Vertical Resolution (m)": resolution
            })

    # Create DataFrame safely
    df = pd.DataFrame(rows)

    buffer = BytesIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)

    st.download_button(
        label="⬇ Export Overlay Spectrum CSV",
        data=buffer,
        file_name="spectrum_overlay_full.csv",
        mime="text/csv",
        key="export_overlay_spectrum"
    )


# =====================================================
# EXPORT OVERLAY SPECTRUM (FULL METRICS + DATA)
# =====================================================
def export_spectrum_xlsx(overlay_data, overlay_metrics):
    """
    overlay_data: list of dict
        [
            {
                "label": "Inline_1138",
                "freq": np.array,
                "spec": np.array
            },
            ...
        ]

    overlay_metrics: list of dict (summary metrics per source)
    """

    buffer = BytesIO()

    # ============================================
    # SHEET 1 → FULL SPECTRUM
    # ============================================
    full_spectrum_list = []

    for item in overlay_data:
        df_temp = pd.DataFrame({
            "frequency_hz": item["freq"],
            "amplitude": item["spec"],
            "source": item["label"]
        })

        full_spectrum_list.append(df_temp)

    if len(full_spectrum_list) > 0:
        df_full_spectrum = pd.concat(full_spectrum_list, ignore_index=True)
    else:
        df_full_spectrum = pd.DataFrame(
            columns=["frequency_hz", "amplitude", "source"]
        )

    # ============================================
    # SHEET 2 → SUMMARY METRICS
    # ============================================
    df_metrics = pd.DataFrame(overlay_metrics)

    # ============================================
    # WRITE XLSX
    # ============================================
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_full_spectrum.to_excel(
            writer,
            sheet_name="Full_Spectrum",
            index=False
        )

        df_metrics.to_excel(
            writer,
            sheet_name="Spectrum_Metrics",
            index=False
        )

    buffer.seek(0)

    st.download_button(
        label="⬇ Export Overlay Spectrum (XLSX)",
        data=buffer,
        file_name="Overlay_Spectrum.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="export_spectrum_xlsx"
    )


# =====================================================
# EXPORT 2D SPECTRUM (FULL METRICS + DATA)
# =====================================================
def export_2d_spectrum_xlsx(
    overlay_data,
    overlay_metrics,
    suffix="2D"
):
    """
    overlay_data: list of dict
        [
            {
                "label": "Inline_1138",
                "freq": np.array,
                "spec": np.array
            },
            ...
        ]

    overlay_metrics: list of dict (summary metrics per source)

    suffix: string
        e.g. "Inline_1100" or "Crossline_450"
    """

    buffer = BytesIO()

    # ============================================
    # SHEET 1 → FULL SPECTRUM
    # ============================================
    full_spectrum_list = []

    for item in overlay_data:
        if len(item["freq"]) == len(item["spec"]):
            df_temp = pd.DataFrame({
                "frequency_hz": item["freq"],
                "amplitude": item["spec"],
                "source": item["label"]
            })
            full_spectrum_list.append(df_temp)

    if full_spectrum_list:
        df_full_spectrum = pd.concat(full_spectrum_list, ignore_index=True)
    else:
        df_full_spectrum = pd.DataFrame(
            columns=["frequency_hz", "amplitude", "source"]
        )

    # ============================================
    # SHEET 2 → SUMMARY METRICS
    # ============================================
    if overlay_metrics:
        df_metrics = pd.DataFrame(overlay_metrics)
    else:
        df_metrics = pd.DataFrame()

    # ============================================
    # WRITE XLSX
    # ============================================
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:

        df_full_spectrum.to_excel(
            writer,
            sheet_name="Full_Spectrum",
            index=False
        )

        df_metrics.to_excel(
            writer,
            sheet_name="Spectrum_Metrics",
            index=False
        )

    buffer.seek(0)

    # ============================================
    # DOWNLOAD BUTTON
    # ============================================
    filename = f"Spectrum_{suffix}.xlsx"

    st.download_button(
        label=f"⬇ Export Spectrum ({suffix})",
        data=buffer,
        file_name=filename,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=f"export_spectrum_{suffix}"
    )
