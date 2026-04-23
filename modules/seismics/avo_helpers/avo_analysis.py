import numpy as np


# =====================================================
# GATHER EXTRACTION
# =====================================================

def extract_avo_gather(
    cube,
    il_idx,
    xl_idx,
    mode="pseudo",
    axis="crossline"
):
    """
    Extract AVO gather

    Parameters
    ----------
    cube : ndarray

        pseudo mode : (il, xl, t)

        real mode   : (angle, il, xl, t)

    mode : str

        pseudo → simulate from stack

        real   → real angle gather

    axis : str

        crossline or inline

    Returns
    -------

    gather : ndarray (offset/angle, time)

    """

    if mode == "real":

        gather = cube[:, il_idx, xl_idx, :]


    else:

        if axis == "crossline":

            gather = cube[il_idx, :, :]

        else:

            gather = cube[:, xl_idx, :]


    return np.asarray(gather)



# =====================================================
# WINDOW AMPLITUDE EXTRACTION
# =====================================================

def extract_amplitude_window(

    gather,
    t_idx,
    window=5,
    method="mean"

):

    n_offset, n_time = gather.shape


    amps = np.zeros(n_offset)


    t0 = max(t_idx - window, 0)

    t1 = min(t_idx + window, n_time)


    for i in range(n_offset):

        trace = gather[i, t0:t1]


        if method == "rms":

            amps[i] = np.sqrt(np.mean(trace ** 2))


        elif method == "max":

            amps[i] = np.max(np.abs(trace))


        else:

            amps[i] = np.mean(trace)


    return amps



# =====================================================
# INTERCEPT GRADIENT
# =====================================================

def compute_intercept_gradient(

    amplitudes,
    angles

):

    """
    Shuey 2-term fit

    Returns

    -------

    A, B

    """

    angles = np.deg2rad(angles)

    x = np.sin(angles) ** 2


    G = np.vstack([

        np.ones_like(x),
        x

    ]).T


    m, _, _, _ = np.linalg.lstsq(G, amplitudes, rcond=None)


    A = m[0]

    B = m[1]


    return A, B



# =====================================================
# FULL AVO ANALYSIS
# =====================================================

def avo_analysis(

    gather,
    angles,
    t_idx,
    window=5,
    method="mean"

):

    """
    Full AVO workflow

    Returns
    -------

    dict

    """

    amplitudes = extract_amplitude_window(

        gather,
        t_idx,
        window,
        method

    )


    A, B = compute_intercept_gradient(

        amplitudes,
        angles

    )


    return {

        "amplitudes": amplitudes,

        "angles": angles,

        "intercept": A,

        "gradient": B

    }



# =====================================================
# LEGACY SUPPORT
# =====================================================

def compute_avo_curve(

    gather,
    t_idx,
    window=5,
    method="mean"

):

    amps = extract_amplitude_window(

        gather,
        t_idx,
        window,
        method

    )


    offsets = np.arange(len(amps))


    return offsets, amps
