"""Smoke tests: the notebook runs headless and shows the documented defaults."""
import importlib.util
from pathlib import Path

NB = Path(__file__).resolve().parents[1] / "notebook" / "heat_balance.py"


def _simulate():
    spec = importlib.util.spec_from_file_location("heat_balance", NB)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _, defs = mod.app.run()
    return defs["simulate"]


def test_default_values():
    last = _simulate()(40, 40, 180, 0.15, minutes=90)[-1]
    assert f"{last['t_core']:.2f}" == "37.65"
    assert f"{last['t_skin']:.2f}" == "35.99"


def test_humidity_raises_core():
    sim = _simulate()
    dry = sim(40, 20, 180, 0.15, minutes=90)[-1]["t_core"]
    humid = sim(40, 70, 180, 0.15, minutes=90)[-1]["t_core"]
    assert humid > dry + 1.0


def test_work_rate_raises_core():
    sim = _simulate()
    walk = sim(31, 50, 115, 0.15, minutes=90)[-1]["t_core"]
    hard = sim(31, 50, 400, 0.15, minutes=90)[-1]["t_core"]
    assert hard > walk + 1.0
