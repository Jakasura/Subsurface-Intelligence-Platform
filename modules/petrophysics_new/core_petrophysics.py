# modules/petrophysics.py

# ============================================
# PETROPHYSICS CALCULATION FUNCTIONS
# ============================================

import numpy as np

# ---------- Shale Volume (Vshale) ----------
def calculate_vshale_linear(gr, gr_min, gr_max):
    vshale = (gr - gr_min) / (gr_max - gr_min)
    return np.clip(vshale, 0, 1)

def calculate_vshale_larionov_tertiary(gr, gr_min, gr_max):
    igr = (gr - gr_min) / (gr_max - gr_min)
    igr = np.clip(igr, 0, 1)
    vshale = 0.083 * (2**(3.7 * igr) - 1)
    return np.clip(vshale, 0, 1)

def calculate_vshale_larionov_older(gr, gr_min, gr_max):
    igr = (gr - gr_min) / (gr_max - gr_min)
    igr = np.clip(igr, 0, 1)
    vshale = 0.33 * (2**(2 * igr) - 1)
    return np.clip(vshale, 0, 1)

def calculate_vshale_clavier(gr, gr_min, gr_max):
    igr = (gr - gr_min) / (gr_max - gr_min)
    igr = np.clip(igr, 0, 1)
    vshale = 1.7 - np.sqrt(3.38 - (igr + 0.7)**2)
    return np.clip(vshale, 0, 1)

def calculate_vshale_steiber(gr, gr_min, gr_max):
    igr = (gr - gr_min) / (gr_max - gr_min)
    igr = np.clip(igr, 0.001, 0.999)
    vshale = igr / (3 - 2 * igr)
    return np.clip(vshale, 0, 1)

# ---------- Porosity ----------
# def calculate_porosity_density(rhob, rho_matrix, rho_fluid):
    # phid = (rho_matrix - rhob) / (rho_matrix - rho_fluid)
    # return np.clip(phid, 0, 0.5)

def calculate_porosity_density(rhob, rho_matrix=2.65, rho_fluid=1.0, return_flag=False):

    rhob = np.asarray(rhob, dtype=float)

    denom = (rho_matrix - rho_fluid)
    phi = (rho_matrix - rhob) / denom

    phi = np.asarray(phi, dtype=float)

    bad = ~np.isfinite(phi)
    neg = phi < 0
    big = phi > 1

    phi[bad] = np.nan

    if return_flag:
        return phi, {"negative": neg, "invalid": bad, "high": big}

    phi = np.where(neg | big, np.nan, phi)

    return phi

# def calculate_porosity_sonic(dt, dt_matrix, dt_fluid):
    # phis = (dt - dt_matrix) / (dt_fluid - dt_matrix)
    # return np.clip(phis, 0, 0.5)

def calculate_porosity_sonic(dt, dt_matrix, dt_fluid):
    dt = np.asarray(dt, dtype=float)

    denom = (dt_fluid - dt_matrix)
    phi = (dt - dt_matrix) / denom

    phi[~np.isfinite(phi)] = np.nan
    return phi

def calculate_porosity_neutron_density(nphi, phid):
    phind = np.sqrt((nphi**2 + phid**2) / 2)
    return np.clip(phind, 0, 0.5)

def calculate_effective_porosity(total_porosity, vshale, phi_shale=0.1):
    phie = total_porosity - (vshale * phi_shale)
    return np.clip(phie, 0, 0.5)

# ---------- Water Saturation ----------
def calculate_sw_archie(rt, rw, porosity, a=1.0, m=2.0, n=2.0):
    porosity = np.where(porosity <= 0, 0.001, porosity)
    rt = np.where(rt <= 0, 0.001, rt)
    sw = ((a * rw) / (rt * (porosity ** m))) ** (1/n)
    return np.clip(sw, 0, 1)

def calculate_sw_simandoux(rt, rw, porosity, vshale, rsh, a=1.0, m=2.0, n=2.0):
    porosity = np.where(porosity <= 0, 0.001, porosity)
    rt = np.where(rt <= 0, 0.001, rt)
    rsh = np.where(rsh <= 0, 0.001, rsh)
    c = (1 - vshale) * a * rw / (porosity ** m)
    d = c * vshale / (2 * rsh)
    e = c / rt
    sw = np.sqrt(d**2 + e) - d
    return np.clip(sw, 0, 1)

