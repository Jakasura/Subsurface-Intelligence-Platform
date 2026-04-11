import numpy as np

from .avo_all import (

    shuey_2term,
    shuey_3term,

    aki_richards,

    fatti,

    fluid_factor,

    zoeppritz_rpp

)


# =====================================================
# MAIN DASHBOARD WRAPPER
# =====================================================

def compute_avo_attributes(

    gather,

    angles,

    method="Shuey 3-term",

    vp=None,

    vs=None,

    rho=None

):

    """
    Universal AVO attribute interface

    Supports:

    Shuey
    Aki Richards
    Fatti
    Smith Gidlow
    Zoeppritz

    """


# ------------------------------
# SHUEY
# ------------------------------

    if method=="Shuey 2-term":

        A,B = shuey_2term(

            gather,
            angles

        )

        return A,B,None



    if method=="Shuey 3-term":

        A,B,C = shuey_3term(

            gather,
            angles

        )

        return A,B,C



# ------------------------------
# REQUIRE WELL LOGS
# ------------------------------

    if vp is None:

        raise ValueError(

            "vp, vs, rho required for this method"

        )


# ------------------------------
# AKI RICHARDS
# ------------------------------

    if method=="Aki-Richards":

        return aki_richards(

            vp,
            vs,
            rho

        )



# ------------------------------
# FATTI
# ------------------------------

    if method=="Fatti":

        return fatti(

            vp,
            vs,
            rho

        )



# ------------------------------
# SMITH GIDLOW
# ------------------------------

    if method=="Smith-Gidlow":

        FF = fluid_factor(

            vp,
            vs,
            rho

        )

        return FF,None,None



# ------------------------------
# ZOEPPRITZ
# ------------------------------

    if method=="Zoeppritz":

        return zoeppritz_rpp(

            vp,
            vs,
            rho

        )


    raise ValueError(method)
