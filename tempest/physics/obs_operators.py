"""B3-01: forward operators of the limb and occultation sensors. numpy arrays and torch tensors, differentiable in torch.

    refractivity(p_hpa, T, e_hpa)   Smith-Weintraub, N = 77.6 P / T + 3.73e5 e / T^2 (N units)
    dry_refractivity(p_hpa, T)      77.6 P / T, for DRY_KM (8-35 km), where the water part is small
    akm(x, x_a, A)                  H(x) = x_a + A (x - x_a): what a limb retrieval with averaging kernel A and prior x_a sees (AKM_KM, 35-80 km)
"""
K1, K2 = 77.6, 3.73e5
DRY_KM, AKM_KM = (8.0, 35.0), (35.0, 80.0)


def refractivity(p_hpa, T, e_hpa):
    return K1 * p_hpa / T + K2 * e_hpa / T ** 2


def dry_refractivity(p_hpa, T):
    return K1 * p_hpa / T


def dry_temperature(p_hpa, N):
    """Inverse of dry_refractivity in T."""
    return K1 * p_hpa / N


def akm(x, x_a, A, y_a=None):
    """x, x_a (..., L) on the state levels, A (..., K, L), rows = retrieval levels. y_a (..., K): the prior on the retrieval levels, needed when
    K differs from L."""
    if y_a is None:
        if A.shape[-1] != A.shape[-2]:
            raise ValueError("a non-square averaging kernel needs y_a, the prior on the retrieval levels")
        y_a = x_a
    return y_a + (A @ (x - x_a)[..., None])[..., 0]
