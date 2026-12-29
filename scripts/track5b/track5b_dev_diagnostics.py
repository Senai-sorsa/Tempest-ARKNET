#!/usr/bin/env python3
"""
Track 5B Read-Only DEV Diagnostic Suite (Tempest-ARKNET — v1.1 Cycle 2)
=======================================================================
Measures real DEV-split (<= 2021) empirical ground truth and baseline errors
BEFORE tuning or deploying Track 5B contingency fixes:
  1. Empirical Hill tail index xi(z) by vertical level
  2. Upper-tail dependence lambda_U(0.95, 0.99, 0.995) across vertical lags
  3. Pole-free Richardson stability margin M = dT/dh - 0.25 * S^2 & high-shear rate
  4. Vertical dipole correlation, 0-1 km inversion recall, dry-slot bimodality
  5. Full-ensemble chunk-averaged Fair CRPS decomposition (bulk vs. top-1% vs. vdiff)
  6. Deterministic machine-readable `recommended_fixes` dict for Claude Code

Enforces hard `>= 2024` data-leakage guardrail (DEV max_year <= 2021).
"""

from __future__ import annotations

import argparse
import json
import os
from typing import Dict, Optional, Tuple

import numpy as np


def _load_array(path: str, pt_key: Optional[str] = None) -> np.ndarray:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".npy":
        return np.asarray(np.load(path), dtype=np.float32)
    if ext == ".npz":
        d = np.load(path)
        key = pt_key if (pt_key and pt_key in d) else list(d.keys())[0]
        return np.asarray(d[key], dtype=np.float32)
    if ext in (".pt", ".pth"):
        import torch
        obj = torch.load(path, map_location="cpu", weights_only=True)
        if isinstance(obj, dict):
            obj = obj[pt_key] if (pt_key and pt_key in obj) else next(iter(obj.values()))
        return obj.detach().cpu().numpy().astype(np.float32)
    raise ValueError(f"Unsupported array extension: {ext}")


def _broadcast_mask(mask: Optional[np.ndarray], target_shape: Tuple[int, ...]) -> Optional[np.ndarray]:
    if mask is None:
        return None
    m = np.asarray(mask, dtype=np.float32)
    m = np.where(np.isfinite(m), (m > 0.5).astype(np.float32), 0.0)
    if m.ndim == 1 and m.shape[0] == target_shape[-1]:
        return np.broadcast_to(m.reshape((1,) * (len(target_shape) - 1) + (m.shape[0],)), target_shape)
    if m.shape == target_shape:
        return m
    raise ValueError(f"top_mask shape {m.shape} incompatible with target shape {target_shape}")


def detect_layout(D: int, forced: str = "auto") -> Tuple[str, Dict[str, slice]]:
    if forced == "arknet179" or (forced == "auto" and D == 179):
        return "arknet179", {
            "u": slice(0, 44),
            "v": slice(44, 88),
            "T": slice(88, 132),
            "RH": slice(132, 176),
            "sfc": slice(176, 179),
        }
    if forced == "l256_uvt" or (forced == "auto" and D == 768):
        return "l256_uvt", {"u": slice(0, 256), "v": slice(256, 512), "T": slice(512, 768)}
    if forced == "t4_synth":
        return "t4_synth", {
            "u": slice(0, 45), "v": slice(45, 90), "T": slice(90, 135),
            "w": slice(135, 157), "RH": slice(157, 179),
        }
    return "generic", {"u": slice(0, D)}


def hill_tail_index(x: np.ndarray, k_frac: float = 0.05) -> np.ndarray:
    N, L = x.shape
    k = max(5, min(int(round(k_frac * N)), N - 2))
    med = np.median(x, axis=0, keepdims=True)
    ax = np.abs(x - med) + 1e-8
    part = np.sort(ax, axis=0)
    top_k = part[-k:, :]
    thresh = part[-k - 1 : -k, :]
    xi = np.mean(np.log(top_k / np.maximum(thresh, 1e-8)), axis=0)
    return np.clip(xi, 0.0, 2.0)