def calculate_sw_indonesia(rt, rw, porosity, vshale, rsh, a=1.0, m=2.0, n=2.0):
    porosity = np.where(porosity <= 0, 0.001, porosity)
    rt = np.where(rt <= 0, 0.001, rt)
    rsh = np.where(rsh <= 0, 0.001, rsh)
    vshale = np.clip(vshale, 0, 0.999)
    term1 = np.sqrt(1 / rt)
    term2 = (vshale ** (1 - vshale/2)) / np.sqrt(rsh)
    term3 = np.sqrt(porosity ** m / (a * rw))
    sw_term = term1 / (term2 + term3)
    sw = sw_term ** (2 / n)
    return np.clip(sw, 0, 1)

# ======================================================
# NEW: Dual Water Model
# ======================================================
def calculate_sw_dual_water(
    rt,
    rw,
    porosity,
    vshale,
    rwb=0.05,
    a=1.0,
    m=2.0,
    n=2.0
):
    """
    Dual Water Saturation Model
    Suitable for shaly sand reservoirs
    """

    porosity = np.where(porosity <= 0, 0.001, porosity)
    rt = np.where(rt <= 0, 0.001, rt)
    rwb = np.where(rwb <= 0, 0.001, rwb)

    # Formation factor
    F = a / (porosity ** m)

    # Bound water saturation approximation
    swb = np.clip(vshale, 0, 0.6)

    # Free water term
    term_free = (1 / rt) - (swb / rwb)
    term_free = np.where(term_free <= 0, 0.0001, term_free)

    swf = (term_free * F * rw) ** (1 / n)

    sw = swb + swf
    return np.clip(sw, 0, 1)

# ======================================================
# NEW: Waxman–Smits Model
# ======================================================
def calculate_sw_waxman_smits(
    rt,
    rw,
    porosity,
    vshale,
    a=1.0,
    m=2.0,
    n=2.0,
    B=4.5,
    Qv=None,
):
    """
    Waxman–Smits Water Saturation Model
    - Qv can be scalar (manual) or Series (estimated from Vsh)
    """

    # -------------------------
    # SAFE INPUT HANDLING
    # -------------------------
    rt = np.where(rt <= 0, 0.001, rt)
    porosity = np.where(porosity <= 0, 0.001, porosity)

    # -------------------------
    # Qv HANDLING
    # -------------------------
    if Qv is None:
        # Empirical estimation from Vshale (simple & robust)
        Qv = 0.3 * vshale
    else:
        # If scalar → broadcast
        if np.isscalar(Qv):
            Qv = np.full_like(rt, Qv)

    # -------------------------
    # CONDUCTIVITY TERMS
    # -------------------------
    F = a / (porosity ** m)              # Formation factor
    Cw = 1.0 / rw                        # Water conductivity
    Csh = B * Qv                         # Clay conductivity

    Ct = (Cw + Csh) / rt                 # Total conductivity

    # -------------------------
    # WAXMAN–SMITS EQUATION
    # -------------------------
    sw = ((F * Ct) ** (1.0 / n))

    return np.clip(sw, 0, 1)

# ---------- Qv CORRELATIONS ----------
def estimate_qv_juhasz(vshale):
    return 0.3 * vshale

def estimate_qv_hill(vshale, porosity):
    porosity = np.where(porosity <= 0, 0.001, porosity)
    return 0.08 * vshale / porosity

def estimate_qv_fertl(vshale):
    return 0.4 * vshale

# ---------- Permeability ----------
def calculate_permeability_timur(porosity, swirr):
    porosity = np.where(porosity <= 0, 0.001, porosity)
    swirr = np.where(swirr <= 0, 0.01, swirr)

    k = 0.136 * (porosity ** 4.4) / (swirr ** 2)
    return np.clip(k, 0.001, 10000)

