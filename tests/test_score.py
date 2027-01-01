import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import score  # noqa: E402


def make_indicator(close, histogram):
    return {
        "region": "US", "as_of": "2026-12-30", "last_close": close,
        "sessions_available": 500,
        "trend": {"sma20": close * 0.98, "sma50": close * 0.95, "sma200": close * 0.9},
        "momentum": {
            "rsi14": 60.0,
            "macd": {"macd": 0.0, "signal": 0.0, "histogram": histogram},
            "return_pct": {"1m": 1.0, "3m": 2.0, "6m": 3.0},
        },
        "volatility": {
            "atr14": close * 0.02, "annualized_volatility_pct": 20.0,
            "week52_position_pct": 80.0,
        },
    }


# --- MACD comparable entre monedes ---

def test_macd_no_depen_de_la_moneda():
    # La mateixa acció cotitzada en dòlars i en wons ha de puntuar igual.
    indicators = {
        "USD": make_indicator(100.0, 0.5),
        "KRW": make_indicator(140000.0, 700.0),
        "ALTRA": make_indicator(100.0, -0.5),
    }
    sub = score.compute_subscores(score.build_dataframe(indicators, {}))
    assert sub.loc["USD", "momentum"] == pytest.approx(sub.loc["KRW", "momentum"])


def test_macd_ordena_per_impuls_relatiu():
    # 100 wons sobre 140.000 és menys impuls que 1 dòlar sobre 100.
    indicators = {
        "USD": make_indicator(100.0, 1.0),
        "KRW": make_indicator(140000.0, 100.0),
    }
    sub = score.compute_subscores(score.build_dataframe(indicators, {}))
    assert sub.loc["USD", "momentum"] > sub.loc["KRW", "momentum"]


def test_la_versio_del_motor_queda_a_l_historial(tmp_path, monkeypatch):
    indicators_path = tmp_path / "indicators.json"
    indicators_path.write_text(json.dumps({"data": {"AAA": make_indicator(100.0, 0.5)}}))
    (tmp_path / "raw").mkdir()
    monkeypatch.setattr(score, "INDICATORS_PATH", indicators_path)
    monkeypatch.setattr(score, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(score, "OUTPUT_PATH", tmp_path / "scores.json")
    monkeypatch.setattr(score, "HISTORY_DIR", tmp_path / "history")

    score.main()

    snapshots = list((tmp_path / "history").glob("*.json"))
    assert len(snapshots) == 1
    assert json.loads(snapshots[0].read_text())["score_version"] == score.SCORE_VERSION == "1.1.0"


# --- "Beneficis creixent" en percentatge ---

@pytest.mark.parametrize("growth, expected", [(0.219, "+21.9%"), (-0.05, "-5.0%"), (None, "—")])
def test_beneficis_creixent_es_mostra_en_percentatge(growth, expected):
    fundamentals = {"AAA": {"earnings_growth": growth}}
    df = score.build_dataframe({"AAA": make_indicator(100.0, 0.5)}, fundamentals)
    sub = score.compute_subscores(df)
    checklist = score.build_checklist(sub.loc["AAA"], df.loc["AAA"])
    item = [i for i in checklist["items"] if i["key"] == "earnings_growing"][0]
    assert item["detail"] == expected
