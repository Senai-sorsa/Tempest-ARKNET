"""mr.36: does the pairing repair, frozen on the 44 stations of b5, carry over to stations it never saw? (Crucible: proactive_007, 2026-12-24)
  list    stations and cells, written down before any 2019-21 balloon content or model output is read there: 40 stations per belt of the
          table (split at 23.5 and 50 deg), 4 per country at most, in no older case set, outside the locked places, 100 usable soundings in
          2019-21 (counted only). Cells and limit from 2016-18 balloons: a cell (height band x Ri limit) counts in a belt if the set is
          expected to hold 20 such layers or more; the limit is the 95 % point of the excess of 40 random stations against the others,
          both sides with the same cap per country (without it one country fills the others and the limit is too loose).
  freeze  one table for all: weights per belt and lapse floor fitted on all b5 stations by the rules of v3_mr36_ri_shrunk.py (form A).
  check   one look, 2019-21 cases of tag b5n (rebuild_bench.py). PASS needs all three: (1) in every belt the excess falls, station range
          of the change below 0, by half or more; (2) in every belt the repaired excess is at or under the belt's limit; (3) the row's own
          target, pooled excess over all ten cells 2 or less. Only (1): "carries over, not finished", stays opt-in.
  python scripts/global/v3_mr36_newstations.py list --out DIR/list.json [--smoke]
  python scripts/global/v3_mr36_newstations.py freeze --arms b5_A b5_B b5_C --out F.json [--smoke]
  python scripts/global/v3_mr36_newstations.py check --list L.json --table F.json --arms b5n_A b5n_B b5n_C --out R.json [--smoke]
"""
import argparse, glob, json, os, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd

import v3_served as S

PER_BELT, PER_LAND, PER_YEAR, SEED, NEED = 40, 4, 12, 36, 20
LIMS = (.25, 1.)
NAMES = ("under 23.5", "23.5-50", "over 50")


def bands():
    from v3_s1207_pair_judge import BANDS
    return BANDS


def counts(Q, H):
    """(n, ..., 3, L) u, v, T -> low-Ri layers (n, 5, 2) and valid layers (n, 5) of each case, members summed"""
    from tempest.output.turb_pair import rich
    R = rich(Q, H)[0]; R = R.reshape(len(R), -1, R.shape[-1]); lo = np.asarray(H)[:-1]; fin = np.isfinite(R)
    num, den = np.zeros((len(R), len(bands()), 2)), np.zeros((len(R), len(bands())))
    for b, (p, r) in enumerate(bands()):
        k = (lo >= p) & (lo < r); den[:, b] = fin[..., k].sum((1, 2))
        for j, t in enumerate(LIMS):
            num[:, b, j] = (fin[..., k] & (R[..., k] < t)).sum((1, 2))
    return num, den


def excess(a, b, cells=None):
    """sum of |log share ratio| over the kept cells; a, b = (num (..., 5, 2), den (..., 5)) already summed (rule 1 of s1.207)"""
    x, y = (np.maximum(1e3 * n / np.maximum(d, 1)[..., None], 1e-2) for n, d in (a, b)); g = abs(np.log(x / y))
    return (g if cells is None else g * np.asarray(cells, float)).sum((-1, -2))


def by_station(num, den, st):
    u, ix = np.unique(st, return_inverse=True); N, D = np.zeros((len(u), *num.shape[1:])), np.zeros((len(u), *den.shape[1:]))
    np.add.at(N, ix, num); np.add.at(D, ix, den)
    return u, N, D


def draw(rng, land, n, cap):
    """n rows in random order, cap per country at most"""
    out, seen = [], {}
    for i in rng.permutation(len(land)):
        if seen.get(land[i], 0) < cap:
            seen[land[i]] = seen.get(land[i], 0) + 1; out.append(i)
            if len(out) == n:
                break
    return np.sort(out).astype(int)


