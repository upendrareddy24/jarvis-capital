"use client";

import React, { useState } from "react";
import { CheckCircle2, Database, DollarSign, KeyRound, Play, Server } from "lucide-react";
import type { DashboardPayload } from "@/types/jarvis";
import { SpotlightCard } from "./SpotlightCard";

export function MacroPanel({ data }: { data: DashboardPayload }) {
  const { regime, macro, sector_rotation } = data;
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <SpotlightCard className="p-5" active>
          <div className="text-xs uppercase tracking-wider text-[var(--text-muted)]">Market Regime</div>
          <div className="mt-1 font-mono text-2xl font-bold text-teal-400 tabular-nums">
            {regime.score.toFixed(0)} / 100
          </div>
          <div className="mt-1 text-sm font-semibold">{regime.label}</div>
          <div className="mt-2 text-xs font-mono text-[var(--text-muted)]">
            SPY &gt; 200D: {regime.spy_above_200d ? "YES" : "NO"} · QQQ &gt; 200D: {regime.qqq_above_200d ? "YES" : "NO"}
          </div>
        </SpotlightCard>

        <SpotlightCard className="p-5">
          <div className="text-xs uppercase tracking-wider text-[var(--text-muted)]">10Y Treasury (WACC Base)</div>
          <div className="mt-1 font-mono text-2xl font-bold tabular-nums">{macro.treasury_10y.toFixed(2)}%</div>
          <div className="mt-1 text-sm text-[var(--text-secondary)]">3M T-Bill: {macro.tbill_3m.toFixed(2)}%</div>
          <div className="mt-2 text-xs font-mono text-[var(--text-muted)]">Source: {macro.source}</div>
        </SpotlightCard>

        <SpotlightCard className="p-5">
          <div className="text-xs uppercase tracking-wider text-[var(--text-muted)]">10Y − 2Y Yield Curve</div>
          <div className="mt-1 font-mono text-2xl font-bold tabular-nums">
            {macro.yield_curve_10y_2y !== null
              ? `${macro.yield_curve_10y_2y >= 0 ? "+" : ""}${macro.yield_curve_10y_2y.toFixed(2)}%`
              : "N/A"}
          </div>
          <div className="mt-1 text-sm text-[var(--text-secondary)]">
            2Y Yield: {macro.treasury_2y !== null ? `${macro.treasury_2y.toFixed(2)}%` : "—"}
          </div>
          <div className="mt-2 text-xs font-mono text-[var(--text-muted)]">FRED Macro Series</div>
        </SpotlightCard>

        <SpotlightCard className="p-5">
          <div className="text-xs uppercase tracking-wider text-[var(--text-muted)]">CBOE VIX &amp; Breadth</div>
          <div className="mt-1 font-mono text-2xl font-bold tabular-nums">
            {macro.vix !== null ? macro.vix.toFixed(2) : "—"}
          </div>
          <div className="mt-1 text-sm text-[var(--text-secondary)]">{macro.vix_regime}</div>
          <div className="mt-2 text-xs font-mono text-[var(--text-muted)]">
            Universe &gt; 200D: {regime.breadth !== null ? `${regime.breadth.toFixed(0)}%` : "—"}
          </div>
        </SpotlightCard>
      </div>

      <SpotlightCard className="p-5">
        <h3 className="text-base font-semibold mb-3">11-Sector SPDR Rotation Matrix (21D &amp; 63D RS vs SPY)</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {sector_rotation.map((sec) => (
            <div
              key={sec.ticker}
              className="rounded-xl border border-[var(--border-subtle)] p-3.5 flex items-center justify-between bg-[var(--bg-surface-solid)]/55"
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono font-bold text-base">{sec.ticker}</span>
                  <span
                    className={`text-[11px] font-mono px-2 py-0.5 rounded border ${
                      sec.phase === "LEADING"
                        ? "bg-teal-500/15 text-teal-300 border-teal-400/30"
                        : sec.phase === "DEVELOPING"
                        ? "bg-indigo-500/15 text-indigo-300 border-indigo-400/30"
                        : sec.phase === "LAGGING"
                        ? "bg-rose-500/15 text-rose-300 border-rose-400/30"
                        : "border-[var(--border-subtle)] text-[var(--text-muted)]"
                    }`}
                  >
                    {sec.phase}
                  </span>
                </div>
                <div className="text-xs text-[var(--text-muted)] mt-0.5">{sec.sector}</div>
              </div>

              <div className="text-right font-mono text-xs tabular-nums">
                <div className="text-sm font-bold">{sec.score.toFixed(0)}</div>
                <div className={(sec.relative_strength_63d ?? 0) >= 0 ? "text-teal-400" : "text-rose-400"}>
                  RS {sec.relative_strength_63d !== null ? `${sec.relative_strength_63d >= 0 ? "+" : ""}${sec.relative_strength_63d.toFixed(1)}%` : "—"}
                </div>
              </div>
            </div>
          ))}
        </div>
      </SpotlightCard>
    </div>
  );
}

