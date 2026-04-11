def generate_mesh(mask):
    from skimage.measure import marching_cubes

    verts, faces, normals, values = marching_cubes(mask.astype(float), level=0.5)

    return verts, faces