def cmd_list(a, t0):
    import earthgram_global as EG
    from tempest.geo.holdout import locked_mask
    from tempest.output import turb_pair as TP
    import tomllib
    held = set(tomllib.load(open("configs/global_holdout.toml", "rb"))["igra"])
    used = set().union(*(set(pd.read_csv(f).station.astype(str)) for f in glob.glob("data/kit/rebuild/*_cases.csv") if not f.endswith("b5n_cases.csv")))
    H = np.asarray(EG.heights(), float); rows, N, D = [], [], []; fs = sorted(glob.glob("data/igra_heights/*.npz")); fs = fs[::12] if a.smoke else fs
    for f in fs:
        s = os.path.basename(f)[:-4]
        if s in used or s in held:
            continue
        t, la, lo, el, p = EG.load_station(f)
        if not len(t) or locked_mask(np.array([la[-1]]), np.array([lo[-1]])).any():
            continue
        ok = EG.good(p); yr = np.asarray(t.year); n = int((ok & (yr >= 2019) & (yr <= 2021)).sum()); k = np.flatnonzero(ok & (yr >= 2016) & (yr <= 2018))
        if n < 100 or len(k) < 100:
            continue
        k = np.sort(np.random.default_rng(SEED).choice(k, min(len(k), 300), replace=False)); q = counts(np.stack([p[v][k] for v in "uvT"], 1), H)
        rows.append(dict(station=s, lat=float(la[-1]), lon=float(lo[-1]), elev=float(el[-1]), n_2019_21=n)); N.append(q[0].mean(0)); D.append(q[1].mean(0))   # mean per balloon: each station weighs the same
    c = pd.DataFrame(rows); N, D = np.array(N), np.array(D); belt = TP.belt(c.lat); land = c.station.str[:2].to_numpy(); rng = np.random.default_rng(SEED); out, pick = {}, []
    for b, name in enumerate(NAMES):
        i = np.flatnonzero(belt == b); want = min(PER_BELT, max(2, len(i) // 3)) if a.smoke else PER_BELT; j = i[draw(rng, land[i], want, PER_LAND)]; pick.append(j)
        if len(j) < want:
            raise SystemExit(f"belt {name}: only {len(j)} of {want} stations with {PER_LAND} per country")
        hold = N[i].mean(0) * len(j) * 3 * PER_YEAR; cells = hold >= NEED; ex = []
        for _ in range(200 if a.smoke else 4000):
            d = np.zeros(len(i), bool); d[draw(rng, land[i], want, PER_LAND)] = True
            u, ix, m = np.unique(land[i][~d], return_inverse=True, return_counts=True); w = np.minimum(1, PER_LAND / m)[ix]   # the others weigh as the draw does: no country counts for more than PER_LAND stations
            ex.append(excess((N[i][d].sum(0), D[i][d].sum(0)), (np.tensordot(w, N[i][~d], 1), w @ D[i][~d]), cells))
        out[name] = dict(pool=len(i), stations=len(j), countries=int(len(set(land[j]))), expected=hold.round(1).tolist(), cells=cells.tolist(), limit=float(np.quantile(ex, .95)), median=float(np.median(ex)))
        print(f"{name}: {len(j)} of {len(i)} stations, {out[name]['countries']} countries, {int(cells.sum())} of 10 cells, limit {out[name]['limit']:.2f} (median {out[name]['median']:.2f})", flush=True)
    st = c.iloc[np.sort(np.concatenate(pick))].reset_index(drop=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(smoke=a.smoke, seed=SEED, belts=out, stations=st.to_dict("records")), f, indent=1)
    print(f"-> {a.out}: {len(st)} stations ({time.time() - t0:.0f} s)")


def bank(st):
    """balloon table up to 2018 without the balloons within 200 km of the stations st (lat, lon)"""
    from tempest.output.member_snap import load_bank
    B = load_bank(); k = B["year"] <= 2018
    for r in st.itertuples():
        k &= S.far(B["lat"], B["lon"], r.lat, r.lon)
    return {n: v[k] for n, v in B.items()}


def usable(c, y, X):
    """cases with a whole truth and whole members -> (cases, truth (n, 3, L), [members (n, M, 3, L)])"""
    ok = np.all([np.isfinite(y[v]).all(1) for v in "uvT"] + [np.isfinite(x[v]).all((1, 2)) for x in X for v in "uvT"], 0)
    return c[ok].reset_index(drop=True), np.stack([y[v][ok] for v in "uvT"], 1), [np.stack([x[v][ok] for v in "uvT"], 2) for x in X]


def cmd_freeze(a, t0):
    import v3_mr36_ri_shrunk as R
    from tempest.output import turb_pair as TP
    c, y, H, X = S.nets(a.arms[:1] if a.smoke else a.arms, .3 if a.smoke else 1.); c, Y, X = usable(c, y, X)
    lat, st = c.lat.to_numpy(float), c.station.to_numpy(str); belt = TP.belt(lat); B = bank(c.drop_duplicates("station"))
    F = [TP.ground_feats(x, H) for x in X]; yw, yt = TP.ground_feats(Y, H)
    TG = np.mean([(TP.ranks(yw[:, None], gw) * TP.ranks(yt[:, None], gt))[:, 0] for gw, gt in F], 0)
    RW, RT = (np.stack([TP.ranks(f[q], f[q]) for f in F]) for q in (0, 1)); C0 = np.stack([[TP.cost(q, H, np.zeros(5)) for q in x] for x in X]).astype(np.float32)
    tg = R.shrunk(TG, belt, st)[0]; W, miss = R.fit(C0, RW, RT, tg, belt, 8 if a.smoke else 30, True); seen = {}
    print(f"{len(c)} cases, weights fitted ({time.time() - t0:.0f} s)", flush=True)
    q = {v: Y[:, j] for j, v in enumerate("uvT")}
    for f in R.FLOORS:
        Z = [TP.apply(x, lat, H, B, lim=2018, weights=W, top=R.FORMS["A"]["top"], floor=f) for x in X]
        seen[f] = float(np.mean([S.ri_excess({v: z[:, :, j] for j, v in enumerate("uvT")}, q, H) for z in Z])); floor = f
        print(f"  floor {f}: excess {seen[f]:.2f} ({time.time() - t0:.0f} s)", flush=True)
        if seen[f] <= 1.8:
            break
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "x", encoding="utf-8") as fh:
        json.dump(dict(smoke=a.smoke, weights=W.tolist(), left=np.asarray(miss).tolist(), top=R.FORMS["A"]["top"], floor=floor, floor_ri=seen, arms=a.arms, cases=len(c)), fh, indent=1)
    print(f"-> {a.out}: floor {floor}")


def verdict(cn, st, belt, limits, cells, boots=2000):
    """cn = dict(raw=, fix=, obs=) of (num, den) per case, nets averaged -> per belt numbers and the three answers"""
    T = {k: by_station(*v, st) for k, v in cn.items()}; ub = np.array([belt[st == s][0] for s in T["obs"][0]]); rng = np.random.default_rng(4); out = {}
    for b, name in enumerate(NAMES):
        i = np.flatnonzero(ub == b)
        if not len(i):
            continue
        ex = lambda k, w: excess((T[k][1][w].sum(0), T[k][2][w].sum(0)), (T["obs"][1][w].sum(0), T["obs"][2][w].sum(0)), cells[b])   # noqa: E731
        e0, e1 = ex("raw", i), ex("fix", i); d = [ex("fix", w) - ex("raw", w) for w in (rng.choice(i, len(i)) for _ in range(boots))]; r = np.quantile(d, [.025, .975])
        out[name] = dict(stations=len(i), raw=float(e0), fixed=float(e1), change=[float(e1 - e0), *map(float, r)], limit=float(limits[b]), carries=bool(r[1] < 0 and e1 <= .5 * e0), good_enough=bool(e1 <= limits[b]))
    tot = lambda k: (T[k][1].sum(0), T[k][2].sum(0))   # noqa: E731
    p = [float(excess(tot(k), tot("obs"))) for k in ("raw", "fix")]
    return out, p, all(o["carries"] for o in out.values()), all(o["good_enough"] for o in out.values())


def cmd_check(a, t0):
    import earthgram_global as EG
    import rebuild_bench as RB
    from tempest.output import turb_pair as TP
    L, T = (json.load(open(f, encoding="utf-8")) for f in (a.list, a.table))
    if (L["smoke"] or T["smoke"]) and not a.smoke:
        raise SystemExit("a smoke list or table gives no verdict")
    if [n for n in a.arms if not n.startswith("b5n_")]:
        raise SystemExit("only bare nets on the new stations (b5n_*) are read here")
    fc, ft = RB.case_files("b5n"); full = pd.read_csv(fc); z = np.load(ft); H = np.asarray(EG.heights(), float)
    if list(z["case"]) != full.case.tolist() or not full.year.between(2019, 2021).all() or not set(full.station) <= {r["station"] for r in L["stations"]}:
        raise SystemExit("b5n cases: order, years or stations are not those of the list")
    c, Y, X = usable(full, {v: z[v].astype(float) for v in "uvT"}, [RB.load_model(n, full) for n in (a.arms[:1] if a.smoke else a.arms)])
    if a.smoke:
        k = np.random.default_rng(1).random(len(c)) < .15; c, Y, X = c[k].reset_index(drop=True), Y[k], [x[k] for x in X]
    lat, st = c.lat.to_numpy(float), c.station.to_numpy(str); B = bank(full.drop_duplicates("station")); raw, fix = [], []
    for x in X:
        raw.append(counts(x, H)); fix.append(counts(TP.apply(x, lat, H, B, lim=2018, weights=np.array(T["weights"]), top=T["top"], floor=T["floor"]), H)); print(f"  net {len(raw)} ({time.time() - t0:.0f} s)", flush=True)
    m = lambda q: tuple(sum(p[i] for p in q) for i in (0, 1))   # noqa: E731
    bl = [L["belts"][n] for n in NAMES]; o, p, one, two = verdict(dict(raw=m(raw), fix=m(fix), obs=counts(Y, H)), st, TP.belt(lat), [q["limit"] for q in bl], [q["cells"] for q in bl]); three = p[1] <= 2
    land = {}
    for g in ("RS", "KZ", "IR"):   # a reading only
        k = np.char.startswith(st, g)
        if k.any():
            land[g] = [float(excess(tuple(q[k].sum(0) for q in m(r)), tuple(q[k].sum(0) for q in counts(Y, H)))) for r in (raw, fix)]
    txt = "; ".join(f"{n} {q['raw']:.2f} -> {q['fixed']:.2f} (limit {q['limit']:.2f}, change {q['change'][0]:+.2f} [{q['change'][1]:.2f}, {q['change'][2]:.2f}])" for n, q in o.items())
    S.finish(a.out, "mr.36", one and two and three, f"new stations: {txt}; pooled {p[0]:.2f} -> {p[1]:.2f} (limit 2); carries over {one}, good enough {two}, pooled target {three}", {}, a.smoke, t0, belts=o, pooled=p, carries_over=one, good_enough=two, pooled_ok=bool(three), countries=land, arms=a.arms, cases=len(c))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("list", "freeze", "check")); ap.add_argument("--out", required=True); ap.add_argument("--arms", nargs="+", default=[])
    ap.add_argument("--list"); ap.add_argument("--table"); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    if a.cmd != "list" and not a.arms or a.cmd == "check" and not (a.list and a.table):
        ap.error(f"{a.cmd} needs --arms" + (" --list --table" if a.cmd == "check" else ""))
    dict(list=cmd_list, freeze=cmd_freeze, check=cmd_check)[a.cmd](a, time.time())


if __name__ == "__main__":
    main()
