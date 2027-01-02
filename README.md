# Stock Analyzer — v1.0.0

Anàlisi diària automàtica del mercat borsari amb rànquing multi-horitzó,
100% gratuït, sense servidor ni base de dades.

```
GitHub Actions (cada dia, 20:00 UTC dl-dv)
      │
      ▼
download.py       preus + fonamentals (Yahoo Finance) → data/raw/*.json
      │
      ▼
indicators.py      SMA/EMA/RSI/MACD/ATR/volatilitat → data/indicators.json
      │
      ▼
score.py            6 subscores + 3 horitzons + deltes → data/scores.json
      │
      ▼
GitHub Pages         app/ + data/scores.json es desplega automàticament
      │
      ▼
PWA (instal·lable a l'iPhone)
```

## Estat del projecte

**Acabat i en manteniment** (gener de 2027).

- ✅ Descàrrega diària de 110 empreses (EUA, Europa, Espanya i Àsia)
- ✅ Indicadors tècnics (SMA/EMA/RSI/MACD/ATR/momentum/volatilitat)
- ✅ Puntuació: 6 subscores, 3 horitzons i canvis dia a dia (motor 1.1.0)
- ✅ PWA: favorits, rànquing filtrable i fitxa amb explicació
- ✅ Alertes per GitHub Issues i per notificació push a l'iPhone
- ✅ Historial diari, conservat 2 anys
- ✅ Prova d'encert amb regles fixades

> ⚠️ **No està demostrat que el Top 10 superi la mitjana de les empreses.**
> El rànquing serveix per ordenar informació, no per decidir inversions.
> Resultats: `reports/encert_model.md` i `reports/encert_tecnic.md`.

**Limitacions conegudes:** Yahoo no dona el PEG des del desembre de 2026 (la
fitxa ho avisa). Les dades d'EDGAR es descarreguen però no es fan servir a
la puntuació.

Documentació: `docs/manual_usuari.md` (com fer-la servir), `ARCHITECTURE.md`
(per què és així), `docs/download.md`, `docs/score.md`, `docs/alerts.md`,
`docs/web_push.md` i `docs/prova_encert.md`.

## Estructura del repo

```
stock-analyzer/
├── .github/workflows/
│   ├── daily_download.yml      descàrrega, càlcul i alertes, cada dia
│   ├── deploy_pages.yml        publica app/ + scores.json a GitHub Pages
│   └── validate_providers.yml  comparació Yahoo/EDGAR, manual
├── src/
│   ├── universe.py           110 empreses
│   ├── config.py             paràmetres centralitzats
│   ├── download.py           preus + fonamentals
│   ├── indicators.py         indicadors tècnics
│   ├── score.py              motor de puntuació
│   ├── alerts.py             alertes (Issues + push)
│   ├── edgar/                dades de la SEC (no connectades al score)
│   └── history/              consultes sobre l'historial
├── app/                      PWA (HTML/CSS/JS sense frameworks)
├── config/                   empreses vigilades i subscripcions push
├── scripts/                  prova d'encert i eines manuals
├── tests/                    tests (pytest i node --test)
├── reports/                  resultats de les proves
├── data/                     generat automàticament, no editar a mà
└── docs/                     documentació per mòdul
```

## Posar-ho en marxa

1. **Repo**: puja tot el contingut a un repo de GitHub (privat o públic)
2. **Descàrrega diària**: comprova a "Actions" que `daily_download.yml`
   s'executa correctament (`workflow_dispatch` per provar-ho manualment)
3. **PWA**: a "Settings → Pages" → "Source" tria **GitHub Actions**
   (no "Deploy from a branch"). El workflow `deploy_pages.yml` farà la resta.
4. La PWA quedarà a `https://<usuari>.github.io/stock-analyzer/`

> ⚠️ Fitxers que comencen per punt (`.github/...`, `.gitignore`) no es veuen
> ni s'extreuen bé des de l'app Fitxers d'iOS. Si puges des de l'iPhone,
> crea'ls manualment des de la web de GitHub amb el nom complet.

## Notes de manteniment

- **`ROP.SW` (Roche, abans `ROG.SW`) o qualsevol ticker puntual**: si falla de forma aïllada, és
  normal (Yahoo Finance). Si falla sistemàticament diversos dies seguits,
  buscar un símbol alternatiu a `src/universe.py`.
- **`success_rate_pct` < 90%**: el job de descàrrega falla expressament
  (`sys.exit(1)`) per evitar processar dades incompletes silenciosament.
- **Barrejar mercats en un bulk download**: cal fer sempre `dropna()` per
  ticker abans de validar (festius locals ≠ dades corruptes) — ja resolt a
  `download.py`, documentat a `docs/download.md`.
