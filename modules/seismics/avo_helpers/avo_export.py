# utils/avo_export.py

import numpy as np
import pandas as pd
import streamlit as st
from io import BytesIO


# =====================================================
# EXPORT AVO ATTRIBUTES TO CSV
# =====================================================

def export_avo_csv(
    A,
    B,
    C=None,
    avo_class=None,
    label="AVO"
):
    """
    Export AVO attributes to CSV

    Parameters
    ----------
    A, B, C : np.ndarray (1D or flattened)
        Intercept, Gradient, Curvature
    avo_class : np.ndarray or None
        AVO class index (0–4)
    """

    data = {
        "Intercept_A": A.flatten(),
        "Gradient_B": B.flatten()
    }

    if C is not None:
        data["Curvature_C"] = C.flatten()

    if avo_class is not None:
        data["AVO_Class"] = avo_class.flatten()

    df = pd.DataFrame(data)

    buffer = BytesIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)

    st.download_button(
        label=f"⬇ Export {label} CSV",
        data=buffer,
        file_name=f"{label.lower()}_avo_attributes.csv",
        mime="text/csv",
        key=f"export_{label}_csv"
    )


# =====================================================
# EXPORT AVO ATTRIBUTE VOLUME (3D)
# =====================================================

def export_avo_volume(volume, name="avo_attribute"):
    """
    Export AVO volume as NumPy (.npy)

    Parameters
    ----------
    volume : np.ndarray (3D)
        AVO attribute volume
    """

    buffer = BytesIO()
    np.save(buffer, volume)
    buffer.seek(0)

    st.download_button(
        label=f"⬇ Export {name} Volume (.npy)",
        data=buffer,
        file_name=f"{name}.npy",
        mime="application/octet-stream",
        key=f"export_{name}_volume"
    )
