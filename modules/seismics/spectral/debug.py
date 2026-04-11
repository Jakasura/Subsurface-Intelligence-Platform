def debug_volume_geometry(cube, header, name="DEBUG"):
    import streamlit as st
    import numpy as np

    st.subheader(f"🧪 {name} Geometry Debug")

    n_il, n_xl, n_t = cube.shape

    inlines = np.asarray(header.get("inlines", []))
    xlines  = np.asarray(header.get("crosslines", []))
    times   = np.asarray(header.get("times", []))

    col1, col2 = st.columns(2)

    with col1:
        st.write("### 📦 Cube Shape")
        st.write("IL, XL, T:", cube.shape)

        st.write("### 📏 Axis Length")
        st.write("Inline len:", len(inlines))
        st.write("Crossline len:", len(xlines))
        st.write("Time len:", len(times))

    with col2:
        st.write("### 🔢 Axis Range")
        if len(inlines): st.write("Inline:", inlines.min(), "→", inlines.max())
        if len(xlines):  st.write("Crossline:", xlines.min(), "→", xlines.max())
        if len(times):   st.write("Time:", times.min(), "→", times.max())

    # Additional section under Axis Range
    st.write("### 📐 Axis Spacing Check")

    def check_spacing(arr, name):
        if len(arr) > 1:
            diff = np.diff(arr)
            if np.allclose(diff, diff[0]):
                st.write(f"{name} spacing:", diff[0])
            else:
                st.warning(f"{name} spacing is not uniform")

    if len(inlines): check_spacing(inlines, "Inline")
    if len(xlines): check_spacing(xlines, "Crossline")
    if len(times): check_spacing(times, "Time")

    # =====================================================
    # CRITICAL CHECK
    # =====================================================
    st.write("### ⚠️ Consistency Check")

    ok_il = (n_il == len(inlines))
    ok_xl = (n_xl == len(xlines))
    ok_t  = (n_t  == len(times))

    st.write("Inline match:", ok_il)
    st.write("Crossline match:", ok_xl)
    st.write("Time match:", ok_t)

    if not (ok_il and ok_xl and ok_t):
        st.error("❌ GEOMETRY MISMATCH DETECTED")

    # =====================================================
    # TRACE IDENTITY CHECK
    # =====================================================
    st.write("### 🔬 Trace Identity Check")

    try:
        t0 = cube[0, 0, :5]
        t1 = cube[-1, -1, :5]

        st.write("Trace[0,0][:5]:", t0)
        st.write("Trace[-1,-1][:5]:", t1)
    except:
        st.warning("Trace check failed")


def debug_orientation(img, x_axis, y_axis):
    import streamlit as st

    st.write("### 🧭 Orientation Debug")

    expected_shape = (len(y_axis), len(x_axis))

    st.write("IMG shape:", img.shape)
    st.write("Expected:", expected_shape)

    if img.shape == expected_shape:
        st.success("✅ Orientation OK")
    elif img.T.shape == expected_shape:
        st.warning("⚠️ TRANSPOSE MAY BE REQUIRED (img.T)")
    else:
        st.error("❌ ORIENTATION DOES NOT MATCH AT ALL")

    # Extra insight
    st.caption("Axis info:")
    st.write("X axis len:", len(x_axis))
    st.write("Y axis len:", len(y_axis))


def debug_time_axis(times, dt=None):
    import streamlit as st
    import numpy as np

    st.write("### ⏱️ Time Debug")

    st.write("Min:", times.min())
    st.write("Max:", times.max())
    st.write("Length:", len(times))

    if dt:
        expected_max = (len(times) - 1) * dt
        st.write("Expected max (from dt):", expected_max)

        if abs(times.max() - expected_max) > 1e-3:
            st.error("❌ TIME SCALE MISMATCH (dt is inconsistent)")