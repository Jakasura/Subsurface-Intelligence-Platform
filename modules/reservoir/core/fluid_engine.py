from modules.reservoir.core.volumetrics import calculate_oiip, calculate_giip
from modules.reservoir.core.fluid import standing_bo


# =========================
# OIL ONLY
# =========================
def oil_model(r):
    return calculate_oiip(
        r["area"],
        r["thickness"],
        r["porosity"],
        r["sw"],
        r["ntg"],
        r["bo"]
    )


# =========================
# GAS ONLY
# =========================
def gas_model(r):
    return calculate_giip(
        r["area"],
        r["thickness"],
        r["porosity"],
        r["sw"],
        r["ntg"],
        r["bg"]
    )


# =========================
# GAS + OIL
# =========================
def gas_oil_model(r):

    oil = oil_model(r)
    gas = gas_model(r)

    return {
        "oil": oil,
        "gas": gas,
        "total": oil + gas
    }