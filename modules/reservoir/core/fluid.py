def api_to_sg(api):
    return 141.5 / (api + 131.5)


def standing_bo(rs, gamma_g, api, temp):
    """
    Simplified Standing correlation
    """
    return 0.9759 + 0.00012 * (rs * (gamma_g / api) ** 0.5 + 1.25 * temp) ** 1.2