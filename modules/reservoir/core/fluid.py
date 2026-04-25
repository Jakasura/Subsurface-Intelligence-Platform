def api_to_sg(api):
    return 141.5 / (api + 131.5)


def standing_bo(rs, gamma_g, api, temp):

    api = float(api)
    gamma_g = float(gamma_g)

    # HARD SAFETY
    api = max(api, 1e-6)
    gamma_g = max(gamma_g, 1e-6)
    rs = max(rs, 0.0)
    temp = float(temp)

    return 0.9759 + 0.00012 * (rs * (gamma_g / api) ** 0.5 + 1.25 * temp) ** 1.2