"""Quick guards on energy and water balance. The full study is sim/verify.py. Run: python -m pytest tests/test_energy_balance.py"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
from verify import measure_cases  # noqa: E402


@pytest.fixture(scope="module")
def measured():
    names = ["start and run", "dip to 30%, contactor re-closes", "phase lost", "suction shut", "water lost and back", "jammed", "switched off"]
    table, failed = measure_cases((names, 2e-4, 2))
    assert not failed and len(table) == len(names)
    return table.set_index("case")


@pytest.mark.parametrize("residual, total", [("shaft_residual_J", "input_J"), ("water_residual_J", "water_work_J"), ("volume_residual_L", "pumped_L")])
def test_nothing_appears_or_disappears(measured, residual, total):
    assert (measured[residual].abs() < .01 * measured[total]).all()


def test_coast_down_uses_only_stored_energy(measured):
    row = measured.loc["switched off"]
    assert row.coast_from_J > 100 and abs(row.coast_residual_J) < .01 * row.coast_from_J
