"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  Award,
  BarChart3,
  Briefcase,
  Database,
  Moon,
  RefreshCw,
  ShieldCheck,
  Sun,
  TrendingUp,
} from "lucide-react";
import { CouncilDossier } from "@/components/CouncilDossier";
import { MacroPanel, ProvidersPanel } from "@/components/MacroAndProviders";
import { OptionsBoard } from "@/components/OptionsBoard";
import { SpotlightCard } from "@/components/SpotlightCard";
import type { DashboardPayload, StockPick } from "@/types/jarvis";

type TabId = "value" | "swing" | "options" | "macro" | "providers";

export default function HomePage() {
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<TabId>("value");
  const [selectedValueIdx, setSelectedValueIdx] = useState(0);
  const [selectedSwingIdx, setSelectedSwingIdx] = useState(0);
  const [lightMode, setLightMode] = useState(false);
  const [scanning, setScanning] = useState(false);

  useEffect(() => {
    const saved = window.localStorage.getItem("jarvis-theme");
    if (saved === "light") {
      setLightMode(true);
      document.documentElement.classList.add("theme-light");
    }
  }, []);

  const toggleTheme = () => {
    const next = !lightMode;
    setLightMode(next);
    document.documentElement.classList.toggle("theme-light", next);
    window.localStorage.setItem("jarvis-theme", next ? "light" : "dark");
  };

  const loadDashboard = useCallback(async () => {
    try {
      const res = await fetch("/api/dashboard", { cache: "no-store" });
      if (!res.ok) throw new Error(`API ${res.status}`);
      const json: DashboardPayload = await res.json();
      setData(json);
      setScanning(Boolean(json.scan_status?.running));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach JARVIS backend");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (!scanning) return;
    const timer = window.setInterval(async () => {
      try {
        const res = await fetch("/api/scan/status", { cache: "no-store" });
        if (!res.ok) return;
        const st = await res.json();
        if (!st.running) {
          setScanning(false);
          await loadDashboard();
        }
      } catch {
        // ignore transient poll hiccup
      }
    }, 3000);
    return () => window.clearInterval(timer);
  }, [scanning, loadDashboard]);

  const triggerLiveScan = async () => {
    setScanning(true);
    try {
      await fetch("/api/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ limit: 88, include_options: true, include_sec: true }),
      });
    } catch {
      setScanning(false);
    }
  };

  const renderStockTop5Grid = (picks: StockPick[], mode: "value" | "swing") => {
    const activeIdx = mode === "value" ? selectedValueIdx : selectedSwingIdx;
    const setActiveIdx = mode === "value" ? setSelectedValueIdx : setSelectedSwingIdx;
    const activePick = picks[Math.min(activeIdx, Math.max(0, picks.length - 1))];

    if (!picks || picks.length === 0) {
      return (
        <SpotlightCard className="p-8 text-center">
          <p className="text-[var(--text-secondary)]">No candidates available yet. Click Run Live Refresh above.</p>
        </SpotlightCard>
      );
    }

    return (
      <div className="space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {picks.map((pick, idx) => {
            const isSelected = idx === activeIdx;
            const mainScore = mode === "value" ? pick.value_council_score : pick.swing_council_score;
            const mos = pick.buffett.margin_of_safety_pct;
            const rr = pick.ackman.trade_plan.reward_risk_ratio;

            return (
              <SpotlightCard
                key={pick.ticker}
                active={isSelected}
                onClick={() => setActiveIdx(idx)}
                className="p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold px-2 py-0.5 rounded-full bg-teal-500/15 text-teal-400 border border-teal-400/30">
                    #{pick.rank}
                  </span>
                  <span className="font-mono text-xs text-[var(--text-muted)]">
                    Kev {(pick.kev_system_one.p_outperform_6m * 100).toFixed(0)}%
                  </span>
                </div>

                <div className="mt-2.5 flex items-baseline justify-between">
                  <span className="text-xl font-bold tracking-tight">{pick.ticker}</span>
                  <span className="font-mono text-lg font-bold tabular-nums">${pick.price.toFixed(2)}</span>
                </div>
                <div className="text-xs text-[var(--text-muted)] truncate">{pick.name}</div>

                <div className="mt-3 pt-2.5 border-t border-[var(--border-subtle)] space-y-1.5 text-xs font-mono tabular-nums">
                  <div className="flex justify-between">
                    <span className="text-[var(--text-muted)]">
                      {mode === "value" ? "Council Score" : "Swing Score"}
                    </span>
                    <span className="font-bold text-teal-400">{mainScore.toFixed(1)} / 100</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[var(--text-muted)]">
                      {mode === "value" ? "DCF MoS" : "R/R Ratio"}
                    </span>
                    <span
                      className={
                        mode === "value"
                          ? (mos ?? -1) >= 0
                            ? "text-teal-400 font-bold"
                            : "text-amber-400"
                          : "text-teal-400 font-bold"
                      }
                    >
                      {mode === "value"
                        ? mos !== null
                          ? `${mos >= 0 ? "+" : ""}${mos.toFixed(1)}%`
                          : "N/A"
                        : `${rr.toFixed(1)} : 1`}
                    </span>
                  </div>
                  <div className="flex justify-between text-[11px] text-[var(--text-muted)] pt-0.5">
                    <span>B:{pick.buffett.score.toFixed(0)}</span>
                    <span>M:{pick.munger.score.toFixed(0)}</span>
                    <span>A:{pick.ackman.score.toFixed(0)}</span>
                  </div>
                </div>
              </SpotlightCard>
            );
          })}
        </div>

        {activePick && <CouncilDossier pick={activePick} mode={mode} />}
      </div>
    );
  };

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Institutional Header */}
      <header className="sticky top-0 z-30 border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)]/85 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-teal-400/25 to-indigo-500/25 border border-teal-400/40 flex items-center justify-center">
              <Award className="w-5 h-5 text-teal-400" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg sm:text-xl font-bold tracking-tight">JARVIS CAPITAL</h1>
                <span className="hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-mono bg-teal-500/10 text-teal-400 border border-teal-400/25">
                  <ShieldCheck className="w-3 h-3" /> $0.00 FREE TIER LIVE
                </span>
              </div>
              <p className="text-xs text-[var(--text-muted)]">
                Buffett · Munger · Ackman Investment Council &amp; Kev System One
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {data && (
              <div className="hidden md:flex items-center gap-3 px-3 py-1.5 rounded-xl border border-[var(--border-subtle)] text-xs font-mono tabular-nums">
                <span className="text-[var(--text-muted)]">REGIME</span>
                <span className="font-bold text-teal-400">
                  {data.regime.label} ({data.regime.score.toFixed(0)})
                </span>
                <span className="text-[var(--text-muted)]">· 10Y {data.macro.treasury_10y.toFixed(2)}%</span>
                {data.macro.vix !== null && (
                  <span className="text-[var(--text-muted)]">· VIX {data.macro.vix.toFixed(1)}</span>
                )}
              </div>
            )}

            <button
              type="button"
              onClick={triggerLiveScan}
              disabled={scanning}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-teal-500/15 border border-teal-400/40 text-teal-300 hover:bg-teal-500/25 text-xs sm:text-sm font-semibold transition disabled:opacity-60"
            >
              <RefreshCw className={`w-4 h-4 ${scanning ? "animate-spin" : ""}`} />
              {scanning ? "Scanning Live Markets..." : "Run Live Refresh"}
            </button>

            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle dark/light high-contrast theme"
              className="p-2 rounded-xl border border-[var(--border-subtle)] hover:border-[var(--border-strong)] transition"
              title={lightMode ? "Switch to Obsidian Dark Mode" : "Switch to High-Contrast Daylight Mode"}
            >
              {lightMode ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4 text-amber-300" />}
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 pb-3 flex items-center gap-2 overflow-x-auto">
          {[
            { id: "value" as const, label: "Top 5 Value Buys", icon: Briefcase, badge: "Buffett · Munger" },
            { id: "swing" as const, label: "Top 5 Swing (3–6M)", icon: TrendingUp, badge: "Ackman · Minervini" },
            { id: "options" as const, label: "Top 5 Options (3–12M)", icon: BarChart3, badge: "90–365 DTE" },
            { id: "macro" as const, label: "Macro & Sectors", icon: Activity, badge: "FRED · SPDR" },
            { id: "providers" as const, label: "Data & Paid Upgrade", icon: Database, badge: "FMP · Polygon" },
          ].map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-sm font-semibold whitespace-nowrap transition ${
                  active
                    ? "bg-teal-500/15 text-teal-300 border border-teal-400/45 shadow-sm"
                    : "border border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{item.label}</span>
                <span className="hidden sm:inline text-[11px] font-mono opacity-75">· {item.badge}</span>
              </button>
            );
          })}
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {loading && (
          <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
            {[1, 2, 3, 4, 5].map((n) => (
              <div key={n} className="h-44 rounded-2xl glass-panel animate-pulse" />
            ))}
          </div>
        )}

        {error && !loading && (
          <SpotlightCard className="p-6 border-rose-500/40">
            <div className="text-rose-400 font-semibold">Backend Connection Issue: {error}</div>
            <p className="mt-1 text-sm text-[var(--text-secondary)]">
              Ensure the FastAPI quant backend is running on port 8000 (`./start.sh` or `uvicorn main:app --port 8000`).
            </p>
          </SpotlightCard>
        )}

        {data && !loading && (
          <AnimatePresence mode="wait">
            <motion.div
              key={tab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.18 }}
            >
              {tab === "value" && renderStockTop5Grid(data.top_5_value, "value")}
              {tab === "swing" && renderStockTop5Grid(data.top_5_swing, "swing")}
              {tab === "options" && <OptionsBoard options={data.top_5_options} />}
              {tab === "macro" && <MacroPanel data={data} />}
              {tab === "providers" && <ProvidersPanel data={data} />}
            </motion.div>
          </AnimatePresence>
        )}
      </main>

      {/* Footer / Research Boundary */}
      {data && (
        <footer className="border-t border-[var(--border-subtle)] py-4 px-4 sm:px-6 text-xs text-[var(--text-muted)]">
          <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2">
            <span>
              Run {data.run_id.slice(0, 8)} · {data.universe_analyzed} qualified securities evaluated · Updated{" "}
              {new Date(data.generated_at).toLocaleString()}
            </span>
            <span>
              Institutional research workspace only — not personalized financial advice or automated order execution.
            </span>
          </div>
        </footer>
      )}
    </div>
  );
}
