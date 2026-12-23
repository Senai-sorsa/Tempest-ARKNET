"""Final combination blocks F/G (flight path): joint wind + T stack on the raw BUFR perfect-node set, read-only.

Model = sonde at the 44 model heights (linear), plus per arm: GX21-raw u', v' (tempest_arknet.subgrid PARAMS_RAW, the shipped
draw), Dryden turbulence (engine defaults, optionally high-passed at 20 m = realism="flight", optionally l_blend="pbl"), and the
shipped shear-sheet T' (subgrid.tprime, T_A / T_W / T_BETA from 0m9, < 10 km) computed from straight-line + sub-grid wind,
as subgrid.add_t does. Dryden is added after T' (the flight engine adds it downstream), so Ri sees it.
Judge year 2019 (fit years of all shipped constants: 2017-18). Seeds 0 and 1.

Scores (vs the raw sonde = truth):
  shear: FR-6 |dV| quantile ratios (fr6_ledger.rule: 0-1 km and 5-18 km bands, dz 50/100/250);
  T: D_T ratio at dz 50/100/250 in [0.9, 1.1] and Ri<0.25 share ratio (50 m) in [0.8, 1.2], bands 0-2 and 2-10 km (fr10 rule);
  rho p99 change < 0.5 %.
  cells = 27 shear cells (rule bands 0-1, 5-12, 12-18 km x 3 dz x 3 q) + 8 T cells; "in-band" = cells inside their bounds.

Rule (set before the run, plan section 5 F/G):
  F  full (raw + Dryden-hp20 + T') vs tables (nodes + default Dryden, line T): in-band count not lower on both seeds, and the
     target metrics (T cells 0-10 km) better: full T in-band count > tables T in-band count on both seeds.
  G  leave-one-out: a layer (sub-grid wind, T', Dryden) is kept if removing it lowers the in-band count on both seeds.
     add-one l_blend="pbl" joins if it passes FR-6 shear rule and the in-band count is not lower than full on both seeds.
  Retie (R1) acts on hour-to-hour sequences, not on a single profile: not scored here (0mf / 0mn stand).

  python -E -P -W ignore data/kit/rebuild/fc_flight.py run --n 600 --seed 0 --tag s0
  python -E -P -W ignore data/kit/rebuild/fc_flight.py selfcheck
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, ROOT]
import fr6_ledger as fl  # noqa: E402
import fr10_tsub as ft  # noqa: E402
import gx21_subgrid as gx  # noqa: E402
from tempest_arknet import subgrid as sg  # noqa: E402

ARMS = {   # name: (sub-grid raw wind, T', Dryden: None / "def" / "hp20", l_blend)
    "tables (nodes+Dryden, lineT)": (0, 0, "def", None),
    "full (raw+Dryden-hp20+T')": (1, 1, "hp20", None),
    "full -T'": (1, 0, "hp20", None),
    "full -subgrid wind": (0, 1, "hp20", None),
    "full -Dryden": (1, 1, None, None),
    "full +l_blend pbl": (1, 1, "hp20", "pbl"),
    "full -T' +l_blend pbl": (1, 0, "hp20", "pbl"),
}


def score(u, v, T, X, Tl):
    tru = fl.shear_q(X[:, 0], X[:, 1]); m = fl.shear_q(u, v)
    r = {k: m[k] / tru[k] for k in tru}
    sh_in = 0; sh_n = 0
    for (dz, b), x in r.items():
        if b[0] >= 5000:
            lo, hi = np.array([0.9, 0.9, 0.85]), np.array([1.1, 1.1, 1.15])
        elif b == (0, 1000):
            lo, hi = np.full(3, 0.9), np.full(3, 1.15)
        else:
            continue
        sh_in += int(np.sum((x >= lo) & (x <= hi))); sh_n += 3
    jd = [ft.DZS.index(d) for d in ft.PASS_DZ]
    r_dt = ft.d_t(T) / ft.d_t(X[:, 2]); r_ri = ft.ri_share(u, v, T) / ft.ri_share(*X.transpose(1, 0, 2))
    t_in = sum(int(np.sum((r_dt[b, jd] >= 0.9) & (r_dt[b, jd] <= 1.1))) + int(0.8 <= r_ri[b] <= 1.2) for b in range(2))
    rho = ft.rho_change(Tl, T)
    return dict(r=r, bad=fl.rule(r), sh_in=sh_in, sh_n=sh_n, t_in=t_in, r_dt=r_dt, r_ri=r_ri, rho=rho)


def build(X, seed, cache):
    n = len(X); nodes = gx.node_interp(X); Tl = nodes[:, 2]
    rng = np.random.default_rng([seed, 201])
    du, dv = sg.draw(n, rng, sg.PARAMS_RAW), sg.draw(n, rng, sg.PARAMS_RAW)
    nu, nv, nT = (X[:, i][:, gx.NODE_IDX] for i in range(3))
    out = {}
    for name, (sw, tp, dr, lb) in ARMS.items():
        u = nodes[:, 0] + (du if sw else 0); v = nodes[:, 1] + (dv if sw else 0)
        T = Tl + (sg.tprime(u, v, Tl, np.random.default_rng([seed, 109])) if tp else 0)
        if dr:
            key = (dr, lb)
            if key not in cache:
                cache[key] = fl.dryden_10m(nu, nv, nT, seed, 20.0 if dr == "hp20" else None, lb)
            u = u + cache[key][0]; v = v + cache[key][1]
        u = np.where(np.isfinite(X[:, 0]), u, np.nan); v = np.where(np.isfinite(X[:, 1]), v, np.nan)
        T = np.where(np.isfinite(X[:, 2]), T, np.nan)
        out[name] = score(u, v, T, X, Tl)
    return out


def run(a):
    if a.small:   # G2: shear at dz 20 / 30 / 50 m, where Dryden-hp20 lives (sonde noise inflates the truth at 20 m); report only
        fl.DZS = (20, 30, 50)
    X = fl.load([int(y) for y in a.judge.split(",")], a.n, np.random.default_rng(a.seed))
    print(f"fc_flight tag {a.tag}: judge {a.judge}, sondes {len(X)}, seed {a.seed}", flush=True)
    res = build(X, a.seed, {})
    for name, s in res.items():
        print(f"\n{name}: shear rule {'PASS' if not s['bad'] else 'FAIL ' + ', '.join(s['bad'])}; in-band shear {s['sh_in']}/{s['sh_n']}, "
              f"T {s['t_in']}/8, total {s['sh_in'] + s['t_in']}; rho p99 {100 * s['rho']:.3f} %")
        print(f"  D_T ratio dz {ft.DZS}: " + " | ".join(" ".join(f"{x:.2f}" for x in s['r_dt'][b]) for b in range(3))
              + f"  Ri<0.25 share ratio {np.round(s['r_ri'], 2)}")
        for b in fl.ZB:
            print(f"  shear {b[0] / 1000:g}-{b[1] / 1000:g} km  " + "  ".join(f"dz{dz}: " + "/".join(f"{x:.2f}" for x in s['r'][dz, b]) for dz in fl.DZS))
    tot = {k: s["sh_in"] + s["t_in"] for k, s in res.items()}
    print("\nSUMMARY " + "; ".join(f"{k}={v}" for k, v in tot.items()))
    print("SUMMARY_T " + "; ".join(f"{k}={s['t_in']}" for k, s in res.items()))


def _check():
    X = fl.load([2019], 40, np.random.default_rng(0))
    r = build(X, 0, {})
    full = r["full (raw+Dryden-hp20+T')"]; mt = r["full -T'"]
    assert set(r) == set(ARMS) and all(0 <= s["t_in"] <= 8 and 0 <= s["sh_in"] <= s["sh_n"] == 27 for s in r.values()), r.keys()
    assert np.allclose(full["r"][50, (12000, 18000)], mt["r"][50, (12000, 18000)])   # T' never touches wind; zero above 10 km
    assert full["rho"] > 0 and r["tables (nodes+Dryden, lineT)"]["rho"] == 0.0               # line T: no density change
    t = score(X[:, 0], X[:, 1], X[:, 2], X, X[:, 2])                                         # truth vs itself: every cell in band
    assert t["sh_in"] == t["sh_n"] and t["t_in"] == 8 and not t["bad"]
    print("fc_flight selfcheck PASS")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); sp = p.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("--judge", default="2019"); r.add_argument("--n", type=int, default=600)
    r.add_argument("--seed", type=int, default=0); r.add_argument("--tag", default="dev"); r.add_argument("--small", action="store_true")
    sp.add_parser("selfcheck")
    a = p.parse_args()
    run(a) if a.cmd == "run" else _check()
