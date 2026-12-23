# V3 s1.134 smoke compare (gemq53): per-member history (train, val) and val_loss of the 250-step runs; old vs old2 = GPU noise
import sys, torch
h = {}
for k in ("old", "old2", "new"):
    try:
        c = torch.load(f"models/rebuild/chk_s1134_{k}.pt", map_location="cpu", weights_only=False)
    except Exception as e:
        print("missing", k, e); sys.exit(2)
    h[k] = [[float(x) for r in m["history"] for x in r[1:]] + [float(m["val_loss"])] for m in c["members"]]
    print(k, h[k])
def gap(a, b):
    return max(abs(p - q) for ma, mb in zip(h[a], h[b]) for p, q in zip(ma, mb))
noise, d = gap("old", "old2"), gap("old", "new")
print("old-old2 max abs", noise, "old-new max abs", d)
print("RESULT", "EQUAL" if d <= max(noise, 1e-6) else "DIFF")
