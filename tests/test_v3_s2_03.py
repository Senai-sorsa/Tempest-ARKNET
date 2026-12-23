"""V3 s2.03: opt-in static INT8 export (tempest.export_onnx.quantise_static) on a toy graph; the default export path is unchanged."""
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
torch = pytest.importorskip("torch")
pytest.importorskip("onnxruntime.quantization")


class Toy(torch.nn.Module):
    def __init__(self):
        super().__init__()
        torch.manual_seed(0)
        self.a, self.b, self.c = torch.nn.Linear(6, 64), torch.nn.Linear(64, 64), torch.nn.Linear(64, 5)

    def forward(self, cond, eps, chi):
        h = torch.relu(self.a(torch.cat([cond, eps[:, :2]], 1) * chi[:, :1]))
        return self.c(torch.relu(self.b(h)))


def test_quantise_static_close_and_batch_independent(tmp_path):
    import onnx

    from tempest import export_onnx as E
    from tempest.runtime.onnx import session
    f32 = str(tmp_path / "generator_fp32.onnx")
    ex = (torch.zeros(8, 4), torch.zeros(8, 3), torch.ones(8, 1))
    torch.onnx.export(Toy().eval(), ex, f32, input_names=["cond", "eps", "chi"], output_names=["raw"], opset_version=17, dynamo=False,
                      dynamic_axes={k: {0: "n"} for k in ("cond", "eps", "chi", "raw")})
    rng = np.random.default_rng(0)
    feed = {"cond": rng.standard_normal((1024, 4)).astype(np.float32), "eps": rng.standard_normal((1024, 3)).astype(np.float32),
            "chi": np.ones((1024, 1), np.float32)}
    p = E.quantise_static(f32, str(tmp_path), feed)
    assert p.endswith("generator_int8_static.onnx") and os.path.exists(p)
    g = onnx.load(p).graph
    assert any(n.op_type == "QuantizeLinear" for n in g.node)
    last = E._last_products(f32)
    assert last and all(not n.name.startswith(last[0] + "_quant") for n in g.node)   # the last product stays FP32
    s32, s8 = session(f32, 1), session(p, 1)
    big = {k: v[:512] for k, v in feed.items()}
    y32, y8 = s32.run(None, big)[0], s8.run(None, big)[0]
    assert np.abs(y8 - y32).max() < 0.05 * np.ptp(y32)       # INT8 error small against the output range (seen ~0.02)
    small = s8.run(None, {k: v[:7] for k, v in big.items()})[0]
    assert np.array_equal(small, y8[:7])                      # fixed scales: a row does not depend on its batch


def test_int8_static_flag_is_opt_in():
    src = open(os.path.join(ROOT, "tempest", "export_onnx.py"), encoding="utf-8").read()
    assert '"--int8-static", action="store_true"' in src and "if a.int8_static:" in src


def test_s203_script_selfcheck():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "global", "v3_s203_static_int8.py"), "--selfcheck"],
                       cwd=ROOT, capture_output=True, text=True, timeout=300, env=dict(os.environ, PYTHONPATH=ROOT))
    assert r.returncode == 0 and "selfcheck ok" in r.stdout, r.stderr[-2000:]
