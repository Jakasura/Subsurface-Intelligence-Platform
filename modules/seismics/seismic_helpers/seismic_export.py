import numpy as np
import streamlit as st
import segyio
from io import BytesIO
import os
import tempfile

# =====================================================
# EXPORT SEISMIC SLICE (2D) AS SEGY
# =====================================================
def export_slice(attr, slice_type=None, slice_label=None, slice_index=None):
    """
    Export 2D seismic slice as SEGY
    attr: 2D or 3D numpy array
    slice_type: "Inline", "Crossline", "Time"
    slice_label: slice number / label
    slice_index: index of slice
    """
    # Ambil 2D slice jika 3D
    if attr.ndim == 3:
        if slice_type == "Inline":
            data2d = attr[slice_index, :, :]  # (crossline, time)
        elif slice_type == "Crossline":
            data2d = attr[:, slice_index, :]  # (inline, time)
        elif slice_type == "Time":
            data2d = attr[:, :, slice_index]  # (inline, crossline)
        else:
            raise ValueError("slice_type harus 'Inline', 'Crossline', atau 'Time'")
    elif attr.ndim == 2:
        data2d = attr
    else:
        raise ValueError(f"attr harus 2D atau 3D, sekarang ndim={attr.ndim}")

    # =============================
    # Buat SEGY in-memory
    # =============================
    n_traces, n_samples = data2d.shape

    # Buat buffer
    buffer = BytesIO()

    # Gunakan segyio untuk menulis
    spec = segyio.spec()
    spec.sorting = segyio.TraceSortingFormat.INLINE_SORTING
    spec.format = segyio.TraceFieldFormat.FLOAT_32
    spec.samples = np.arange(n_samples)
    spec.ilines = np.arange(n_traces)
    
    with segyio.create(buffer, spec) as f:
        for i in range(n_traces):
            f.trace[i] = data2d[i, :]

    buffer.seek(0)

    filename = f"Spectrum_{slice_type}_{slice_label}.sgy" if slice_type and slice_label is not None else "Spectrum_Attribute.sgy"

    st.download_button(
        label=f"⬇ Export Slice SEGY ({filename})",
        data=buffer,
        file_name=filename,
        mime="application/octet-stream",
        key=f"export_slice_{filename}"
    )

# =====================================================
# EXPORT SEISMIC VOLUME (3D) AS SEGY
# =====================================================
import os
import tempfile
import segyio
import numpy as np
import streamlit as st

def export_volume_sgy(attr, filename):

    il, xl, t = attr.shape

    if not filename.endswith(".sgy"):
        filename += ".sgy"

    temp_dir = tempfile.gettempdir()
    temp_path = os.path.join(temp_dir, filename)

    spec = segyio.spec()
    spec.sorting = segyio.TraceSortingFormat.INLINE_SORTING
    spec.format = 5
    spec.samples = np.arange(t)
    spec.ilines = np.arange(il)
    spec.xlines = np.arange(xl)

    with segyio.create(temp_path, spec) as f:

        trace_idx = 0

        for i in range(il):
            for j in range(xl):

                f.trace[trace_idx] = attr[i, j, :]
                trace_idx += 1


    return temp_path


