"""The diagnosis sees only sensors and the past, and stays harmless when something is missing. Run: python -m pytest tests/test_feature_isolation.py"""
import inspect
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
import diagnosis  # noqa: E402
import train  # noqa: E402
from diagnosis import CLASSES, FEATURES, HISTORY, SIGNALS, Diagnoser, features  # noqa: E402


def test_no_input_comes_from_the_simulator():
    used = set(inspect.signature(diagnosis.signals).parameters)
    assert used == {"seen", "ref", "n"}  # sensor readings, commissioning values, run index
    hidden = ("rpm", "torque", "head", "prime", "level", "onset", "label", "case", "seed", "pump")
    assert not [f for f in FEATURES if any(h in f for h in hidden)]
    source = inspect.getsource(diagnosis.signals)
    assert not [h for h in ("rpm", "torque", "prime", "onset", "case") if f'"{h}"' in source]


def test_later_windows_do_not_change_earlier_features():
    rng = np.random.default_rng(0)
    x = rng.normal(1, .1, (20, len(SIGNALS)))
    changed = x.copy()
    changed[10:] = 99
    for end in range(HISTORY, 11):
        assert np.array_equal(features(x[end - HISTORY:end]), features(changed[end - HISTORY:end]))


def test_features_of_a_known_ramp():
    x = np.tile(np.arange(HISTORY)[:, None] * 2., (1, len(SIGNALS)))
    f = features(x).reshape(len(SIGNALS), 3)
    assert np.allclose(f, [4, 2, 8])


def test_no_pump_is_in_two_splits():
    _, _, d, _ = train.make_set()
    assert d.groupby("pump").split.nunique().max() == 1
    assert d.groupby("split").pump.nunique().to_dict() == train.SPLIT["pumps"]
    assert not d.noise_seed.duplicated().any()


def test_without_a_model_there_is_no_advice(tmp_path):
    assert Diagnoser(tmp_path / "absent.json")(np.zeros(len(FEATURES))) is None
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps({"features": ["something else"]}))
    assert Diagnoser(broken)(np.zeros(len(FEATURES))) is None


@pytest.mark.skipif(not diagnosis.MODEL.exists(), reason="train it first: python sim/train.py fit")
def test_strange_input_is_unknown():
    d = Diagnoser()
    normal = d.mean.copy()
    assert d(normal)[0] in (*CLASSES, "UNKNOWN")
    for strange in (np.nan, 1e6, -1e6):
        x = normal.copy()
        x[0] = strange
        assert d(x) == ("UNKNOWN", 0.)
    assert np.allclose(d.shares(np.stack([normal, normal])).sum(1), 1)
