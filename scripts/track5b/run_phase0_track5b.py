"""Phase 0 Track 5B Real-Data Bridge & Downloads Gate Runner for PC #1.

Reads rebuild_bench.py outputs (b5_mr33_siteT10_lw3.npz, b5_t5b_dcleo_smoke_s101_onic.npz) and
b5_truth.npz (u, v, T, RH arrays), computes real fair CRPS, upper-tail dependence lam99/lam995 over all
level pairs, and the high-shear Ri fraction at the true heights, parses train.py log telemetry (nan_steps, grad_p99,
peak_vram_gib), and invokes claude3_downloads_gate.py to write ~/Downloads/it worked OR
~/Downloads/TEMPEST_TRACK5B_DEEP_RESEARCH_BRIEF.md + ~/Downloads/dev_diag_report.json.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tempest.profiles.to_heights import HEIGHTS

NAN = float("nan")      # "not known": the gate fails on it
MEMBERS = 100            # for the tail and Ri numbers
CRPS_MEMBERS = 1000      # for the CRPS: the first 64 alone move it by up to 1 point (task_100)
SUMMARY_KEYS = {"crps": ("crps", "crps_all", "mean_crps"), "lam99": ("lam99", "tail_lam99"), "lam995": ("lam995", "tail_lam995"),
                "ri_hi_shear": ("ri_hi_shear", "ri_low_frac")}


def _fair_crps_np(ens: np.ndarray, obs: np.ndarray, max_m: int = 64, chunk: int = 100) -> float:
    """Fair CRPS on (N, M, ...) ensemble vs (N, ...) observation, on the first max_m members; `chunk` cases at a time to save RAM."""
    e, y = np.asarray(ens), np.asarray(obs, dtype=np.float64)
    if e.ndim < 2:
        return float(np.nanmean(np.abs(e.astype(np.float64) - y)))
    M = min(e.shape[1], max_m)
    w = 2.0 * np.arange(M, dtype=np.float64) - M + 1.0
    scores = []
    for i in range(0, len(e), chunk):
        c, o = np.moveaxis(e[i:i + chunk, :M].astype(np.float64), 1, -1), y[i:i + chunk]  # (n, ..., M)
        ok = np.isfinite(o) & np.all(np.isfinite(c), axis=-1)
        c, o = c[ok], o[ok]  # (K, M), (K,)
        t1 = np.mean(np.abs(c - o[:, None]), axis=1)
        t2 = 2.0 * np.sum(np.sort(c, axis=1) * w, axis=1) / (2.0 * M * max(M - 1, 1))
        scores.append(t1 - t2)
    s = np.concatenate(scores) if scores else np.empty(0)
    return float(np.mean(s)) if s.size else float("nan")


def _member_axis(x: np.ndarray) -> np.ndarray:
    """(N, L) balloons or (N, M, L) members -> (N, M, L) float32, at most MEMBERS members so every file counts the same number."""
    x = np.asarray(x, dtype=np.float32)
    return x[:, None] if x.ndim == 2 else x[:, :MEMBERS]


def tail_dep_all_pairs(u: np.ndarray, v: np.ndarray, q: float) -> float:
    """P(speed at level j above its q quantile | speed at level i above its q quantile), mean over all level pairs i != j, full profiles only."""
    spd = np.hypot(_member_axis(u), _member_axis(v))
    spd = spd.reshape(-1, spd.shape[-1])
    spd = spd[np.isfinite(spd).all(axis=1)]
    if spd.shape[-1] < 2 or len(spd) * (1.0 - q) < 2:       # fewer than two exceedances per level
        return NAN
    e = (spd > np.quantile(spd, q, axis=0)).astype(np.float32)
    lam = (e.T @ e) / np.maximum(e.sum(axis=0), 1.0)[:, None]
    return float(lam[~np.eye(len(lam), dtype=bool)].mean())


def ri_low_share(u: np.ndarray, v: np.ndarray, T: np.ndarray, z=HEIGHTS) -> float:
    """Share of the quarter of layers with the strongest shear that has bulk Ri < 0.25, with the true layer depths."""
    u, v, T = _member_axis(u), _member_axis(v), _member_axis(T)
    if u.shape[-1] != len(z):
        raise ValueError(f"{u.shape[-1]} levels, but {len(z)} heights")
    dz = np.diff(np.asarray(z, dtype=np.float32))
    sh2 = (np.diff(u) / dz) ** 2 + (np.diff(v) / dz) ** 2
    n2 = 9.80665 / (0.5 * (T[..., 1:] + T[..., :-1])) * (np.diff(T) / dz + 9.80665 / 1004.68)
    ok = np.isfinite(sh2) & np.isfinite(n2) & (sh2 > 1e-6)
    if not ok.any():
        return NAN
    sh2, n2 = sh2[ok], n2[ok]
    hi = sh2 >= np.quantile(sh2, 0.75)
    return float(np.mean(n2[hi] < 0.25 * sh2[hi]))


def profile_stats(u, v, T) -> dict[str, float]:
    return {"lam99": tail_dep_all_pairs(u, v, 0.99), "lam995": tail_dep_all_pairs(u, v, 0.995), "ri_hi_shear": ri_low_share(u, v, T)}


def truth_stats(truth_npz: Path) -> dict[str, float]:
    """The balloons' values of the gate's three shape numbers, by the same functions as the models'."""
    with np.load(truth_npz, allow_pickle=True) as d:
        return {f"real_{k}": x for k, x in profile_stats(d["u"], d["v"], d["T"]).items()}


