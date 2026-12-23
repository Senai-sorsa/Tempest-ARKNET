"""Fits for plan row s1.174. Fit rows: train stations 1991-2014 only. Usage: a_fit.py <seed...>. Saves nets in QB (outside the repo).
Arms: q2same (as shipped: 30 and 50 hPa, launch month) = the reference; q2prev; q7 (seven raw levels everywhere, last month: the version with the harm);
fade7 = arm 1; fade7s = arm 1 with the shipped pair left at the launch month (added after the first judging, because fade7 also moved that pair by a month); phasefade, phase2 = arm 2 with and without the fade; trop30 = q7 trained on rows within 30 degrees only, for the blend of arm 3 (b_judge.py).
PASS (written before the first run; b_judge.py applies it): 3 seeds together, 2015-21, train stations: tropical (<= 20 deg) u at 27-34 km at least 5 % better CRPS than q2same, month interval below 0;
tropical u 19-26 km, tropical T and v, and u, v, T in 20-55 and above 55 deg all no more than 1 % worse. KILL: anything in 20-55 more than 1 % worse, or tropical gain under 2 %. 2022-23 look only."""
from q import *
if __name__ == "__main__":
    X, Y = xy(tr); print("fit rows", len(tr), "within 30 deg", (LA[tr] <= 30).sum(), "| two patterns hold", EV[:3].round(3), flush=True)
    for s in map(int, sys.argv[1:]):
        for a in ("q2same", "fade7", "trop30", "q7", "phasefade", "phase2", "q2prev", "fade7s"):
            f = os.path.join(QB, f"n_{a}_{s}.pt")
            if os.path.exists(f): continue
            t0 = time.time(); m = LA[tr] <= 30 if a == "trop30" else np.ones(len(tr), bool); p = fit(inp(a, X, tr)[m], Y[m], seed=s); save(p, f); print(a, s, f"{time.time()-t0:.0f}s", flush=True)
