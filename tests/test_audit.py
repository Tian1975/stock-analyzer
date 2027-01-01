import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import audit_comu as a  # noqa: E402
import audit_tecnic  # noqa: E402
import audit_top10  # noqa: E402


def synthetic(n_days=900, n=60, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n_days)
    steps = rng.normal(0, 0.01, (n_days, n))
    return pd.DataFrame(100 * np.exp(steps.cumsum(axis=0)), index=idx, columns=[f"T{i:02d}" for i in range(n)])


def test_calendari_sense_solapar_ni_mirar_el_futur():
    sessions = pd.bdate_range("2026-07-14", periods=70)
    days = [str(d.date()) for d in sessions]
    plan = audit_top10.schedule(sessions, days, 21)
    assert len(plan) == 3
    for signal, entry, exit_ in plan:
        assert pd.Timestamp(signal) < sessions[entry] and exit_ - entry == 21
    assert all(x[2] == y[1] for x, y in zip(plan, plan[1:]))


def test_diferencia_i_cost():
    prices = pd.DataFrame({f"T{i:02d}": [100.0, 110.0 if i < 10 else 100.0] for i in range(20)},
                          index=pd.bdate_range("2026-01-01", periods=2))
    values = pd.Series({f"T{i:02d}": -i for i in range(20)}, dtype=float)
    p = a.period_result(prices, values, 0, 1)
    assert p["top10"] == pytest.approx(0.10) and p["mitjana"] == pytest.approx(0.05)
    assert a.summarize([p], 0.005, 0.95)["mitjana"] == pytest.approx(0.045)


@pytest.mark.parametrize("conf, df, expected", [(0.95, 4, 2.776), (0.95, 15, 2.131), (0.975, 9, 2.685)])
def test_t_de_student(conf, df, expected):
    assert a.t_critical(conf, df) == pytest.approx(expected, abs=0.01)


def test_el_futur_no_canvia_els_senyals():
    raw = synthetic()
    day = raw.index[600]
    changed = raw.copy()
    changed.iloc[601:] *= 5
    one, two = (audit_tecnic.signals_on((r[day - pd.DateOffset(years=2):day], day)) for r in (raw, changed))
    pd.testing.assert_frame_equal(one, two)


def test_amb_preus_a_l_atzar_no_troba_res():
    result = audit_tecnic.measure(synthetic(), 300, 899)["1 mes"]["senyals"]["tecnic"]["0.005"]
    assert result["n"] == 28 and result["min"] < 0


def test_neteja_de_salts():
    s = pd.Series([1.0, 1.1, 50.0, 51.0, -1.0, 52.0], index=pd.bdate_range("2020-01-01", periods=6))
    assert list(audit_tecnic.clean(s)) == [50.0, 51.0, 52.0]
