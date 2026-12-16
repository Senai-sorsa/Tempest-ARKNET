"""T8b (New_Plan T8): score arms with and without GRUAN balloon measurement noise (obs_noise.py files PREFIX_ARM) - DEV 2022-23.
Each table compares the arms at one noise setting against the first arm at that setting; the same noise draw goes into every arm.
    python scripts/global/t8_score.py BASE ARM [ARM ...] -- PREFIX [PREFIX ...]    # 'clean' = the files without noise
"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB, rebuild_exp as RE


def names(arms, prefix):
    """-> bench file names for ARMS at noise PREFIX ('clean' = unchanged)."""
    return {a: a if prefix == "clean" else f"{prefix}_{a}" for a in arms}


if __name__ == "__main__":
    assert names(["a", "b"], "clean") == {"a": "a", "b": "b"} and names(["a"], "t8T") == {"a": "t8T_a"}
    i = sys.argv.index("--")
    arms, prefixes = sys.argv[1:i], sys.argv[i + 1:]
    c, y, m, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy()
    for p in prefixes:
        mods = {a: RB.load_model(f, c) for a, f in names(arms, p).items()}
        RE.report(f"T8 noise {p}: vs {arms[0]} - DEV 2022-23", mods, y, dev, c.station.to_numpy(), base=arms[0], tw=True)
