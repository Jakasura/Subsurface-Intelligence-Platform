import numpy as np


def zoeppritz_rpp(vp1, vs1, rho1,
                  vp2, vs2, rho2,
                  theta):

    theta = np.deg2rad(theta)

    dvp = (vp2-vp1)/(vp2+vp1)

    drho = (rho2-rho1)/(rho2+rho1)

    r = dvp + drho

    return r
