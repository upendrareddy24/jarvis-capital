"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  Cpu,
  ExternalLink,
  FileText,
  ShieldAlert,
  TrendingUp,
  UserCheck,
} from "lucide-react";
import type { SecSummary, StockPick } from "@/types/jarvis";
import { PriceChart, type CandleBar } from "./PriceChart";
import { SpotlightCard } from "./SpotlightCard";

interface CouncilDossierProps {
  pick: StockPick;
  mode: "value" | "swing";
}

function fmtMarketCap(val: number | null | undefined): string {
  if (!val) return "—";
  if (val >= 1e12) return `$${(val / 1e12).toFixed(2)}T`;
  if (val >= 1e9) return `$${(val / 1e9).toFixed(1)}B`;
  return `$${(val / 1e6).toFixed(0)}M`;
}

function fmtPct(val: number | null | undefined, mult100 = true): string {
  if (val === null || val === undefined) return "—";
  const num = mult100 ? val * 100 : val;
  return `${num >= 0 ? "+" : ""}${num.toFixed(1)}%`;
}

export function CouncilDossier({ pick, mode }: CouncilDossierProps) {
  const [candles, setCandles] = useState<CandleBar[]>([]);
  const [liveSec, setLiveSec] = useState<SecSummary | null>(pick.sec_edgar);
  const [liveCatalysts, setLiveCatalysts] = useState(pick.catalysts);

  useEffect(() => {
    let cancelled = false;
    setCandles([]);
    setLiveSec(pick.sec_edgar);
    setLiveCatalysts(pick.catalysts);

    fetch(`/api/ticker/${encodeURIComponent(pick.ticker)}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (cancelled || !data) return;
        if (Array.isArray(data.candles)) setCandles(data.candles);
        if (data.sec_edgar) setLiveSec(data.sec_edgar);
        if (Array.isArray(data.catalysts) && data.catalysts.length > 0) {
          setLiveCatalysts(data.catalysts);
        }
      })
      .catch(() => {});

    return () => {
      cancelled = true;
    };
  }, [pick.ticker, pick.sec_edgar, pick.catalysts]);

  const f = pick.fundamentals;
  const plan = pick.ackman.trade_plan;
  const kev = pick.kev_system_one;

  return (
    <div className="space-y-5">
      {/* Header Banner */}
      <SpotlightCard className="p-6" active>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-bold bg-teal-500/15 text-teal-400 border border-teal-400/30">
                FINALIST #{pick.rank} · {mode === "value" ? "VALUE COUNCIL" : "3–6M SWING COUNCIL"}
              </span>
              <span className="text-xs font-medium text-[var(--text-muted)]">
                {pick.sector} {pick.industry ? `· ${pick.industry}` : ""}
              </span>
            </div>
            <h2 className="mt-2 text-2xl sm:text-3xl font-bold tracking-tight">
              {pick.ticker}{" "}
              <span className="font-normal text-[var(--text-secondary)] text-xl sm:text-2xl">
                — {pick.name}
              </span>
            </h2>
          </div>

          <div className="text-right">
            <div className="font-mono text-3xl font-bold tabular-nums">${pick.price.toFixed(2)}</div>
            <div className="mt-1 flex items-center justify-end gap-3 text-xs font-mono text-[var(--text-muted)]">
              <span>Mkt Cap {fmtMarketCap(f?.market_cap)}</span>
              <span>·</span>
              <span>Evidence {pick.evidence_coverage.toFixed(0)}%</span>
              <span>·</span>
              <span>Risk {pick.risks.overall.toFixed(0)}/100</span>
            </div>
          </div>
        </div>

        {/* Key Fundamental & Technical Strip */}
        <div className="mt-5 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {[
            {
              label: "Intrinsic Value (DCF)",
              value: pick.buffett.intrinsic_value_per_share
                ? `$${pick.buffett.intrinsic_value_per_share.toFixed(2)}`
                : "N/A",
              sub:
                pick.buffett.margin_of_safety_pct !== null
                  ? `${pick.buffett.margin_of_safety_pct >= 0 ? "+" : ""}${pick.buffett.margin_of_safety_pct.toFixed(1)}% MoS`
                  : `WACC ${pick.buffett.wacc_used_pct}%`,
              highlight: (pick.buffett.margin_of_safety_pct ?? -1) > 0,
            },
            {
              label: "FCF Yield / P/E",
              value:
                pick.buffett.fcf_yield_pct !== null
                  ? `${pick.buffett.fcf_yield_pct.toFixed(1)}%`
                  : "—",
              sub: f?.trailing_pe ? `P/E ${f.trailing_pe.toFixed(1)}×` : "No P/E",
            },
            {
              label: "ROE / Op Margin",
              value: fmtPct(f?.return_on_equity),
              sub: `OpM ${fmtPct(f?.operating_margin)}`,
            },
            {
              label: "63D RS vs SPY",
              value: fmtPct(pick.technicals.relative_strength_63d, false),
              sub: `63D Ret ${fmtPct(pick.technicals.return_63d, false)}`,
              highlight: (pick.technicals.relative_strength_63d ?? 0) > 0,
            },
            {
              label: "Kev P(Outperform)",
              value: `${(kev.p_outperform_6m * 100).toFixed(0)}%`,
              sub: `${kev.conviction_label} (${kev.conviction_tier}/5)`,
              highlight: kev.p_outperform_6m >= 0.65,
            },
            {
              label: "3–6M R/R Ratio",
              value: `${plan.reward_risk_ratio.toFixed(1)} : 1`,
              sub: `Target $${plan.target_3_6m.toFixed(2)}`,
              highlight: plan.reward_risk_ratio >= 2.2,
            },
          ].map((stat) => (
            <div
              key={stat.label}
              className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface-solid)]/55 p-3"
            >
              <div className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">{stat.label}</div>
              <div
                className={`mt-1 font-mono text-lg font-bold tabular-nums ${
                  stat.highlight ? "text-teal-400" : ""
                }`}
              >
                {stat.value}
              </div>
              <div className="text-xs font-mono text-[var(--text-muted)]">{stat.sub}</div>
            </div>
          ))}
        </div>
      </SpotlightCard>

      {/* Interactive 1Y Chart */}
      <PriceChart
        ticker={pick.ticker}
        candles={candles}
        sma50={pick.technicals.sma_50}
        sma200={pick.technicals.sma_200}
        stopLoss={mode === "swing" ? plan.stop_loss : null}
        targetPrice={mode === "swing" ? plan.target_3_6m : pick.buffett.intrinsic_value_per_share}
      />

      {/* The 3-Analyst Council Breakdown (Buffett · Munger · Ackman) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Warren Buffett */}
        <SpotlightCard className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-amber-400">
                Warren Buffett · Intrinsic Value
              </div>
              <div className="text-sm font-medium text-[var(--text-secondary)] mt-0.5">
                {pick.buffett.moat_rating}
              </div>
            </div>
            <div className="font-mono text-2xl font-bold tabular-nums text-amber-400">
              {pick.buffett.score.toFixed(0)}
            </div>
          </div>
          <div className="mt-2 text-xs font-semibold text-[var(--text-primary)]">{pick.buffett.verdict}</div>
          <ul className="mt-3 space-y-2 text-sm text-[var(--text-secondary)]">
            {pick.buffett.evidence.map((ev, i) => (
              <li key={i} className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-400 shrink-0 mt-0.5" />
                <span>{ev}</span>
              </li>
            ))}
            {pick.buffett.warnings.map((w, i) => (
              <li key={`bw-${i}`} className="flex items-start gap-2 text-amber-300">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{w}</span>
              </li>
            ))}
          </ul>
        </SpotlightCard>

        {/* Charlie Munger */}
        <SpotlightCard className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
                Charlie Munger · Quality &amp; Inversion
              </div>
              <div className="text-sm font-medium text-[var(--text-secondary)] mt-0.5">
                {pick.munger.quality_grade}
              </div>
            </div>
            <div className="font-mono text-2xl font-bold tabular-nums text-indigo-400">
              {pick.munger.score.toFixed(0)}
            </div>
          </div>
          <ul className="mt-3 space-y-2 text-sm text-[var(--text-secondary)]">
            {pick.munger.evidence.map((ev, i) => (
              <li key={i} className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-400 shrink-0 mt-0.5" />
                <span>{ev}</span>
              </li>
            ))}
            {pick.munger.inversion_flags.length === 0 ? (
              <li className="flex items-start gap-2 text-teal-300">
                <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
                <span>Zero inversion failure flags triggered.</span>
              </li>
            ) : (
              pick.munger.inversion_flags.map((flag, i) => (
                <li key={`mf-${i}`} className="flex items-start gap-2 text-rose-400">
                  <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{flag}</span>
                </li>
              ))
            )}
          </ul>
        </SpotlightCard>

        {/* Bill Ackman */}
        <SpotlightCard className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-teal-400">
                Bill Ackman · Catalyst &amp; Asymmetry
              </div>
              <div className="text-sm font-medium text-[var(--text-secondary)] mt-0.5">
                {pick.ackman.asymmetry_rating}
              </div>
            </div>
            <div className="font-mono text-2xl font-bold tabular-nums text-teal-400">
              {pick.ackman.score.toFixed(0)}
            </div>
          </div>

          <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-[var(--bg-surface-solid)]/80 p-2.5 border border-[var(--border-subtle)] text-xs font-mono tabular-nums">
            <div>
              <div className="text-[var(--text-muted)]">Entry Zone</div>
              <div className="font-bold">
                ${plan.entry_zone_low.toFixed(0)}–${plan.entry_zone_high.toFixed(0)}
              </div>
            </div>
            <div>
              <div className="text-[var(--text-muted)]">Stop Loss</div>
              <div className="font-bold text-rose-400">
                ${plan.stop_loss.toFixed(2)} (-{plan.risk_per_share_pct}%)
              </div>
            </div>
            <div>
              <div className="text-[var(--text-muted)]">3–6M Target</div>
              <div className="font-bold text-teal-400">
                ${plan.target_3_6m.toFixed(2)} (+{plan.upside_to_target_pct}%)
              </div>
            </div>
          </div>

          <ul className="mt-3 space-y-2 text-sm text-[var(--text-secondary)]">
            <li className="flex items-start gap-2">
              <UserCheck className="w-4 h-4 text-teal-400 shrink-0 mt-0.5" />
              <span>{pick.ackman.insider_signal}</span>
            </li>
            {pick.ackman.evidence.slice(0, 3).map((ev, i) => (
              <li key={i} className="flex items-start gap-2">
                <TrendingUp className="w-4 h-4 text-teal-400 shrink-0 mt-0.5" />
                <span>{ev}</span>
              </li>
            ))}
          </ul>
        </SpotlightCard>
      </div>

      {/* Kev/Jev System One Probabilities + 10-Book Scorecard + SEC EDGAR */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <SpotlightCard className="p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <Cpu className="w-4 h-4 text-indigo-400" />
              Kev / Jev System One Decision Engine
            </div>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-400/30">
              {kev.mode}
            </span>
          </div>

          <div className="space-y-3 text-sm">
            <div>
              <div className="flex justify-between font-mono text-xs mb-1">
                <span>P(Outperform SPY 3–12M)</span>
                <span className="font-bold text-teal-400">{(kev.p_outperform_6m * 100).toFixed(1)}%</span>
              </div>
              <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-teal-400 to-emerald-400"
                  style={{ width: `${kev.p_outperform_6m * 100}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between font-mono text-xs mb-1">
                <span>P(Capital Preservation / Low Drawdown Risk)</span>
                <span className="font-bold text-indigo-400">
                  {(kev.p_capital_preservation * 100).toFixed(1)}%
                </span>
              </div>
              <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-indigo-400 to-violet-400"
                  style={{ width: `${kev.p_capital_preservation * 100}%` }}
                />
              </div>
            </div>

            <div className="pt-2 border-t border-[var(--border-subtle)] grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono">
              {Object.entries(kev.bucket_probabilities).map(([bucket, prob]) => (
                <div
                  key={bucket}
                  className={`p-2 rounded-lg border ${
                    bucket === kev.recommended_bucket
                      ? "border-teal-400/50 bg-teal-500/10"
                      : "border-[var(--border-subtle)]"
                  }`}
                >
                  <div className="text-[var(--text-muted)] truncate">{bucket}</div>
                  <div className="font-bold mt-0.5">{(prob * 100).toFixed(0)}%</div>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-5 pt-4 border-t border-[var(--border-subtle)]">
            <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-2">
              10-Framework JARVIS Scorecard
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
              {pick.book_scores.map((b) => (
                <div
                  key={b.key}
                  className="rounded-lg border border-[var(--border-subtle)] px-2.5 py-2 text-xs"
                  title={b.title}
                >
                  <div className="text-[var(--text-muted)] capitalize truncate">{b.key.replace("_", " & ")}</div>
                  <div className="font-mono font-bold text-sm mt-0.5 tabular-nums">
                    {b.score !== null ? `${b.score.toFixed(0)}` : "—"}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </SpotlightCard>

        {/* SEC EDGAR Primary Filings & Catalyst Leads */}
        <SpotlightCard className="p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <FileText className="w-4 h-4 text-teal-400" />
              SEC EDGAR Filings &amp; Catalyst Leads
            </div>
            <span className="text-xs font-mono text-[var(--text-muted)]">
              {liveSec?.cik ? `CIK ${liveSec.cik}` : "Public RSS + SEC"}
            </span>
          </div>

          {liveSec && liveSec.recent_filings.length > 0 && (
            <div className="mb-4">
              <div className="text-xs uppercase tracking-wider text-[var(--text-muted)] mb-2">
                Primary SEC Filings
              </div>
              <div className="flex flex-wrap gap-2">
                {liveSec.recent_filings.map((fil) => (
                  <a
                    key={fil.accession_number}
                    href={fil.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono border border-[var(--border-subtle)] hover:border-teal-400/60 hover:text-teal-300 transition"
                  >
                    <span className="font-bold">{fil.form}</span>
                    <span className="text-[var(--text-muted)]">{fil.filing_date}</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                ))}
              </div>
            </div>
          )}

          {liveSec && liveSec.insider_trades.length > 0 && (
            <div className="mb-4">
              <div className="text-xs uppercase tracking-wider text-[var(--text-muted)] mb-1.5">
                Recent Form 4 Insider Activity
              </div>
              <div className="space-y-1.5 max-h-[120px] overflow-y-auto pr-1 text-xs">
                {liveSec.insider_trades.slice(0, 4).map((t, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between rounded-lg border border-[var(--border-subtle)] px-2.5 py-1.5"
                  >
                    <div className="truncate pr-2">
                      <span className="font-medium">{t.owner_name}</span>{" "}
                      <span className="text-[var(--text-muted)]">({t.owner_title})</span>
                    </div>
                    <div className="font-mono shrink-0">
                      <span
                        className={
                          t.transaction_code === "P"
                            ? "text-teal-400 font-bold"
                            : t.transaction_code === "S"
                            ? "text-rose-400"
                            : "text-[var(--text-muted)]"
                        }
                      >
                        {t.transaction_code === "P" ? "BUY" : t.transaction_code === "S" ? "SELL" : t.transaction_code}
                      </span>{" "}
                      {t.value ? `$${Math.round(t.value).toLocaleString()}` : ""}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div>
            <div className="text-xs uppercase tracking-wider text-[var(--text-muted)] mb-1.5">
              Recent News &amp; Catalyst Leads
            </div>
            {liveCatalysts.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)]">No recent catalyst headlines cached for {pick.ticker}.</p>
            ) : (
              <div className="space-y-2">
                {liveCatalysts.slice(0, 4).map((cat, idx) => (
                  <a
                    key={idx}
                    href={cat.url || "#"}
                    target="_blank"
                    rel="noreferrer"
                    className="block rounded-lg border border-[var(--border-subtle)] p-2.5 hover:border-[var(--border-strong)] transition"
                  >
                    <div className="flex items-start justify-between gap-2 text-sm">
                      <span className="leading-snug">{cat.headline}</span>
                      <ArrowUpRight className="w-4 h-4 shrink-0 text-[var(--text-muted)] mt-0.5" />
                    </div>
                    <div className="mt-1 text-xs font-mono text-[var(--text-muted)]">
                      {cat.source_name}
                      {cat.categories.length > 0 ? ` · ${cat.categories.join(", ")}` : ""}
                    </div>
                  </a>
                ))}
              </div>
            )}
          </div>
        </SpotlightCard>
      </div>
    </div>
  );
}
