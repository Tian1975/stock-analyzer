"""Peces comunes de les proves d'encert. Regles: docs/prova_encert.md."""
import logging
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))

import indicators  # noqa: E402
import score  # noqa: E402

logging.disable(logging.WARNING)

TOP_N = 10
COSTS = (0.005, 0.01)
ENGINE = "1.1.0"


def check_engine():
    if score.SCORE_VERSION != ENGINE:
        sys.exit(f"Les regles són per al motor {ENGINE}, no {score.SCORE_VERSION}. Cal una prova nova.")


def sessions_only(prices: pd.DataFrame) -> pd.DataFrame:
    """Dies en què cotitza la meitat o més de les empreses ja existents. Els
    buits (festius locals) prenen l'últim preu conegut."""
    alive = prices.ffill().notna().sum(axis=1)
    return prices.ffill()[prices.notna().sum(axis=1) >= alive * 0.5]


def top(values: pd.Series) -> list:
    """Els 10 millors; en cas d'empat, ordre alfabètic."""
    return list(values.dropna().sort_index().sort_values(ascending=False, kind="stable").index[:TOP_N])


def period_result(prices: pd.DataFrame, values: pd.Series, entry: int, exit_: int) -> dict:
    returns = (prices.iloc[exit_] / prices.iloc[entry] - 1).reindex(values.dropna().index).dropna()
    chosen = top(values[returns.index])
    return {
        "compra": str(prices.index[entry].date()), "venda": str(prices.index[exit_].date()),
        "empreses": len(returns), "top10": float(returns[chosen].mean()),
        "mitjana": float(returns.mean()), "tickers": chosen,
    }


def t_critical(confidence: float, df: int) -> float:
    """Quantil de la t de Student (expansió de Cornish-Fisher, error <0,01 amb df>=4)."""
    z = NormalDist().inv_cdf(0.5 + confidence / 2)
    return (z + (z**3 + z) / (4 * df) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)
            + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * df**3))


def summarize(periods: list, cost: float, confidence: float) -> dict:
    diff = np.array([p["top10"] - cost - p["mitjana"] for p in periods])
    n = len(diff)
    out = {"n": n, "mitjana": float(diff.mean()) if n else None,
           "guanyats": int((diff > 0).sum()), "min": None, "max": None}
    if n >= 5:
        margin = t_critical(confidence, n - 1) * diff.std(ddof=1) / np.sqrt(n)
        out["min"], out["max"] = float(diff.mean() - margin), float(diff.mean() + margin)
    return out


def pct(value) -> str:
    return "—" if value is None else f"{value * 100:+.2f}%".replace(".", ",")


def row(label: str, s: dict) -> str:
    interval = "—" if s["min"] is None else f"{pct(s['min'])} a {pct(s['max'])}"
    return f"| {label} | {s['n']} | {pct(s['mitjana'])} | {interval} | {s['guanyats']}/{s['n']} |"
