import numpy as np


# =====================================================
# LABELS
# =====================================================

AVO_CLASS_LABELS = {

    0: "Unclassified",

    1: "Class I",

    2: "Class II",

    3: "Class III",

    4: "Class IV",

    5: "Class IIp"

}


# =====================================================
# FLUID FACTOR
# =====================================================

def compute_fluid_factor(

    A,
    B,
    k=0.5

):

    """
    Smith–Gidlow Fluid Factor

    FF = B - k*A
    """

    return B - k*A


# =====================================================
# RUTHERFORD WILLIAMS CLASSIFICATION
# =====================================================

def classify_rutherford_williams(

    A,
    B,
    a_thresh=None,
    b_thresh=None,
    mode="auto"

):

    A = np.asarray(A)

    B = np.asarray(B)


    n = len(A)

    class_map = np.zeros(n, dtype=int)


    # auto threshold

    if mode == "auto":

        a_thresh = np.std(A) * 0.25

        b_thresh = np.std(B) * 0.25


    for i in range(n):

        a = A[i]

        b = B[i]


        # Class I

        if a > a_thresh and b < -b_thresh:

            class_map[i] = 1


        # Class II

        elif abs(a) <= a_thresh and b < -b_thresh:

            class_map[i] = 2


        # Class III

        elif a < -a_thresh and b < -b_thresh:

            class_map[i] = 3


        # Class IV

        elif a < -a_thresh and b > b_thresh:

            class_map[i] = 4


        # Class IIp (positive gradient)

        elif abs(a) <= a_thresh and b > b_thresh:

            class_map[i] = 5


        else:

            class_map[i] = 0


    labels = [

        AVO_CLASS_LABELS[c]

        for c in class_map

    ]


    return class_map, labels


# =====================================================
# GAS SAND DETECTION
# =====================================================

def detect_gas_sand(

    A,
    B,
    fluid_factor=None,
    ff_thresh=None

):

    """
    Detect gas sand using:

    Class III
    Fluid Factor

    Returns boolean mask
    """

    A = np.asarray(A)

    B = np.asarray(B)


    if fluid_factor is None:

        fluid_factor = compute_fluid_factor(A, B)


    if ff_thresh is None:

        ff_thresh = np.std(fluid_factor) * 0.25


    gas_flag = fluid_factor < -ff_thresh


    return gas_flag


# =====================================================
# POLARITY
# =====================================================

def compute_polarity(A):

    polarity = np.zeros_like(A)

    polarity[A > 0] = 1

    polarity[A < 0] = -1

    return polarity
