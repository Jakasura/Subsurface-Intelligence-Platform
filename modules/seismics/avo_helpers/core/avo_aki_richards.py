#avo_aki_richards.py

import numpy as np


def aki_richards(vp, vs, rho):

    vp = np.asarray(vp)
    vs = np.asarray(vs)
    rho = np.asarray(rho)


    dvp = np.diff(vp) / vp[:-1]
    dvs = np.diff(vs) / vs[:-1]
    drho = np.diff(rho) / rho[:-1]


    dvp = np.insert(dvp,0,0)
    dvs = np.insert(dvs,0,0)
    drho = np.insert(drho,0,0)


    A = 0.5*(dvp + drho)

    B = dvp - 2*(vs/vp)**2*(drho + 2*dvs)

    C = 0.5*dvp


    return A,B,C
