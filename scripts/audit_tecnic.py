"""Prova B: només senyals tècnics, amb tots els anys de preus disponibles.
Regles fixades a docs/prova_encert.md. Escriu reports/encert_tecnic_<fase>.json
i, un cop fetes les dues fases, reports/encert_tecnic.md.

Ús: python scripts/audit_tecnic.py desenvolupament [--preus CARPETA]
    python scripts/audit_tecnic.py reserva         [--preus CARPETA]

Els preus (Yahoo) es desen a CARPETA, fora del repo.
"""
import argparse
import json
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
import requests

import audit_comu as a
from universe import ALL_TICKERS

REPORTS = a.BASE_DIR / "reports"
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}"
END = "2026-12-30"
RESERVE_START = "2022-01-01"
MIN_COMPANIES, MIN_SESSIONS, MAX_JUMP = 50, 200, 3
STEP = 21
HORIZONS = {"1 mes": 21, "6 mesos": 126}
SIGNALS = ("tecnic", "momentum", "tendencia")
CONFIDENCE = 0.975


def load_prices(folder: Path) -> pd.DataFrame:
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for ticker in ALL_TICKERS:
        path = folder / f"{ticker}.json"
        if not path.exists():
            resp = requests.get(URL.format(ticker), timeout=30, headers={"User-Agent": "Mozilla/5.0"},
                                params={"period1": 0, "period2": 1798761600, "interval": "1d"})
            resp.raise_for_status()
            path.write_text(resp.text)
            time.sleep(0.5)
        r = json.loads(path.read_text())["chart"]["result"][0]
        dates = pd.to_datetime([t + r["meta"]["gmtoffset"] for t in r["timestamp"]], unit="s").normalize()
        s = pd.Series(r["indicators"]["adjclose"][0]["adjclose"], index=dates, dtype=float)
        out[ticker] = clean(s[~s.index.duplicated(keep="last")])
    return pd.DataFrame(out).sort_index()[:END]


def clean(s: pd.Series) -> pd.Series:
    s = s[s > 0]
    ratio = s / s.shift(1)
    jumps = ratio.index[(ratio > MAX_JUMP) | (ratio < 1 / MAX_JUMP)]
    return s[jumps[-1]:] if len(jumps) else s


def signals_on(args) -> pd.DataFrame:
    """Senyals amb els 2 anys de preus fins a `day`, com a producció."""
    window, day = args
    ind = {}
    for ticker in window.columns:
        s = window[ticker].dropna()
        if len(s) < MIN_SESSIONS:
            continue
        # A base 100: els indicadors arrodoneixen a 4 decimals i els preus
        # ajustats antics poden ser de cèntims.
        v = (s / s.iloc[-1] * 100).tolist()
        ind[ticker] = a.indicators.compute_indicators_for_ticker({
            "ticker": ticker, "prices": {"dates": [d.strftime("%Y-%m-%d") for d in s.index], "open": v,
                                         "high": v, "low": v, "close": v, "volume": [0] * len(v)}})
    if not ind:
        return pd.DataFrame(columns=SIGNALS)
    sub = a.score.compute_subscores(a.score.build_dataframe(ind, {}))
    w = a.score.HORIZON_WEIGHTS["mid_term"]
    return pd.DataFrame({
        "tecnic": (w["trend"] * sub["trend"] + w["momentum"] * sub["momentum"]) / (w["trend"] + w["momentum"]),
        "momentum": sub["momentum"], "tendencia": sub["trend"]})