def empirical_lambda_u(a: np.ndarray, b: np.ndarray, qs=(0.95, 0.99, 0.995)) -> Dict[str, float]:
    a_f = a.reshape(-1)
    b_f = b.reshape(-1)
    ra = (np.argsort(np.argsort(a_f)) + 0.5) / len(a_f)
    rb = (np.argsort(np.argsort(b_f)) + 0.5) / len(b_f)
    out = {}
    for q in qs:
        mask = ra > q
        denom = int(mask.sum())
        out[f"q{int(round(q * 1000)):03d}"] = float(np.mean(rb[mask] > q)) if denom > 0 else float("nan")
    return out


def chunked_fair_crps(obs: np.ndarray, gen: np.ndarray, m_chunk: int = 64) -> np.ndarray:
    """Memory-safe unbiased Fair CRPS averaged across ALL chunks of m (S5 DEF-04)."""
    N, m, D = gen.shape
    acc = np.zeros((N, D), dtype=np.float64)
    n_chunks = 0
    for start in range(0, m, m_chunk):
        g = gen[:, start:start + m_chunk, :]
        mc = g.shape[1]
        if mc < 2:
            continue
        t1 = np.mean(np.abs(g - obs[:, None, :]), axis=1)
        gs = np.sort(g, axis=1)
        idx = np.arange(mc, dtype=np.float32)
        weights = (2.0 * idx - mc + 1.0)[None, :, None]
        pair_sum = 2.0 * np.sum(weights * gs, axis=1) / (mc * (mc - 1))
        acc += (t1 - 0.5 * pair_sum)
        n_chunks += 1
    return (acc / max(n_chunks, 1)).astype(np.float32)


