"""GX14: init_widen keeps the start model's output exactly (new input columns start at weight 0) and refuses other shape changes."""
import pytest
import torch

from tempest.generator.model import make_generator
from tempest.generator.train import DEFAULTS, widen_state


def test_widen_is_exact():
    torch.manual_seed(0)
    old = make_generator("mlp", 10, 5, 8, 32, 2, linear_cols=[2, 3])
    new = make_generator("mlp", 13, 5, 8, 32, 2, linear_cols=[2, 3])
    torch.nn.init.normal_(old.slope[-1].weight)   # make the straight-line path live too
    new.load_state_dict(widen_state(old.state_dict(), new.state_dict(), len(new.keep_cols) - 3))
    old.eval(), new.eval()
    c, eps = torch.randn(4, 10), torch.randn(12, 8)
    a, b = old(c, 3, eps=eps), new(torch.cat([c, torch.randn(4, 3)], 1), 3, eps=eps)
    assert torch.equal(a, b)


def test_widen_refuses_other_layers():
    with pytest.raises(ValueError):
        widen_state({"head.1.weight": torch.zeros(5, 3)}, {"head.1.weight": torch.zeros(5, 4)}, 0)


def test_default_off():
    assert DEFAULTS["init_widen"] is False
