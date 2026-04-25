from modules.reservoir.core.fluid_engine import (
    oil_model,
    gas_model,
    gas_oil_model
)


def route_by_fluid_type(fluid_system, r):
    """
    r = scenario dict (flattened or nested-safe)
    """

    if fluid_system == "oil":
        return {"oil": oil_model(r)}

    if fluid_system == "gas":
        return {"gas": gas_model(r)}

    if fluid_system == "gas_oil":
        return gas_oil_model(r)

    raise ValueError(f"Unknown fluid system: {fluid_system}")