def compute_diagnostics(
    obs: np.ndarray,
    gen: Optional[np.ndarray],
    layout: str,
    slices: Dict[str, slice],
    heights_m: Optional[np.ndarray],
    top_mask: Optional[np.ndarray],
    m_chunk: int = 64,
    ri_crit: float = 0.25,
    target_is_diff: bool = False,
) -> Dict[str, object]:
    N, D = obs.shape
    tm = _broadcast_mask(top_mask, (N, D))
    metrics: Dict[str, object] = {}

    u_obs = obs[:, slices["u"]]
    L = u_obs.shape[1]
    if heights_m is not None:
        if len(heights_m) != L:
            raise ValueError(f"--heights-path length {len(heights_m)} != profile length L={L}")
        dh = np.clip(np.diff(heights_m.astype(np.float32)), 1e-3, None)
        spacing_mode = "nonuniform_heights"
    else:
        dh = np.ones(max(L - 1, 1), dtype=np.float32)
        spacing_mode = "uniform_fallback"

    xi_u = hill_tail_index(u_obs)
    metrics["xi_u"] = {
        "mean": float(np.mean(xi_u)),
        "p10": float(np.percentile(xi_u, 10)),
        "p90": float(np.percentile(xi_u, 90)),
        "max": float(np.max(xi_u)),
    }

    metrics["lambda_u_obs_lag1"] = empirical_lambda_u(np.abs(u_obs[:, :-1]), np.abs(u_obs[:, 1:]))
    if L > 16:
        metrics["lambda_u_obs_lag16"] = empirical_lambda_u(np.abs(u_obs[:, :-16]), np.abs(u_obs[:, 16:]))

    if "v" in slices and "T" in slices:
        v_obs = obs[:, slices["v"]]
        T_obs = obs[:, slices["T"]]
        du = np.diff(u_obs, axis=1) / dh[None, :]
        dv = np.diff(v_obs, axis=1) / dh[None, :]
        dT = (T_obs[:, 1:] if target_is_diff else np.diff(T_obs, axis=1)) / dh[None, :]
        S2 = du ** 2 + dv ** 2
        M_obs = dT - ri_crit * S2
        q95_s2 = float(np.percentile(S2, 95))
        hi_mask = S2 > q95_s2
        metrics["ri_margin_obs"] = {
            "all_unstable_rate": float(np.mean(M_obs < 0.0)),
            "hi_shear_unstable_rate": float(np.mean(M_obs[hi_mask] < 0.0)) if np.any(hi_mask) else 0.0,
            "margin_p05": float(np.percentile(M_obs, 5)),
            "s2_q95": q95_s2,
            "target_is_diff": target_is_diff,
        }
        T_prof = np.cumsum(T_obs, axis=1) if target_is_diff else T_obs
        mid = L // 2
        t_lo = np.mean(T_prof[:, :mid], axis=1)
        t_hi = np.mean(T_prof[:, mid:], axis=1)
        corr = float(np.corrcoef(t_lo, t_hi)[0, 1]) if np.std(t_lo) > 1e-8 and np.std(t_hi) > 1e-8 else 0.0
        metrics["t_dipole_corr_obs"] = corr
        k_sfc = max(2, L // 10)
        metrics["sfc_inversion_rate_obs"] = float(np.mean(dT[:, :k_sfc] > 0.0))

    if "RH" in slices:
        rh = obs[:, slices["RH"]]
        metrics["rh_bimodality_obs"] = {
            "p_dry_lt_010": float(np.mean(rh < 0.10)),
            "p_moist_gt_085": float(np.mean(rh > 0.85)),
            "min": float(np.min(rh)),
            "max": float(np.max(rh)),
        }

    if gen is not None:
        crps_mat = chunked_fair_crps(obs, gen, m_chunk=m_chunk)
        if tm is not None:
            crps_bulk = float(np.sum(crps_mat * tm) / np.maximum(np.sum(tm), 1.0))
        else:
            crps_bulk = float(np.mean(crps_mat))
        row_energy = np.max(np.abs(u_obs), axis=1)
        top1_mask = row_energy >= np.percentile(row_energy, 99)
        if tm is not None:
            crps_top1 = float(np.sum(crps_mat[top1_mask] * tm[top1_mask]) / np.maximum(np.sum(tm[top1_mask]), 1.0))
        else:
            crps_top1 = float(np.mean(crps_mat[top1_mask]))

        du_g = np.diff(gen[:, :, slices["u"]], axis=2) / dh[None, None, :]
        du_o = np.diff(u_obs, axis=1) / dh[None, :]
        vdiff_mat = chunked_fair_crps(du_o, du_g, m_chunk=m_chunk)
        if tm is not None:
            tm_u = tm[:, slices["u"]]
            tm_du = tm_u[:, 1:] * tm_u[:, :-1]
            crps_vdiff = float(np.sum(vdiff_mat * tm_du) / np.maximum(np.sum(tm_du), 1.0))
        else:
            crps_vdiff = float(np.mean(vdiff_mat))

        u_gen = gen[:, :min(gen.shape[1], m_chunk), slices["u"]]
        lam_g = empirical_lambda_u(np.abs(u_gen[:, :, :-1]), np.abs(u_gen[:, :, 1:]))

        metrics["baseline_eval"] = {
            "crps_bulk": crps_bulk,
            "crps_top1pct": crps_top1,
            "top1_to_bulk_ratio": crps_top1 / max(crps_bulk, 1e-8),
            "crps_vdiff_u": crps_vdiff,
            "lambda_u_gen_lag1": lam_g,
        }
        if "v" in slices and "T" in slices:
            v_g = gen[:, :min(gen.shape[1], m_chunk), slices["v"]]
            T_g = gen[:, :min(gen.shape[1], m_chunk), slices["T"]]
            du_s = np.diff(u_gen, axis=2) / dh[None, None, :]
            dv_s = np.diff(v_g, axis=2) / dh[None, None, :]
            dT_s = (T_g[:, :, 1:] if target_is_diff else np.diff(T_g, axis=2)) / dh[None, None, :]
            S2_s = du_s ** 2 + dv_s ** 2
            M_s = dT_s - ri_crit * S2_s
            hi_s = S2_s > float(np.percentile(S2_s, 95))
            metrics["baseline_eval"]["ri_hi_shear_gen"] = float(np.mean(M_s[hi_s] < 0.0)) if np.any(hi_s) else 0.0

    rec_flags = ["--fix-arknet-contracts", "--fix-prechart-linear-bypass", "--fix-q8-decouple"]
    rec_dict = {
        "use_arknet179_layout": (layout == "arknet179"),
        "enable_dz_scaling": (spacing_mode == "nonuniform_heights"),
        "enable_top_mask": (tm is not None),
        "fix_q8_decouple": True,
        "fix_q8_pcgrad": False,
        "fix_ri_margin": False,
        "fix_vdiff_crps": False,
        "fix_xi_zero_limit": bool(metrics["xi_u"]["p10"] < 0.08),
        "fix_dryslot_bimodal": False,
        "fix_prechart_linear_bypass": True,
        "fix_arknet_contracts": True,
        "chunk_eval_m": 32 if L >= 256 else 64,
    }
    if rec_dict["fix_xi_zero_limit"]:
        rec_flags.append("--fix-xi-zero-limit")
    if "ri_margin_obs" in metrics and "baseline_eval" in metrics:
        ri_obs = metrics["ri_margin_obs"]["hi_shear_unstable_rate"]
        ri_gen = metrics["baseline_eval"].get("ri_hi_shear_gen", 0.0)
        if abs(ri_gen - ri_obs) > 0.05 or ri_gen > 2.0 * max(ri_obs, 0.02):
            rec_dict["fix_ri_margin"] = True
            rec_dict["fix_vdiff_crps"] = True
            rec_flags.extend(["--fix-ri-margin", "--fix-vdiff-crps"])
    if "rh_bimodality_obs" in metrics:
        rh_m = metrics["rh_bimodality_obs"]
        if rh_m["p_dry_lt_010"] > 0.05 and rh_m["p_moist_gt_085"] > 0.05:
            rec_dict["fix_dryslot_bimodal"] = True
            rec_flags.append("--fix-dryslot-bimodal")
    if "baseline_eval" in metrics and metrics["baseline_eval"]["top1_to_bulk_ratio"] > 2.5:
        rec_dict["fix_q8_pcgrad"] = True
        rec_flags.append("--fix-q8-pcgrad")
    rec_dict["cli_flags"] = rec_flags

    return {
        "schema_version": "1.1",
        "layout_detected": layout,
        "shapes": {"obs": list(obs.shape), "gen": list(gen.shape) if gen is not None else None},
        "spacing_mode": spacing_mode,
        "metrics": metrics,
        "recommended_fixes": rec_dict,
    }


def make_synthetic_dev_sample(seed: int = 42, N: int = 400, m: int = 16) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Consistent dh-scaled synthetic arknet179 sample (S5 DEF-01 fixed)."""
    rng = np.random.default_rng(seed)
    L = 44
    z = np.linspace(0.0, 1.0, L, dtype=np.float32) ** 1.35
    dh = np.clip(np.diff(z), 1e-3, None)[None, :]
    # Smooth vertical wind profiles scaled consistently with dh
    du = rng.standard_t(df=4.0, size=(N, L - 1)).astype(np.float32)
    dv = (0.6 * du + 0.8 * rng.standard_t(df=4.0, size=(N, L - 1))).astype(np.float32)
    u = np.concatenate([np.zeros((N, 1), dtype=np.float32), np.cumsum(du * dh, axis=1)], axis=1)
    v = np.concatenate([np.zeros((N, 1), dtype=np.float32), np.cumsum(dv * dh, axis=1)], axis=1)
    S2 = du ** 2 + dv ** 2
    dT_dz = 0.36 * S2 + rng.normal(0.15, 0.08, size=S2.shape).astype(np.float32)
    T = np.concatenate([np.zeros((N, 1), dtype=np.float32), np.cumsum(dT_dz * dh, axis=1)], axis=1)
    mode = rng.random((N, L)) < 0.25
    rh = np.where(mode, rng.beta(1.2, 12.0, size=(N, L)), rng.beta(8.0, 2.0, size=(N, L))).astype(np.float32)
    sfc = rng.normal(0.0, 1.0, size=(N, 3)).astype(np.float32)
    obs = np.concatenate([u, v, T, rh, sfc], axis=1)
    # Noisy Gaussian baseline misses high-shear Ri & tails
    gen = (obs[:, None, :] + rng.normal(0.0, 0.45, size=(N, m, obs.shape[1]))).astype(np.float32)
    gen[:, :, 132:176] = np.clip(gen[:, :, 132:176], 0.0, 1.0)
    return obs, gen, z


def main() -> None:
    ap = argparse.ArgumentParser(description="Track 5B Read-Only DEV Diagnostic Suite")
    ap.add_argument("--obs-path", default=None)
    ap.add_argument("--gen-path", default=None)
    ap.add_argument("--layout", choices=["auto", "arknet179", "l256_uvt", "t4_synth", "generic"], default="auto")
    ap.add_argument("--heights-path", default=None)
    ap.add_argument("--top-mask-path", default=None)
    ap.add_argument("--years-path", default=None)
    ap.add_argument("--pt-key", default=None)
    ap.add_argument("--target-is-diff", action="store_true")
    ap.add_argument("--max-year", type=int, default=2021)
    ap.add_argument("--m-chunk", type=int, default=64)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--allow-synthetic", action="store_true")
    ap.add_argument("--out", default="dev_diag_report.json")
    args = ap.parse_args()

    if args.max_year > 2021:
        raise ValueError(f"DEV leakage guard: --max-year must be <= 2021, got {args.max_year}")

    if args.obs_path is None:
        if not args.allow_synthetic:
            raise ValueError("Missing --obs-path (pass --allow-synthetic only for self-test).")
        obs, gen, heights = make_synthetic_dev_sample(seed=args.seed)
        top_mask = None
        leak_info = {"passed": True, "max_year_seen": None, "max_year_allowed": args.max_year, "synthetic": True}
    else:
        if args.years_path is None:
            raise ValueError("Leakage guard: --years-path is required for real data to verify max_year <= 2021.")
        years = _load_array(args.years_path, pt_key=args.pt_key)
        if not np.all(np.isfinite(years)):
            raise ValueError("Leakage guard: non-finite entries in --years-path.")
        max_yr = int(np.max(years))
        if max_yr > args.max_year or max_yr >= 2024:
            raise ValueError(f"LEAKAGE BLOCKED: found year {max_yr} (max allowed {args.max_year}, zero >= 2024).")
        obs = _load_array(args.obs_path, pt_key=args.pt_key)
        gen = _load_array(args.gen_path, pt_key=args.pt_key) if args.gen_path else None
        heights = _load_array(args.heights_path, pt_key=args.pt_key) if args.heights_path else None
        top_mask = _load_array(args.top_mask_path, pt_key=args.pt_key) if args.top_mask_path else None
        leak_info = {"passed": True, "max_year_seen": max_yr, "max_year_allowed": args.max_year, "synthetic": False}

    layout, slices = detect_layout(obs.shape[1], forced=args.layout)
    report = compute_diagnostics(
        obs=obs, gen=gen, layout=layout, slices=slices,
        heights_m=heights, top_mask=top_mask, m_chunk=args.m_chunk,
        target_is_diff=args.target_is_diff,
    )
    report["leakage_check"] = leak_info

    with open(args.out, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()