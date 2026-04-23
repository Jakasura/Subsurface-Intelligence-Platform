import numpy as np


def shuey_2term(gather, angles):

    theta = np.deg2rad(angles)

    s2 = np.sin(theta)**2

    G = np.vstack([
        np.ones_like(s2),
        s2
    ]).T

    A, B = invert(G, gather)

    return A, B



def shuey_3term(gather, angles):

    theta = np.deg2rad(angles)

    s2 = np.sin(theta)**2
    tan2 = np.tan(theta)**2

    G = np.vstack([
        np.ones_like(s2),
        s2,
        tan2 - s2
    ]).T

    A, B, C = invert(G, gather)

    return A, B, C



def invert(G, gather):

    n_time = gather.shape[1]

    result = np.zeros((G.shape[1], n_time))

    for i in range(n_time):

        d = gather[:, i]

        m, *_ = np.linalg.lstsq(G, d, rcond=None)

        result[:, i] = m

    return result
