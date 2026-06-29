import numpy as np
import streamlit as st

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

@st.cache_data(show_spinner=False)  
def cached_extract_horizons(_rgt_bytes, rgt_shape, n_horizons, sigma):
    rgt = np.frombuffer(_rgt_bytes, dtype=np.float32).reshape(rgt_shape)
    return extract_rgt_horizons(rgt, n_horizons, sigma)