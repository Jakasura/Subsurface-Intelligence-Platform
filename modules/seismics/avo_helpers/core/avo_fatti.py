import numpy as np


def fatti(vp, vs, rho):

    ai = vp*rho

    si = vs*rho


    dai = np.diff(ai)/ai[:-1]
    dsi = np.diff(si)/si[:-1]
    drho = np.diff(rho)/rho[:-1]


    dai = np.insert(dai,0,0)
    dsi = np.insert(dsi,0,0)
    drho = np.insert(drho,0,0)


    return dai, dsi, drho
