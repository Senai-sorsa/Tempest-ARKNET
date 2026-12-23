"""FR-10 R3-S1 (c) judge: --adjust cards vs the base card (rule in FINISHING_PLAN FR-10). Read-only.
    python data/kit/rebuild/fr10_adj_compare.py <base_tag> <tag> [<tag> ...]"""
import sys
import numpy as np, pandas as pd


def load(tag):
    return pd.read_csv(f"results/realism/fr0_{tag}/card.csv")


def judge(b, c):
    key = ["group", "metric", "band"]
    m = b.merge(c, on=key, suffixes=("_b", "_c"))
    al = m[m.group == "all"]
    lb, lc = np.log(al.value_b.clip(1e-9)), np.log(al.value_c.clip(1e-9))
    chk = {}
    sa = al.metric.str.startswith("superadiab_") & (al.truth_b > 0)
    chk["superadiab halved"] = bool((lc[sa].abs() <= 0.5 * lb[sa].abs() + 1e-12).all())
    day = m[(m.group == "day") & (m.metric == "superadiab_250") & (m.band == "0-1km")]
    chk["day sa250 0-1km >= 0.8"] = bool((day.value_c >= 0.8).all())
    ir = al.metric.str.match(r"^(inversion|Ri<0\.25)_")
    chk["inversion/Ri no worse"] = bool((lc[ir].abs() <= lb[ir].abs() + 0.05).all())
    dt = al.metric.isin(["DT250", "DT500"])
    chk["DT >= base-0.05"] = bool((al.value_c[dt] >= al.value_b[dt] - 0.05).all())
    sc = al.kind_b == "score"
    chk["ES/VS <= +0.5%"] = bool((al.value_c[sc] <= 1.005 * al.value_b[sc]).all())
    inside = int(c[c.group == "all"].inside.fillna(False).astype(bool).sum())
    show = al[sa | ir | dt | sc][["metric", "band", "value_b", "value_c"]]
    return chk, inside, show, day[["value_b", "value_c"]]


if __name__ == "__main__":
    base = load(sys.argv[1])
    print("base inside:", int(base[base.group == "all"].inside.fillna(False).astype(bool).sum()))
    for t in sys.argv[2:]:
        chk, inside, show, day = judge(base, load(t))
        print(f"\n== {t}: inside {inside}  {'PASS' if all(chk.values()) else 'FAIL'}")
        for k, v in chk.items():
            print(f"   {k}: {v}")
        print(show.to_string(index=False, float_format="%.3f"))
        print("   day sa250 0-1km base/new:", day.values.round(3).tolist())