def calculate_permeability_coates(porosity, swirr):
    porosity = np.where(porosity <= 0, 0.001, porosity)
    swirr = np.where(swirr <= 0, 0.01, swirr)
    swirr = np.where(swirr >= 1, 0.99, swirr)
    bvi = porosity * swirr
    bvm = porosity * (1 - swirr)
    bvi = np.where(bvi <= 0, 0.001, bvi)
    k = 100 * (porosity ** 4) * (bvm / bvi) ** 2
    return np.clip(k, 0.001, 100000)
    
# ======================================================
# ADDITIONAL PERMEABILITY METHODS
# ======================================================

# ---------- Coates–Dumanoir ----------
def calculate_permeability_coates_dumanoir(
    porosity,
    sw,
    a=1000,
    b=4,
    c=2
):
    """
    Coates–Dumanoir permeability model
    """
    porosity = np.where(porosity <= 0, 0.001, porosity)
    sw = np.where(sw <= 0, 0.01, sw)
    sw = np.where(sw >= 1, 0.99, sw)

    k = a * (porosity ** b) * ((1 - sw) / sw) ** c
    return np.clip(k, 0.001, 100000)


# ---------- Wyllie–Rose ----------
def calculate_permeability_wyllie_rose(
    porosity,
    sw,
    a=250,
    b=3
):
    """
    Wyllie–Rose permeability model
    """
    porosity = np.where(porosity <= 0, 0.001, porosity)
    sw = np.clip(sw, 0.0, 1.0)

    k = a * (porosity ** b) * (1 - sw)
    return np.clip(k, 0.001, 100000)


# ---------- SDR (Schlumberger-Doll Research, NMR) ----------
def calculate_permeability_sdr(
    porosity,
    t2,
    a=4,
    m=4,
    n=2
):
    """
    SDR permeability model (NMR-based)
    """
    porosity = np.where(porosity <= 0, 0.001, porosity)
    t2 = np.where(t2 <= 0, 0.001, t2)

    k = a * (porosity ** m) * (t2 ** n)
    return np.clip(k, 0.001, 100000)


# ---------- Morris–Biggs ----------
def calculate_permeability_morris_biggs(
    porosity,
    sw,
    a=1000,
    b=3
):
    """
    Morris–Biggs permeability model
    """
    porosity = np.where(porosity <= 0, 0.001, porosity)
    sw = np.where(sw <= 0, 0.01, sw)
    sw = np.where(sw >= 1, 0.99, sw)

    k = a * (porosity ** b) * ((1 - sw) / sw)
    return np.clip(k, 0.001, 100000)


# ---------- Carman–Kozeny ----------
def calculate_permeability_carman_kozeny(
    porosity,
    grain_diameter=0.2,
    C=5
):
    """
    Carman–Kozeny permeability model
    grain_diameter in mm
    """
    porosity = np.clip(porosity, 0.001, 0.6)

    k = (porosity ** 3 / (C * (1 - porosity) ** 2)) * (grain_diameter ** 2)
    return np.clip(k * 1000, 0.001, 100000)  # scaled to mD


# ---------- Lucia Rock Fabric ----------
def calculate_permeability_lucia(
    porosity,
    rock_fabric_number=2.0
):
    """
    Lucia permeability model based on rock fabric
    """
    porosity = np.clip(porosity, 0.001, 0.6)

    k = 10 ** ((6 * porosity) - rock_fabric_number)
    return np.clip(k, 0.001, 100000)


# ---------- Custom / Empirical / Neural Proxy ----------
def calculate_permeability_custom(
    **kwargs
):
    """
    Placeholder for custom or ML-based permeability.
    kwargs may include porosity, sw, vsh, t2, etc.
    """
    raise NotImplementedError(
        "Custom permeability model should be defined by user or ML workflow."
    )


# ---------- Bulk Volume Water & Hydrocarbon ----------
def calculate_bulk_volume_water(porosity, sw):
    return porosity * sw

def calculate_hydrocarbon_saturation(sw):
    return 1 - sw

# ---------- Net Pay ----------
def calculate_net_pay(
    vshale,
    porosity,
    sw,
    vsh_cutoff=0.4,
    phi_cutoff=0.1,
    sw_cutoff=0.6
):
    net_pay = (vshale < vsh_cutoff) & (porosity > phi_cutoff) & (sw < sw_cutoff)
    return net_pay.astype(int)