def measure(raw: pd.DataFrame, first: int, last: int) -> dict:
    """Prova entre les sessions `first` (primer senyal) i `last` (última venda)."""
    prices = a.sessions_only(raw)
    points = list(range(first, last - STEP, STEP))
    jobs = [(raw[prices.index[i] - pd.DateOffset(years=2):prices.index[i]], prices.index[i]) for i in points]
    with ProcessPoolExecutor() as pool:
        signals = dict(zip(points, pool.map(signals_on, jobs, chunksize=4)))
    out = {}
    for name, h in HORIZONS.items():
        def run(signal, offset=0):
            return [a.period_result(prices, signals[i][signal], i + 1, i + 1 + h)
                    for i in range(first + offset, last - h, h)]
        out[name] = {"senyals": {}, "periodes": run("tecnic")}
        for signal in SIGNALS:
            out[name]["senyals"][signal] = {str(c): a.summarize(run(signal), c, CONFIDENCE) for c in a.COSTS}
        if h > STEP:
            out[name]["altres_inicis"] = [a.summarize(run("tecnic", o), a.COSTS[0], CONFIDENCE)["mitjana"]
                                          for o in range(0, h, STEP)]
    return out


def verdict(dev: dict, res: dict) -> str:
    if res["max"] is not None and res["max"] < 0:
        return "VA EN CONTRA"
    if dev["min"] is not None and dev["min"] > 0:
        if res["min"] is not None and res["min"] > 0:
            return "ENCERTA"
        if res["mitjana"] is not None and res["mitjana"] > 0:
            return "INDICI"
    return "NO DEMOSTRAT"


def write_report(dev: dict, res: dict):
    names = {"tecnic": "**Tècnic (decideix)**", "momentum": "Momentum sol", "tendencia": "Tendència sola"}
    lines = ["# Prova B: encerten els senyals tècnics?", "", "Regles: `docs/prova_encert.md`.", "",
             "> ⚠️ **Biaix:** les 110 empreses s'han triat avui, sabent que han arribat a ser grans. "
             "Els resultats poden sortir millor del que haurien estat, també a la reserva.", ""]
    for h in HORIZONS:
        main_ = [x[h]["senyals"]["tecnic"][str(a.COSTS[0])] for x in (dev, res)]
        lines += [f"## {h}: {verdict(*main_)}", ""]
        for title, data in (("Desenvolupament", dev), ("Reserva", res)):
            p = data[h]["periodes"]
            lines += [f"### {title} ({p[0]['compra']} a {p[-1]['venda']})", "",
                      "| Senyal i cost | Períodes | Diferència mitjana | Interval 97,5% | Guanyats |", "|---|---|---|---|---|"]
            lines += [a.row(f"{names[s]}, {a.pct(c)[1:]}", data[h]["senyals"][s][str(c)]) for s in SIGNALS for c in a.COSTS]
            if "altres_inicis" in data[h]:
                lines += ["", "Mitjana segons el mes d'inici (informatiu): "
                          + " · ".join(a.pct(v) for v in data[h]["altres_inicis"])]
            lines.append("")
    text = "\n".join(lines)
    (REPORTS / "encert_tecnic.md").write_text(text, encoding="utf-8")
    print(text)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fase", choices=["desenvolupament", "reserva"])
    parser.add_argument("--preus", type=Path, default=Path(tempfile.gettempdir()) / "stock-analyzer-preus")
    args = parser.parse_args()
    a.check_engine()
    dev_path = REPORTS / "encert_tecnic_desenvolupament.json"
    if args.fase == "reserva" and not dev_path.exists():
        raise SystemExit("Primer cal fer la fase de desenvolupament.")

    raw = load_prices(args.preus)
    sessions = a.sessions_only(raw).index
    split = int(sessions.searchsorted(pd.Timestamp(RESERVE_START)))
    if args.fase == "desenvolupament":
        # Cap dada de la reserva entra en aquesta fase.
        raw = raw[:sessions[split - 1]]
        prices = a.sessions_only(raw)
        enough = (raw.notna().cumsum() >= MIN_SESSIONS).sum(axis=1).reindex(prices.index) >= MIN_COMPANIES
        result = measure(raw, int(enough.values.argmax()), len(prices) - 1)
        for h in HORIZONS:
            print(h, {s: v[str(a.COSTS[0])] for s, v in result[h]["senyals"].items()})
    else:
        result = measure(raw, split, len(sessions) - 1)
    (REPORTS / f"encert_tecnic_{args.fase}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.fase == "reserva":
        write_report(json.loads(dev_path.read_text(encoding="utf-8")), result)


if __name__ == "__main__":
    main()