def _extract_profile_metrics(npz_path: Path, truth_path: Path | None = None) -> dict[str, float]:
    """crps, lam99, lam995 and ri_hi_shear from summary keys or raw rebuild_bench members (u, v, T, RH). What cannot be computed is left out."""
    if not npz_path.exists():
        return {}
    out = {}
    with np.load(npz_path, allow_pickle=True) as d:
        for name, keys in SUMMARY_KEYS.items():
            k = next((k for k in keys if k in d), None)
            if k:
                out[name] = float(np.mean(d[k]))
        if not all(k in d for k in ("u", "v", "T")) or truth_path is None or not truth_path.exists():
            return out
        with np.load(truth_path, allow_pickle=True) as tr:
            if ("case" in d) != ("case" in tr) or ("case" in d and not np.array_equal(d["case"], tr["case"])):
                raise ValueError(f"{npz_path} and {truth_path} hold different cases")
            x, vals = {}, []
            for var in ("u", "v", "T", "RH"):
                if var in d and var in tr:
                    y, e = tr[var], d[var]
                    ok = np.isfinite(y)
                    bad = ~np.isfinite(e).all(axis=1) & ok           # a member without a value where the balloon has one
                    vals.append(NAN if bad.any() else _fair_crps_np(e, y, max_m=CRPS_MEMBERS))
                    x[var] = np.where(ok[:, None], _member_axis(e), np.float32(np.nan))
            out.setdefault("crps", float(np.mean(vals)))
            for k, val in profile_stats(x["u"], x["v"], x["T"]).items():
                out.setdefault(k, val)
    return out


def parse_train_log(log_path: Path) -> dict[str, float]:
    """nan_steps, grad_p99 and peak_vram_gib from the train.py log; NaN for what the log does not say."""
    res = {"nan_steps": NAN, "grad_p99": NAN, "peak_vram_gib": NAN}
    if not log_path.exists():
        return res
    txt = log_path.read_text(encoding="utf-8", errors="replace")
    grads = [float(x) for x in re.findall(r"grad(?:_norm)?[=:\s]+([0-9]+(?:\.[0-9]+)?(?:e[+-]?[0-9]+)?)", txt, flags=re.I)]
    if grads:
        res["nan_steps"] = len(re.findall(r"\b(?:nan|inf)\b", txt, flags=re.IGNORECASE))
        res["grad_p99"] = float(np.percentile(grads, 99))
    vrams = [float(x) for x in re.findall(r"(?:vram|cuda_mem|peak_mem)[=:\s]+([0-9]+(?:\.[0-9]+)?)\s*(?:gib|gb)?", txt, flags=re.I)]
    if vrams:
        res["peak_vram_gib"] = float(max(vrams))
    return res


