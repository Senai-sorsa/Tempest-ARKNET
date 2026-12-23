"""x8 (loads that need wind and density together, same rule) with the pairing of x10 (near-ground term) in place of x3. Usage as x8."""
import os
F_ = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(F_, "x8_loads_after_pairing.py"), encoding="utf8").read()
assert s.count('"x3_pair_columns.py"') == 1; exec(s.replace('"x3_pair_columns.py"', '"x10_ground_link_pairing.py"'))
