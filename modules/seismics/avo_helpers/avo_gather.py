# utils/avo_gather.py

import numpy as np


# =====================================================
# MODE 1 — REAL GATHER (PRESTACK)
# =====================================================

def extract_real_gather(
    prestack_cube,
    inline_idx,
    crossline_idx
):
    """
    prestack cube shape:
    (n_il, n_xl, n_angle, n_time)
    """

    gather = prestack_cube[
        inline_idx,
        crossline_idx,
        :, :
    ]

    return gather


# =====================================================
# MODE 2 — SHUEY SYNTHETIC GATHER
# =====================================================

def shuey_reflectivity(
    vp,
    vs,
    rho,
    angles_deg
):

    angles = np.radians(angles_deg)

    vp1 = vp[:-1]
    vp2 = vp[1:]

    vs1 = vs[:-1]
    vs2 = vs[1:]

    rho1 = rho[:-1]
    rho2 = rho[1:]

    dvp = vp2 - vp1
    dvs = vs2 - vs1
    drho = rho2 - rho1

    vp_avg = (vp1 + vp2)/2
    vs_avg = (vs1 + vs2)/2
    rho_avg = (rho1 + rho2)/2

    A = 0.5 * (
        dvp/vp_avg +
        drho/rho_avg
    )

    B = 0.5 * dvp/vp_avg \
        - 2*(vs_avg**2/vp_avg**2)*(
        drho/rho_avg +
        2*dvs/vs_avg
    )

    C = 0.5 * dvp/vp_avg

    refl = []

    for theta in angles:

        r = (
            A +
            B*np.sin(theta)**2 +
            C*(np.tan(theta)**2 -
               np.sin(theta)**2)
        )

        refl.append(r)

    return np.array(refl)


def synthetic_avo_gather(
    vp,
    vs,
    rho,
    wavelet,
    angles
):

    refl = shuey_reflectivity(
        vp,
        vs,
        rho,
        angles
    )

    gather = []

    for r in refl:

        synthetic = np.convolve(
            r,
            wavelet,
            mode="same"
        )

        gather.append(synthetic)

    return np.array(gather)


# =====================================================
# MODE 3 — PSEUDO FROM POSTSTACK
# =====================================================

def extract_pseudo_gather(
    cube,
    inline_idx,
    crossline_idx,
    angles,
    offset_axis=0
):
    """
    offset_axis:
        0 = crossline direction
        1 = inline direction
    """

    if cube.ndim != 3:

        raise ValueError(
            "Poststack cube must be 3D"
        )

    # =================================
    # Crossline offset
    # =================================

    if offset_axis == 0:

        trace_stack = cube[
            inline_idx,
            :,
            :
        ]

    # =================================
    # Inline offset
    # =================================

    else:

        trace_stack = cube[
            :,
            crossline_idx,
            :
        ]


    gather = []

    n_offsets = trace_stack.shape[0]

    # generate angles if None

    if angles is None:

        angles = np.linspace(
            0,
            40,
            n_offsets
        )

    for i, ang in enumerate(angles):

        if i < n_offsets:

            trace = trace_stack[i]

        else:

            trace = trace_stack[-1]


        scale = 1 - 0.015 * ang

        gather.append(
            trace * scale
        )

    return np.array(gather), angles


# =====================================================
# MAIN API
# =====================================================

def extract_avo_gather(
    cube=None,
    prestack=None,
    vp=None,
    vs=None,
    rho=None,
    wavelet=None,
    inline_idx=None,
    crossline_idx=None,
    angles=None,
    offset_axis=0
):

    """
    UNIVERSAL AVO GATHER API

    Supports:

    ✔ prestack real gather
    ✔ synthetic gather
    ✔ pseudo gather (poststack)
    ✔ offset direction
    ✔ angles auto generation
    """

    # =========================================
    # MODE 1 — PRESTACK
    # =========================================

    if prestack is not None:

        gather = extract_real_gather(

            prestack,
            inline_idx,
            crossline_idx

        )

        if angles is None:

            n = gather.shape[0]

            angles = np.linspace(
                0,
                40,
                n
            )

        return gather, angles


    # =========================================
    # MODE 2 — SYNTHETIC
    # =========================================

    if vp is not None:

        if angles is None:

            raise ValueError(
                "angles required for synthetic gather"
            )

        gather = synthetic_avo_gather(

            vp,
            vs,
            rho,
            wavelet,
            angles

        )

        return gather, angles


    # =========================================
    # MODE 3 — POSTSTACK
    # =========================================

    if cube is not None:

        gather, angles = extract_pseudo_gather(

            cube,
            inline_idx,
            crossline_idx,
            angles,
            offset_axis

        )

        return gather, angles


    # =========================================

    raise ValueError(
        "No valid input provided"
    )
