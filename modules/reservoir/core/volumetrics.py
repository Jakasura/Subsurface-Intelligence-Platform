def calculate_oiip(area, thickness, porosity, sw, ntg, bo):
    """
    OIIP in STB

    Formula:
    OIIP = 7758 * A * h * φ * NTG * (1 - Sw) / Bo
    """

    return 7758 * area * thickness * porosity * ntg * (1 - sw) / bo