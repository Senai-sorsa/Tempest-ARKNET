"""The five near-ground pairing weights per belt of x10, fitted on all 2019-21 cases (for the judge of s1.207; x10 itself is the out-of-station proof). Usage as x10; writes x11_weights.json beside this file. Order of the pairs as in x10; belts 0-23.5, 23.5-50, 50-91 deg."""
import sys, os, json
F_ = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(F_, "x10_ground_link_pairing.py"), encoding="utf8").read()
s = s.replace("(half != h_) & (bel == b)", "bel == b").replace("for h_ in (0, 1):", "for h_ in (0,):").replace("print(\"weights half\", h_", "print(\"all cases\"")
s = s.replace("'''\nsx = sx.replace(a_", "import json; json.dump(dict(belts=[0, 23.5, 50, 91], weights=GWT[0].tolist()), open(os.path.join(F_, 'x11_weights.json'), 'w'), indent=1); sys.exit()\n'''\nsx = sx.replace(a_", 1); exec(s)
