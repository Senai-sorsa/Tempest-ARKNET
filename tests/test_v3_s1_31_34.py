"""V3 s1.31 (F1a fp16 cache), s1.33 (I8b LOO climatology), s1.34 (IGRA bulk-Richardson BLH), s1.36 (kNNDM folds): self-tests."""
import importlib.util
import os

import numpy as np

_D = os.path.join(os.path.dirname(__file__), "..", "scripts", "global")


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(_D, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_f1a_fp16_roundtrip():
    fc = _mod("f1a_cache")
    fc.selftest()
    X = np.array([[[250.0, 320.0], [5.0, -5.0], [0.0, 1.0], [10.0, 0.0], [9.0, 0.5]]], np.float32)
    X16, lnp = fc.to_f16(X)
    assert X16.dtype == np.float16 and lnp.dtype == np.float32
    assert np.array_equal(fc.from_f16(X16, lnp)[:, 4], X[:, 4])


def test_i8b_loo():
    _mod("add_i8b_loo_clim").selftest()


def test_igra_blh():
    _mod("eval_igra_blh").selftest()


def test_knndm_folds():
    _mod("build_knndm_folds").selftest()


def test_bl_score():
    _mod("v3_bl_score").selftest()


def test_grace_templates():
    """s1.61: the Grace sbatch templates parse (bash -n), carry the handoff rules, and every flag they pass exists in --help."""
    import re, subprocess, sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cmds = {"v3_grace_gx22le.slurm": [sys.executable, "-m", "tempest.generator.train", "--help"],
            "v3_grace_f1a.slurm": [sys.executable, os.path.join(root, "scripts", "global", "f1a_train.py"), "--help"],
            "v3_grace_smoke.slurm": [sys.executable, "-m", "tempest.generator.train", "--help"]}
    for name, helpcmd in cmds.items():
        f = os.path.join(root, "scripts", "global", name)
        assert subprocess.run(["bash", "-n", f]).returncode == 0
        s = open(f, encoding="utf-8").read()
        assert "--account" not in s and "--partition=cpu" not in s and "--signal=USR1@300" in s
        for k in ("PIP_NO_INDEX=1", "HF_HUB_OFFLINE=1", "PYTHONHASHSEED=0", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
            assert k in s, (name, k)
        h = subprocess.run(helpcmd, cwd=root, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": root}).stdout
        body = "\n".join(l for l in s.splitlines() if not l.lstrip().startswith("#"))
        used = set(re.findall(r"(?<![\w])(--[a-z][a-z0-9-]+)", body)) - {"--query-gpu", "--format", "--help"}
        missing = sorted(u for u in used if u not in h)
        assert not missing, (name, missing)


def test_check_payload():
    _mod("v3_check_payload").selftest()
