"""
Seismic Attribute Engine
Integrated with seistool / CompleTrace / DipAzm / EdgeDetection
Designed for Streamlit dashboard usage
"""

import numpy as np

# External seismic attribute libraries
from utils.seistool import sliceCube
from .attribute_core.Complex_Trace import ComplexTraceAttributes
from .attribute_core.DipAzm import DipAzm
from .attribute_core.EdgeDetection import EdgeDetection
from .attribute_core.Frequency import Frequency
from .attribute_core.SignalProcess import SignalProcess

# =====================================================
# DASK / ARRAY PREPARATION
# =====================================================
def make_dask(darray, output, attribute_class, kernel=None):

    if attribute_class == 'Amplitude':

        x = SignalProcess(auto_compute=False)

    elif attribute_class == 'Complex Trace':

        x = ComplexTraceAttributes()

    elif attribute_class == 'Dip Azimuth':

        import dask.array as da

        x = DipAzm()

        if not isinstance(darray, da.Array):

            darray, _ = x.create_array(darray, kernel)


    elif attribute_class == 'Edge Detection':
        x = EdgeDetection()
        darray, _ = x.create_array(
            darray,
            kernel=kernel,
            preview=None
        )


    else:
        raise ValueError("Unsupported attribute class")

    if output == '2d':

        darray = darray.T

    return x, darray

