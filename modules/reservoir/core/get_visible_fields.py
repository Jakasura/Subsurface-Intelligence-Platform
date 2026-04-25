def get_visible_fields(fluid_system):

    base = ["area","thickness","porosity","sw","ntg"]

    oil = ["api","rs","bo"]
    gas = ["bg","z"]

    if fluid_system == "oil":
        return base + oil

    if fluid_system == "gas":
        return base + gas

    if fluid_system == "gas_oil":
        return base + oil + gas