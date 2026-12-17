"""0oh: StackAtmosphere's opt-in "ztrop" key (GX22le was trained / benched with the <= 2021 tropopause table)."""
import json, os
import numpy as np, pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "models", "global", "bundle_v3_gx22k", "stack.json")
Z = os.path.join(ROOT, "data", "kit", "rebuild", "aud105", "tropo_clim_v1_le2021.npz")
pytestmark = pytest.mark.skipif(not (os.path.exists(SRC) and os.path.exists(Z)), reason="bundle / tropo table not present")


def _eq(a, b):
    return a.keys() == b.keys() and all(np.array_equal(a[k], b[k], equal_nan=True) for k in a)


def test_ztrop_key_opt_in(tmp_path):
    from tempest.output.stack_atmosphere import StackAtmosphere
    base = StackAtmosphere(os.path.dirname(SRC))   # bundle_v3_gx22k: no key, the base bundle's tropo_clim.npz
    assert "ztrop" not in base.cfg
    assert _eq(base.ga.ztab, dict(np.load(os.path.join(ROOT, base.cfg["base_bundle"], "tropo_clim.npz"))))
    cfg = json.load(open(SRC)); cfg["ztrop"] = os.path.relpath(Z, ROOT)
    d = tmp_path / "b"; d.mkdir(); json.dump(cfg, open(d / "stack.json", "w"))
    sa = StackAtmosphere(str(d))
    assert _eq(sa.ga.ztab, dict(np.load(Z))) and not _eq(sa.ga.ztab, base.ga.ztab)


def test_default_is_gx22le():
    """freeze (2026-12-12): the default stack bundle is GX22le with the <= 2021 tropopause table."""
    from tempest.output import stack_atmosphere as SA
    assert os.path.basename(SA.DEFAULT) == "bundle_v3_gx22le"
    cfg = json.load(open(os.path.join(SA.DEFAULT, "stack.json")))
    assert cfg["pt"].endswith("gx22le_s100.pt") and cfg["ztrop"].endswith("tropo_clim_v1_le2021.npz")