export function ProvidersPanel({ data }: { data: DashboardPayload }) {
  const [fmpKey, setFmpKey] = useState("");
  const [polyKey, setPolyKey] = useState("");
  const [kevUrl, setKevUrl] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [testing, setTesting] = useState<string | null>(null);

  const saveConfig = async () => {
    setStatusMsg("Saving adapter settings...");
    const res = await fetch("/api/providers/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        fmp_api_key: fmpKey || undefined,
        polygon_api_key: polyKey || undefined,
        kev_base_url: kevUrl || undefined,
      }),
    });
    if (res.ok) {
      setStatusMsg("Saved locally to backend/.env.local. Keys are never committed to Git.");
    } else {
      setStatusMsg("Failed to save configuration.");
    }
  };

  const testProvider = async (provider: "fmp" | "polygon", apiKey: string) => {
    if (!apiKey.trim()) {
      setStatusMsg(`Paste a ${provider.toUpperCase()} API key first to test.`);
      return;
    }
    setTesting(provider);
    try {
      const res = await fetch("/api/providers/test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider, api_key: apiKey }),
      });
      const json = await res.json();
      setStatusMsg(json.message || "Test finished.");
    } catch {
      setStatusMsg("Network error testing provider.");
    } finally {
      setTesting(null);
    }
  };

  return (
    <div className="space-y-5">
      <SpotlightCard className="p-6" active>
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <span className="text-xs font-mono uppercase tracking-wider text-teal-400">
              Zero-Cost Active Stack + Paid Upgrade Recommendation
            </span>
            <h2 className="mt-1 text-2xl font-bold">
              Best Overall Paid Upgrade: Financial Modeling Prep (FMP) Starter (~$19–$29/mo)
            </h2>
            <p className="mt-2 text-sm text-[var(--text-secondary)] max-w-3xl leading-relaxed">
              Today, JARVIS Capital runs completely free ($0/mo) using Yahoo Finance, TradingView Scanner, Nasdaq Public
              API, SEC EDGAR Form 4 &amp; 10-K filings, FRED Treasury yields, and News RSS. When you are ready for a single
              paid subscription, <strong>FMP Starter</strong> delivers the highest value per dollar for a
              Buffett/Munger/Ackman fundamentals workflow (30+ years of financial statements, ROIC, Owner-Earnings DCF,
              300 calls/min). Pair with <strong>Polygon.io / Massive</strong> (or Tradier) later if you want exchange-streamed
              live options Greeks and historical IV Rank.
            </p>
          </div>
        </div>
      </SpotlightCard>

      {/* Catalog Comparison Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {data.provider_catalog.map((item) => (
          <SpotlightCard key={item.id} className="p-5" active={item.recommended}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Database className="w-4 h-4 text-teal-400" />
                  <span className="font-bold text-base">{item.name}</span>
                </div>
                <div className="text-xs font-mono text-indigo-300 mt-0.5">{item.tier}</div>
              </div>
              <div className="text-right font-mono text-xs">
                <div className="font-bold text-teal-400 flex items-center justify-end gap-1">
                  <DollarSign className="w-3.5 h-3.5" />
                  {item.monthly_cost}
                </div>
                <div className="text-[var(--text-muted)] mt-0.5">
                  Affordability {item.affordability_score}/10 · Value {item.value_score}/10
                </div>
              </div>
            </div>

            <p className="mt-3 text-sm text-[var(--text-primary)] font-medium">{item.best_for}</p>
            <ul className="mt-3 space-y-1.5 text-xs text-[var(--text-secondary)]">
              {item.data_coverage.map((cov, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <CheckCircle2 className="w-3.5 h-3.5 text-teal-400 shrink-0 mt-0.5" />
                  <span>{cov}</span>
                </li>
              ))}
            </ul>
            <div className="mt-3 pt-2.5 border-t border-[var(--border-subtle)] text-xs text-[var(--text-muted)]">
              Trade-off: {item.limitations}
            </div>
          </SpotlightCard>
        ))}
      </div>

      {/* Plug-and-Play Key Slot */}
      <SpotlightCard className="p-6">
        <div className="flex items-center gap-2 text-base font-semibold mb-4">
          <KeyRound className="w-4 h-4 text-teal-400" />
          Plug-and-Play Paid API &amp; Local Kev Server Slot
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-mono uppercase text-[var(--text-muted)] mb-1.5">
              FMP_API_KEY (Financial Modeling Prep)
            </label>
            <div className="flex gap-2">
              <input
                type="password"
                value={fmpKey}
                onChange={(e) => setFmpKey(e.target.value)}
                placeholder="Paste FMP key when subscribed..."
                className="w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface-solid)] px-3 py-2 text-sm font-mono focus:outline-none focus:border-teal-400"
              />
              <button
                type="button"
                onClick={() => testProvider("fmp", fmpKey)}
                disabled={testing === "fmp"}
                className="px-3 py-2 rounded-xl border border-[var(--border-subtle)] hover:border-teal-400 text-xs font-mono flex items-center gap-1 shrink-0"
              >
                <Play className="w-3 h-3" /> Test
              </button>
            </div>
          </div>

          <div>
            <label className="block text-xs font-mono uppercase text-[var(--text-muted)] mb-1.5">
              POLYGON_API_KEY (Polygon.io / Massive)
            </label>
            <div className="flex gap-2">
              <input
                type="password"
                value={polyKey}
                onChange={(e) => setPolyKey(e.target.value)}
                placeholder="Paste Polygon/Massive key..."
                className="w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface-solid)] px-3 py-2 text-sm font-mono focus:outline-none focus:border-teal-400"
              />
              <button
                type="button"
                onClick={() => testProvider("polygon", polyKey)}
                disabled={testing === "polygon"}
                className="px-3 py-2 rounded-xl border border-[var(--border-subtle)] hover:border-teal-400 text-xs font-mono flex items-center gap-1 shrink-0"
              >
                <Play className="w-3 h-3" /> Test
              </button>
            </div>
          </div>

          <div>
            <label className="block text-xs font-mono uppercase text-[var(--text-muted)] mb-1.5">
              KEV_BASE_URL (Local jaredpalmer/kev)
            </label>
            <div className="flex items-center gap-2">
              <Server className="w-4 h-4 text-indigo-400 shrink-0" />
              <input
                type="text"
                value={kevUrl}
                onChange={(e) => setKevUrl(e.target.value)}
                placeholder="http://localhost:8009"
                className="w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface-solid)] px-3 py-2 text-sm font-mono focus:outline-none focus:border-indigo-400"
              />
            </div>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={saveConfig}
            className="px-4 py-2 rounded-xl bg-teal-500/20 border border-teal-400/50 text-teal-300 hover:bg-teal-500/30 text-sm font-semibold transition"
          >
            Save Adapter Settings Locally
          </button>
          {statusMsg && <span className="text-xs font-mono text-[var(--text-secondary)]">{statusMsg}</span>}
        </div>
      </SpotlightCard>
    </div>
  );
}
