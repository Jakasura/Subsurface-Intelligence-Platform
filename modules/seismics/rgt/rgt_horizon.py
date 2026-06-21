import numpy as np

from .rgt_helpers import (
    horizons_from_rgt,
    horizon_image
)


def extract_rgt_horizons(
    rgt_volume,
    n_horizons=100,
    sigma=1.0
):

    ux = rgt_volume.transpose(1, 2, 0)

    n3, n2, n1 = ux.shape

    hu = np.linspace(
        0,
        1,
        n_horizons
    )

    hzs = horizons_from_rgt(
        sig=sigma,
        hu=hu,
        ux=ux
    )

    rgt_mask = horizon_image(
        n1=n1,
        n2=n2,
        n3=n3,
        d=3,
        sig=0,
        x1=hzs
    )

    rgt_mask = (
        (rgt_mask > 0)
        .astype(np.float32)
        * ux
    )

    return hzs, rgt_mask