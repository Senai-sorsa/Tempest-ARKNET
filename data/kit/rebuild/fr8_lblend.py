"""FR-8 / R2-S4 check: the opt-in C1 length-scale blend in dryden.envelopes (l_blend="pbl" or a height).
Pass (set before): (1) dL/dz has no jump above 20 m (max isolated change, 2nd difference minus its 22 m running median, between neighbouring 2 m points < 0.02; the MIL piecewise form jumps);
(2) integral scale of the synthesised w (AR(1), lag-1 correlation) and u (transverse Dryden, correlation at lag 0.1 L)
within +-10 % of the requested L(z) at 50, 200, 800, 1500, 5000 m; (3) FR-6 ledger 0-1 km shear ratios (nodes + Dryden)
move by <= 0.05 (run fr6_ledger.py --l-blend separately).
  fr8_lblend.py [--n 3000]
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from tempest_weather.flight import dryden  # noqa: E402

HS = (50.0, 200.0, 800.0, 1500.0, 5000.0)


def r_trans(xi, L):
    return (1 - xi / (2 * L)) * np.exp(-xi / L)


def main(n):
    z = np.array([10.0, 100, 300, 600, 1000, 1500, 2500, 4000, 6000]); N = n
    u = np.tile(np.linspace(3, 20, len(z)), (N, 1)); v = 0 * u; T = np.tile(288 - 0.0065 * z, (N, 1))
    bad = []
    for lb in (None, "pbl", 1000.0):
        f = dryden.synthesize(z, u, v, T, dz=2.0, seed=0, run_id=0, exact_ar=True, exact_n2=True, bl_floor0=True, l_blend=lb)
        zf = f["z"]; Lw, Lu = f["L_w"][0], f["L_u"][0]
        up = zf[1:-1] >= 20.0                                                    # below ~6 m the 2.5 m clip kinks every variant alike
        def spike(L):                                                            # slope break = isolated 2nd difference; smooth MIL curvature (0.24 at 20 m) is not a break
            d2 = np.diff(np.diff(L)) / 2.0
            loc = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(d2, 5, mode="edge"), 11), axis=1)
            return np.abs(d2 - loc)[up].max()
        jump = max(spike(Lw), spike(Lu))
        line = [f"l_blend={lb}: max dL/dz jump {jump:.4f}"]
        if lb is not None and jump >= 0.02:
            bad.append(f"{lb} C1")
        for h in HS:
            i = int(np.argmin(np.abs(zf - h)))
            w0, w1 = f["w_turb"][:, i], f["w_turb"][:, i + 1]
            Lw_hat = -2.0 / np.log(np.corrcoef(w0, w1)[0, 1])
            k = max(1, int(round(0.1 * Lu[i] / 2.0)))                           # local lag: L_u changes fast with height near the ground
            c = np.corrcoef(f["u_turb"][:, i], f["u_turb"][:, i + k])[0, 1]
            grid = np.linspace(1, 2000, 20000); Lu_hat = grid[np.argmin(np.abs(r_trans(2.0 * k, grid) - c))]
            ew, eu = Lw_hat / Lw[i] - 1, Lu_hat / Lu[i] - 1
            line.append(f"{h:g} m: L_w {Lw[i]:.0f} (hat {Lw_hat:.0f}, {ew:+.2f}) L_u {Lu[i]:.0f} (hat {Lu_hat:.0f}, {eu:+.2f})")
            if lb is not None and (abs(ew) > 0.1 or abs(eu) > 0.1):
                bad.append(f"{lb} {h:g} m")
        print("\n  ".join(line))
    print("R2-S4 parts (1)+(2):", "PASS" if not bad else "FAIL " + ", ".join(bad))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=3000); main(ap.parse_args().n)
