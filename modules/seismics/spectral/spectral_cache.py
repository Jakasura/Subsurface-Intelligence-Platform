import hashlib
import numpy as np


def build_cache_key(
    cube,
    config
):

    cube_hash = hashlib.md5(
        cube.tobytes()
    ).hexdigest()

    config_hash = hashlib.md5(
        str(config).encode()
    ).hexdigest()

    return cube_hash + config_hash



def load_cache(key):

    import streamlit as st

    return st.session_state.get(
        f"spectral_cache_{key}"
    )



def save_cache(
    key,
    value
):

    import streamlit as st

    st.session_state[
        f"spectral_cache_{key}"
    ] = value