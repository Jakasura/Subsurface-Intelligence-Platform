def compute_qi_from_reservoir_properties(df):

    k = df["permeability"]
    h = df["thickness"]
    mu = df["viscosity"]
    bo = df.get("bo", 1.2)

    rw = df["rw"]
    re = df["re"]
    skin = df.get("skin", 0)

    dp = df.get("pressure", 3000) * 0.2  # atau define sendiri

    q = (k * h * dp) / (mu * bo * (np.log(re / rw) + skin))

    return q