def export_slice_segy(attr, slice_type="Inline", slice_index=0):
    il, xl, t = attr.shape

    if slice_type == "Inline":
        data2d = attr[slice_index, :, :]  # shape (xl, t)
        n_traces, n_samples = data2d.shape
        i_idx = np.full(n_traces, slice_index)   # semua trace inline sama
        j_idx = np.arange(n_traces)              # crossline unik
        sorting = segyio.TraceSortingFormat.INLINE_SORTING
    elif slice_type == "Crossline":
        data2d = attr[:, slice_index, :]  # shape (il, t)
        n_traces, n_samples = data2d.shape
        i_idx = np.arange(n_traces)                # inline unik
        j_idx = np.full(n_traces, slice_index)     # semua trace crossline sama
        sorting = segyio.TraceSortingFormat.CROSSLINE_SORTING
    else:
        raise ValueError("slice_type must be Inline or Crossline")

    spec = segyio.spec()
    spec.format = 5  # float32
    spec.samples = np.arange(n_samples)
    spec.ilines = i_idx
    spec.xlines = j_idx
    spec.sorting = sorting

    temp_path = os.path.join(tempfile.gettempdir(), f"Slice_{slice_type}_{slice_index}.sgy")

    with segyio.create(temp_path, spec) as sgy:
        for trace_idx in range(n_traces):
            sgy.trace[trace_idx] = data2d[trace_idx, :]

    with open(temp_path, "rb") as f:
        st.download_button(
            label=f"⬇ Export {slice_type} Slice SEGY",
            data=f,
            file_name=f"Slice_{slice_type}_{slice_index}.sgy",
            mime="application/octet-stream",
            key=f"export_sgy_{slice_type}_{slice_index}"
        )



def export_time_slice(attr, time_index=0, file_format="npy"):
    """
    Export Time slice (2D array) as .npy or .csv
    attr: 3D numpy array (inline, crossline, time)
    """
    time_slice = attr[:, :, time_index]  # shape (il, xl)
    temp_dir = tempfile.gettempdir()
    filename = f"TimeSlice_{time_index}.{file_format}"

    temp_path = os.path.join(temp_dir, filename)

    if file_format == "npy":
        np.save(temp_path, time_slice)
    elif file_format == "csv":
        np.savetxt(temp_path, time_slice, delimiter=",")
    else:
        raise ValueError("file_format must be 'npy' or 'csv'")

    with open(temp_path, "rb") as f:
        st.download_button(
            label=f"⬇ Export Time Slice ({file_format})",
            data=f,
            file_name=filename,
            mime="application/octet-stream",
            key=f"export_time_slice_{time_index}"
        )


import streamlit as st
import numpy as np
import os

# ===============================
# 2D SLICE EXPORT FUNCTION
# ===============================
def export_2d_slice(attr, slice_type="Inline", slice_index=0, file_format="npy"):
    """
    Export 2D slice (Inline, Crossline, Time) from 3D cube or 2D array.
    attr: 2D or 3D numpy array
    slice_type: "Inline", "Crossline", "Time"
    file_format: "npy" or "csv"
    """
    # Pastikan data 2D atau 3D
    if attr.ndim == 2:
        data2d = attr
    elif attr.ndim == 3:
        il, xl, t = attr.shape
        if slice_type == "Inline":
            slice_index = min(slice_index, il - 1)
            data2d = attr[slice_index, :, :]
        elif slice_type == "Crossline":
            slice_index = min(slice_index, xl - 1)
            data2d = attr[:, slice_index, :]
        elif slice_type == "Time":
            slice_index = min(slice_index, t - 1)
            data2d = attr[:, :, slice_index]
        else:
            raise ValueError("slice_type must be Inline, Crossline, or Time")
    else:
        raise ValueError("attr must be 2D or 3D numpy array")

    # Generate temporary filename
    filename = f"Slice_{slice_type}_{slice_index}.{file_format}"
    temp_path = os.path.join(os.getcwd(), filename)

    # Save file
    if file_format == "npy":
        np.save(temp_path, data2d)
    elif file_format == "csv":
        np.savetxt(temp_path, data2d, delimiter=",")
    else:
        raise ValueError("file_format must be 'npy' or 'csv'")

    # Streamlit download button
    with open(temp_path, "rb") as f:
        st.download_button(
            label=f"⬇ Export {slice_type} Slice ({file_format.upper()})",
            data=f,
            file_name=filename,
            mime="application/octet-stream",
            key=f"export_{slice_type}_{slice_index}"
        )

    # Optional: hapus file sementara setelah download (jika mau)
    # os.remove(temp_path)