# =====================================================
# HELPERS
# =====================================================
def restore_original_shape(result, original_shape):

    pad_il = original_shape[0] - result.shape[0]
    pad_xl = original_shape[1] - result.shape[1]
    pad_t  = original_shape[2] - result.shape[2]

    pad_width = [
        (pad_il//2, pad_il - pad_il//2),
        (pad_xl//2, pad_xl - pad_xl//2),
        (pad_t//2,  pad_t  - pad_t//2)
    ]

    result = np.pad(
        result,
        pad_width,
        mode="edge"   # penting supaya tidak create artifact
    )

    return result


# =====================================================
# ATTRIBUTE COMPUTATION
# =====================================================
def compute_attribute_core(x, darray, attribute_class, attribute_type,
                           kernel=None, sample_rate=4, dip_factor=10, **kwargs):

    # -------- AMPLITUDE --------
    if attribute_class == 'Amplitude':
        if attribute_type == 'First Derivative':
            return x.first_derivative(darray)
        if attribute_type == 'Second Derivative':
            return x.second_derivative(darray)
        if attribute_type == 'RMS Amplitude':
            return x.rms(darray)
        if attribute_type == 'Gradient Magnitude':
            return x.gradient_magnitude(darray)
        if attribute_type == 'Reflection Intensity':
            return x.reflection_intensity(darray)


    # -------- COMPLEX TRACE --------
    if attribute_class == 'Complex Trace':
        if attribute_type == 'Envelope':
            return ComplexTraceAttributes.envelope(x, darray)
        if attribute_type == 'Instantaneous Phase':
            return ComplexTraceAttributes.instantaneous_phase(x, darray)
        if attribute_type == 'Cosine Instantaneous Phase':
            return ComplexTraceAttributes.cosine_instantaneous_phase(x, darray)
        if attribute_type == 'Relative Amplitude Change':
            return ComplexTraceAttributes.relative_amplitude_change(x, darray)
        if attribute_type == 'Amplitude Acceleration':
            return ComplexTraceAttributes.amplitude_acceleration(x, darray)
        if attribute_type == 'Instantaneous Frequency':
            return ComplexTraceAttributes.instantaneous_frequency(x, darray, sample_rate)
        if attribute_type == 'Instantaneous Bandwidth':
            return ComplexTraceAttributes.instantaneous_bandwidth(x, darray)
        if attribute_type == 'Dominant Frequency':
            return ComplexTraceAttributes.dominant_frequency(x, darray, sample_rate)
        if attribute_type == 'Sweetness':
            return ComplexTraceAttributes.sweetness(x, darray, sample_rate)
        if attribute_type == 'Quality Factor':
            return ComplexTraceAttributes.quality_factor(x, darray, sample_rate)
        if attribute_type == 'Response Phase':
            return ComplexTraceAttributes.response_phase(x, darray)
        if attribute_type == 'Response Frequency':
            return ComplexTraceAttributes.response_frequency(x, darray, sample_rate)
        if attribute_type == 'Response Amplitude':
            return ComplexTraceAttributes.response_amplitude(x, darray)
        if attribute_type == 'Apparent Polarity':
            return ComplexTraceAttributes.apparent_polarity(x, darray)

    # -------- DIP / AZIMUTH --------
    if attribute_class == 'Dip Azimuth':
        if attribute_type == 'Gradient Dip':
            il_dip, xl_dip = x.gradient_dips(darray, dip_factor, kernel)
            return np.sqrt(il_dip**2 + xl_dip**2)
        if attribute_type == 'GST 3D Dip':
            return x.gst_3D_dip(darray, dip_factor, kernel)
        if attribute_type == 'GST 3D Azimuth':
            return x.gst_3D_azm(darray, dip_factor, kernel)


    # -------- EDGE DETECTION --------
    if attribute_class == 'Edge Detection':
        if attribute_type == 'Semblance':
            return EdgeDetection.semblance(x, darray, kernel=(3,3,9))
        if attribute_type == 'Chaos':
            return EdgeDetection.chaos(x, darray, kernel=(3,3,9))
        if attribute_type == 'Curvature':
            dip = DipAzm()
            il, xl = dip.gradient_dips(darray, dip_factor, kernel=(3,3,3))
            return EdgeDetection.volume_curvature(x, il, xl, dip_factor, kernel=(3,3,3))

    raise ValueError("Unsupported attribute type")




# =====================================================
# PUBLIC API FOR DASHBOARD
# =====================================================
def compute_attribute(
    cube,
    attribute_class,
    attribute_type,

    # geometry
    output='3d',
    slice_type=None,
    slice_index=None,

    # core parameters
    kernel=(3,3,9),
    sample_rate=4,
    dip_factor=10,

    smoothing_size=3,
    window_length=9,
    freq_band=None,

    # spectral options
    spectral_whitening=False,
    frequency_smoothing=False,
    bandwidth_weighting=False,

    # coherence options
    trace_distance_weighting=False,
    semblance_power=1,
    structure_tensor_smoothing=False,

    # curvature options
    curvature_smoothing_radius=3,
    dip_prefilter=False
):
    """
    Compute seismic attribute on 3D cube

    cube shape:
        (n_inline, n_crossline, n_time)

    output:
        '3d' or '2d'

    Supports:
        Auto mode  -> use defaults
        Advanced   -> pass tuning parameters

    return:
        dict:
            data
            shape
            min
            max
            mean
    """

    import numpy as np
    import dask.array as da

    cube = np.asarray(cube)
    n_il, n_xl, n_t = cube.shape

    # =====================================
    # PREPARE INPUT
    # =====================================
    if output == '3d':
        darray = cube
        expected_shape = cube.shape

    elif output == '2d':

        if slice_type == 'Inline':
            darray = cube[slice_index, :, :]
            expected_shape = (n_xl, n_t)

        elif slice_type == 'Crossline':
            darray = cube[:, slice_index, :]
            expected_shape = (n_il, n_t)

        elif slice_type == 'Time':
            darray = cube[:, :, slice_index]
            expected_shape = (n_il, n_xl)

        else:
            raise ValueError("Invalid slice type")

    else:
        raise ValueError("output must be '3d' or '2d'")

    # =====================================
    # MAKE DASK
    # =====================================
    x, darr = make_dask(
        darray,
        output,
        attribute_class,
        kernel
    )

    # =====================================
    # COMPUTE ATTRIBUTE
    # =====================================
    result = compute_attribute_core(
        x,
        darr,

        attribute_class,
        attribute_type,

        kernel=kernel,
        sample_rate=sample_rate,
        dip_factor=dip_factor,

        smoothing_size=smoothing_size,
        freq_band=freq_band,
        window_length=window_length,

        spectral_whitening=spectral_whitening,
        frequency_smoothing=frequency_smoothing,
        bandwidth_weighting=bandwidth_weighting,

        trace_distance_weighting=trace_distance_weighting,
        semblance_power=semblance_power,
        structure_tensor_smoothing=structure_tensor_smoothing,

        curvature_smoothing_radius=curvature_smoothing_radius,
        dip_prefilter=dip_prefilter
    )

    # =====================================
    # CONVERT TO NUMPY
    # =====================================
    if isinstance(result, da.Array):
        result = result.compute()

    result = np.asarray(result)

    # =====================================
    # FIX SHAPE
    # =====================================
    if output == '3d':
        result = result[:n_il, :n_xl, :n_t]

    else:
        result = result[
            :expected_shape[0],
            :expected_shape[1]
        ]

    # =====================================
    # RESTORE GEOMETRY
    # =====================================
    if output == "3d":

        if result.shape != (n_il, n_xl, n_t):
            result = restore_original_shape(
                result,
                (n_il, n_xl, n_t)
            )

    else:

        if result.shape != expected_shape:
            result = restore_original_shape(
                result,
                (*expected_shape, 1)
            )
            result = np.squeeze(result)

    # =====================================
    # FINAL CLEAN
    # =====================================
    result = np.squeeze(result)

    # =====================================
    # STATS
    # =====================================
    result_min = float(np.nanmin(result))
    result_max = float(np.nanmax(result))
    result_mean = float(np.nanmean(result))
    return {

        "data": result,

        "shape": result.shape,

        "min": result_min,
        "max": result_max,
        "mean": result_mean,

        "params": {

            "attribute_class": attribute_class,
            "attribute_type": attribute_type,

            "kernel": kernel,
            "sample_rate": sample_rate,
            "dip_factor": dip_factor,

            "smoothing_size": smoothing_size,
            "window_length": window_length,

            "spectral_whitening": spectral_whitening,
            "frequency_smoothing": frequency_smoothing,

            "trace_distance_weighting": trace_distance_weighting,
            "semblance_power": semblance_power,

            "structure_tensor_smoothing": structure_tensor_smoothing,

            "curvature_smoothing_radius": curvature_smoothing_radius,
            "dip_prefilter": dip_prefilter
        }
    }