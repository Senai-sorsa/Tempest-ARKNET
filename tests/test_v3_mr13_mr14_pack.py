"""mr.13: which products stay FP32. mr.14: the packed climatology table."""
import numpy as np
import pytest
from tempest.geo import clim_global as CG, clim_pack as CP

GRIDS = ("mu_grid", "mu_m0_grid", "logvar_grid", "logvar_m0_grid")


def table(seed=0):
    g = np.random.default_rng(seed); sh = dict(mu_grid=(7, 12, 3, 4), logvar_grid=(7, 12, 3, 4), mu_m0_grid=(7, 12, 5), logvar_m0_grid=(7, 12, 5))
    return {k: g.normal(size=s).astype(np.float16) for k, s in sh.items()} | dict(names=np.array(["a", "b"]), first=1991, last=2021)


def test_round_trip_within_half_a_step(tmp_path):
    t = table(); p = CP.pack(t); np.savez_compressed(tmp_path / "p.npz", **p); r = CG.load(str(tmp_path / "p.npz"))
    assert set(r) == set(t) and int(r["last"]) == 2021 and list(r["names"]) == ["a", "b"]
    for k in GRIDS:
        assert r[k].shape == t[k].shape and r[k].dtype == np.float32
        assert np.abs(r[k] - t[k].astype(float)).max() <= CP.STEP[k] / 2 + 1e-5


def test_an_old_table_loads_unchanged(tmp_path):
    t = table(); np.savez(tmp_path / "t.npz", **t); r = CG.load(str(tmp_path / "t.npz"))
    assert set(r) == set(t) and all(np.array_equal(r[k], t[k]) and r[k].dtype == np.asarray(t[k]).dtype for k in t)


def test_pack_guards():
    p = CP.pack(table())
    with pytest.raises(ValueError, match="already packed"):
        CP.pack(p)
    with pytest.raises(ValueError, match="pack version"):
        CP.unpack(p | {"pack_version": 99})
    t = table(); t["mu_grid"][0, 0, 0, 0] = np.nan
    with pytest.raises(ValueError, match="non-finite"):
        CP.pack(t)
    with pytest.raises(ValueError, match="too fine"):
        CP.pack(table(), dict(CP.STEP, mu_grid=1e-6))


def test_refit_on_its_own_coordinates_is_the_same_fit():
    c = np.random.default_rng(0).normal(size=(60, 5, 20)); e = CG.compress(c, 6)
    r = CG.on_coords(c, {f"mu_{k}": v for k, v in e.items() if isinstance(v, np.ndarray)}, "mu")
    assert np.allclose(r["load"], e["load"], atol=1e-5) and np.allclose(r["m0"], e["m0"], atol=1e-5) and 0 < r["explained"] < 1


@pytest.fixture
def graph(tmp_path):
    """input product -> residual block (two products, skip Add) -> head; and a side head on the same trunk"""
    onnx = pytest.importorskip("onnx"); from onnx import helper as h, numpy_helper as nh
    P = onnx.TensorProto.FLOAT; w = [nh.from_array(np.eye(4, dtype=np.float32), n) for n in ("W0", "W1", "W2", "W3", "W4")]
    n = [h.make_node("MatMul", ["x", "W0"], ["a"], name="/inp/MatMul"), h.make_node("MatMul", ["a", "W1"], ["b"], name="/b/fc1/MatMul"),
         h.make_node("Relu", ["b"], ["c"]), h.make_node("MatMul", ["c", "W2"], ["d"], name="/b/fc2/MatMul"), h.make_node("Add", ["a", "d"], ["e"]),
         h.make_node("MatMul", ["e", "W3"], ["f"], name="/head/MatMul"), h.make_node("MatMul", ["e", "W4"], ["g"], name="/slope/MatMul"), h.make_node("Add", ["f", "g"], ["y"])]
    g = h.make_graph(n, "g", [h.make_tensor_value_info("x", P, [None, 4])], [h.make_tensor_value_info("y", P, [None, 4])], w)
    p = str(tmp_path / "g.onnx"); onnx.save(h.make_model(g, opset_imports=[h.make_opsetid("", 17)]), p); return p


def test_a_residual_block_is_not_a_last_product(graph):
    from tempest import export_onnx as X
    assert sorted(X.fp32_products(graph)) == ["/head/MatMul", "/slope/MatMul"]
    assert X.fp32_products(graph, "head") == ["/head/MatMul"] and X.fp32_products(graph, "none") == []
    with pytest.raises(ValueError, match="one of"):
        X.fp32_products(graph, "nope")


def test_legacy_rule_on_a_block_that_ends_in_the_output(tmp_path):
    """the old rule kept every product with one product-free path to the output, so block products counted as last when a skip Add led there"""
    onnx = pytest.importorskip("onnx"); from onnx import helper as h, numpy_helper as nh
    from tempest import export_onnx as X
    P = onnx.TensorProto.FLOAT; w = [nh.from_array(np.eye(4, dtype=np.float32), n) for n in ("W0", "W1")]
    n = [h.make_node("MatMul", ["x", "W0"], ["a"], name="m0"), h.make_node("MatMul", ["a", "W1"], ["b"], name="m1"), h.make_node("Add", ["a", "b"], ["y"], name="add")]
    p = str(tmp_path / "g.onnx")
    onnx.save(h.make_model(h.make_graph(n, "g", [h.make_tensor_value_info("x", P, [None, 4])], [h.make_tensor_value_info("y", P, [None, 4])], w), opset_imports=[h.make_opsetid("", 17)]), p)
    assert X.fp32_products(p) == ["m1"] and sorted(X.fp32_products(p, "legacy")) == ["m0", "m1"]
