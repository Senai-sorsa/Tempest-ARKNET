p="g2_prep.py"; s=open(p,encoding="utf-8").read()
s=s.replace('''Row building is rockets() of scripts_main/rocket_wind.py (main session), members() is the text of g0_prep.py; both unchanged."""''','''Row building is rockets() of scripts_main/rocket_wind.py (main session) with one repair: its ln p at 34 km is ln(hPa), the net was trained on ln(Pa)
(g2_check.py), so ln 100 is added; ln p is then held within 0.15 of the station-month median and T within 40 K of the F1a climatology (bad cards)."""''')
s=s.replace("d = rockets(); o","""d = rockets(); lp = d["X"][:, 4, 0] + np.log(100.0)
for s in np.unique(d["st"]):
    for m in range(12):
        g = (d["st"] == s) & (d["month"] == m)
        if g.any(): c = np.median(lp[g]); lp[g] = np.clip(lp[g], c - .15, c + .15)
assert 6.0 < np.median(lp) < 7.0
d["X"][:, 4] = lp[:, None]; c = uf._clim_cols(uf.load()["clim"], d["lat"], d["month"])
d["X"][:, 0, :9] = np.clip(d["X"][:, 0, :9], c[:, 0, :9] - 40, c[:, 0, :9] + 40)
o""")
open(p,"w",encoding="utf-8").write(s)
