// Ús: node --test tests/app.test.js
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function loadApp() {
  const context = vm.createContext({
    document: { getElementById: () => ({}) },
    navigator: {},
    window: {},
    // init() s'executa en carregar l'app; aquí no ens interessa.
    fetch: () => Promise.reject(new Error("sense xarxa als tests")),
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, "../app/app.js"), "utf8"), context);
  vm.runInContext("SCORES = { universe_size: 1 };", context);
  return context;
}

function company(watchList) {
  return {
    ticker: "V", as_of: "2026-12-30", last_close: 443.11, rank_mid_term: 1,
    scores: { short_term: 83, mid_term: 80, long_term: 54 },
    risk_label: "baix", confidence_pct: 94.4, subscores: { momentum: 81 },
    explanation: [], checklist: { passed: 5, total: 6, semaforo: "verd", items: [] },
    watch_list: watchList,
  };
}

test("el resum per a la IA inclou el text de què vigilar", () => {
  const summary = loadApp().buildAISummary(company([{ text: "Que el RSI superi 70", urgency: 0.9 }]));
  assert.ok(summary.includes("- Que el RSI superi 70"));
  assert.ok(!summary.includes("[object Object]"));
});

test("el resum per a la IA accepta el format antic", () => {
  const summary = loadApp().buildAISummary(company(["Que el MACD es torni negatiu"]));
  assert.ok(summary.includes("- Que el MACD es torni negatiu"));
});
