def match_shape(A, B):
    min_il = min(A.shape[0], B.shape[0])
    min_xl = min(A.shape[1], B.shape[1])
    min_t  = min(A.shape[2], B.shape[2])

    A_new = A[:min_il, :min_xl, :min_t]
    B_new = B[:min_il, :min_xl, :min_t]

    return A_new, B_new