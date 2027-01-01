"""Prova A: Top 10 de mitjà termini contra la mitjana, amb dades reals.
Regles fixades a docs/prova_encert.md. Només llegeix data/; escriu reports/.

Ús: python scripts/audit_top10.py
"""
import json

import pandas as pd

import audit_comu as a

RAW_HISTORY = a.BASE_DIR / "data" / "history" / "raw"
RAW = a.BASE_DIR / "data" / "raw"
REPORT = a.BASE_DIR / "reports" / "encert_model.md"
START = "2026-07-14"
MIN_PERIODS = 16


def load_prices() -> pd.DataFrame:
    out = {}
    for path in sorted(RAW.glob("*.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        if r.get("ok"):
            out[r["ticker"]] = pd.Series(r["prices"]["close"], index=pd.to_datetime(r["prices"]["dates"]))
    return a.sessions_only(pd.DataFrame(out).sort_index())


def scores_on(day: str) -> pd.Series:
    """Score de mitjà termini recalculat amb el motor actual i les dades d'aquell dia."""
    ind, fund = {}, {}
    for path in sorted((RAW_HISTORY / day).glob("*.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        if not r.get("ok"):
            continue
        ind[r["ticker"]] = a.indicators.compute_indicators_for_ticker(r)
        if r.get("fundamentals_ok"):
            fund[r["ticker"]] = r["fundamentals"]
    return a.score.horizon_scores(a.score.compute_subscores(a.score.build_dataframe(ind, fund)))["mid_term"]


def schedule(sessions: pd.DatetimeIndex, days: list, horizon: int) -> list:
    """[(dia del càlcul, posició compra, posició venda)], sense solapaments."""
    out = []
    entry = int(sessions.searchsorted(pd.Timestamp(days[0]), side="right"))
    while entry + horizon < len(sessions):
        signal = [d for d in days if pd.Timestamp(d) < sessions[entry]][-1]
        out.append((signal, entry, entry + horizon))
        entry += horizon
    return out


def main():
    a.check_engine()
    prices = load_prices()
    days = sorted(p.name for p in RAW_HISTORY.iterdir() if p.is_dir() and p.name >= START)
    lines = ["# Prova A: encerta el model complet?", "",
             f"Regles: `docs/prova_encert.md`. Preus fins al {prices.index[-1].date()}. Motor {a.ENGINE}.", ""]
    for name, horizon in (("1 mes", 21), ("3 mesos", 63)):
        periods = [dict(a.period_result(prices, scores_on(d), i, o), senyal=d)
                   for d, i, o in schedule(prices.index, days, horizon)]
        main_ = a.summarize(periods, a.COSTS[0], 0.95)
        if horizon == 63:
            verdict = "NO CONCLOENT (no hi ha prou períodes)"
        elif main_["n"] >= MIN_PERIODS and main_["min"] > 0:
            verdict = "ENCERTA"
        else:
            verdict = f"NO DEMOSTRAT ({main_['n']} períodes de {MIN_PERIODS} necessaris)"
        lines += [f"## {name}: {verdict}", "",
                  "| Cost | Períodes | Diferència mitjana | Interval 95% | Guanyats |", "|---|---|---|---|---|"]
        lines += [a.row(a.pct(c)[1:], a.summarize(periods, c, 0.95)) for c in a.COSTS]
        lines += ["", "| Càlcul | Compra | Venda | Top 10 (sense cost) | Mitjana | Empreses | Top 10 |",
                  "|---|---|---|---|---|---|---|"]
        lines += [f"| {p['senyal']} | {p['compra']} | {p['venda']} | {a.pct(p['top10'])} | {a.pct(p['mitjana'])} "
                  f"| {p['empreses']} | {', '.join(p['tickers'])} |" for p in periods]
        lines.append("")
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
