"""Training-free ensemble spread fixes found on the local rebuild bench (2026-12-06), opt-in; nothing calls them by default.

RA63: scale each member's height-weighted layer-mean wind departure from the ensemble mean (0-18 km) by k. Fit 2022 / judged 2023:
      k = 1.1 took ballistic 0-18 km spread/skill 0.89 -> 0.98 and miss5-95 0.155 -> 0.122, CRPS -0.35 %, per-level bands within 0.3 %.
DN1b: scale each member's local T departure by k under a triangle taper peaking at 5 km (zero below 3 km and above 7 km).
      k = 1.1 took 5 km density spread/skill 0.84 -> 0.96, miss5-95 0.20 -> 0.15, T scores tie.
Both keep the ensemble mean unchanged. Members are (n, M, L) on heights h (m), M >= 2."""
import numpy as np


def layer_widen(x, h, k=1.1, top=18000.0):
    """RA63: x (n, M, L) -> same with each member's layer-mean (h <= top, weights = np.gradient(h)) departure scaled by k."""
    w = np.gradient(np.asarray(h, float)) * (np.asarray(h) <= top)
    if w.sum() <= 0:                                                  # audit AUD-044: no height at or below top gave 0 / 0
        return x.copy()
    a = x - x.mean(1, keepdims=True)
    return x + (k - 1) * (a * w).sum(-1, keepdims=True) / w.sum()


def local_widen(x, h, k=1.1, peak=5000.0, half=2000.0):
    """DN1b: x (n, M, L) -> same with the member departure scaled by 1 + (k - 1) * taper, taper = max(0, 1 - |h - peak| / half)."""
    tri = np.clip(1 - np.abs(np.asarray(h, float) - peak) / half, 0, 1)
    return x + (k - 1) * (x - x.mean(1, keepdims=True)) * tri