def assemble_phase0_metrics(
    base_npz: Path,
    arm_npz: Path,
    train_log: Path | None = None,
    truth_npz: Path | None = None,
    overrides: dict | None = None,
    noise_npz: tuple[Path, Path] | None = None,
) -> dict:
    """noise_npz: two trainings of one recipe; their difference in the tail numbers is what the arm must beat."""
    b = _extract_profile_metrics(base_npz, truth_path=truth_npz)
    a = _extract_profile_metrics(arm_npz, truth_path=truth_npz)
    n1, n2 = (_extract_profile_metrics(p, truth_path=truth_npz) for p in noise_npz) if noise_npz else ({}, {})
    tlog = parse_train_log(train_log) if train_log else {}
    metrics = {"delta_crps_pct": 100.0 * (a.get("crps", NAN) / b.get("crps", NAN) - 1.0)}
    for k in ("lam99", "lam995", "ri_hi_shear"):
        metrics[f"baseline_{k}"], metrics[f"after_{k}"] = b.get(k, NAN), a.get(k, NAN)
        metrics[f"{k}_noise"] = abs(n1.get(k, NAN) - n2.get(k, NAN))
    for k in ("nan_steps", "grad_p99", "peak_vram_gib"):
        metrics[k] = tlog.get(k, NAN)
    metrics = {k: round(v, 4) for k, v in metrics.items()}
    if overrides:
        metrics.update(overrides)
    return metrics


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Assemble Phase 0 Track 5B metrics and invoke Downloads gate.")
    ap.add_argument("--diag", required=True, help="Path to dev_diag_report.json")
    ap.add_argument("--base-npz", default="data/kit/rebuild/b5_mr33_siteT10_lw3_onic.npz")
    ap.add_argument("--arm-npz", default="data/kit/rebuild/b5_t5b_dcleo_smoke_s101_onic.npz")
    ap.add_argument("--noise-npz", nargs=2, default=["data/kit/rebuild/b5_mr33_siteT10_lw3.npz", "data/kit/rebuild/b5_mr33_siteT10_lw3_b2.npz"],
                    help="two trainings of one recipe: how far the tail numbers move by chance")
    ap.add_argument("--truth-npz", default="data/kit/rebuild/b5_truth.npz")
    ap.add_argument("--train-log", default="data/kit/v3/q7/p0_t5b_smoke_s101_train.log")
    ap.add_argument("--metrics-out", default="data/kit/v3/q7/p0_t5b_smoke_s101_metrics.json")
    ap.add_argument("--out", required=True, help="Final gate receipt JSON ($OUT.json)")
    ap.add_argument("--downloads-dir", default="", help="Optional override for ~/Downloads (for testing)")
    args = ap.parse_args(argv)

    metrics = assemble_phase0_metrics(
        Path(args.base_npz), Path(args.arm_npz), Path(args.train_log), truth_npz=Path(args.truth_npz),
        noise_npz=tuple(Path(p) for p in args.noise_npz),
    )
    m_out = Path(args.metrics_out)
    m_out.parent.mkdir(parents=True, exist_ok=True)
    m_out.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    gate_script = Path(__file__).resolve().parent / "claude3_downloads_gate.py"
    cmd = [sys.executable, str(gate_script), "--diag", args.diag, "--metrics", str(m_out), "--out", args.out]
    if args.downloads_dir:
        cmd += ["--downloads-dir", args.downloads_dir]
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
