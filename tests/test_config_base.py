"""V3 0wi (R5): opt-in `base = "..."` config key in tempest.generator.train.load_config, one level deep, same merge rule as scripts/s25_cfg.py."""
import pathlib
import tomllib

import pytest

from tempest.generator.train import load_config

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_base_delta_equals_full_gx25b_config(tmp_path):
    p = tmp_path / "s200.toml"
    p.write_text('base = "configs/rebuild/gxs_lr4nf4k_s100.toml"\nseed = 200\n', encoding="utf-8")
    want = tomllib.loads((REPO / "configs/rebuild/gxs_lr4nf4k_s200.toml").read_text(encoding="utf-8"))
    got = load_config(str(p))
    assert got == want and list(got) == list(want)


def test_configs_without_base_load_unchanged():
    n = 0
    for f in sorted((REPO / "configs").rglob("*.toml")):
        try:
            raw = tomllib.loads(f.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError):
            continue
        if "base" in raw:
            continue
        assert load_config(str(f)) == raw, f
        n += 1
    assert n > 400


def test_tables_merge_one_level_and_no_chains(tmp_path):
    b = tmp_path / "b.toml"
    b.write_text('lr = 1e-3\nmodel_kw = {d = 64, depth = 3}\n', encoding="utf-8")
    d = tmp_path / "d.toml"
    d.write_text(f'base = "{b.as_posix()}"\nmodel_kw = {{d = 96}}\n', encoding="utf-8")
    assert load_config(str(d)) == {"lr": 1e-3, "model_kw": {"d": 96, "depth": 3}}
    c = tmp_path / "c.toml"
    c.write_text(f'base = "{d.as_posix()}"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="one level"):
        load_config(str(c))
