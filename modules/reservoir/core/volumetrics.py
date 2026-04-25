def calculate_oiip(area, thickness, porosity, sw, ntg, bo):

    if bo is None or bo == 0:
        return 0

    return 7758 * area * thickness * porosity * ntg * (1 - sw) / bo

def calculate_giip(area, thickness, porosity, sw, ntg, bg):
    """
    Gas in place
    """
    return 43560 * area * thickness * porosity * ntg * (1 - sw) / bg