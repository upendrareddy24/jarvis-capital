"use client";

import React, { useState } from "react";
import { AlertCircle, CheckCircle2, Layers, Shield, Sparkles } from "lucide-react";
import type { OptionPick } from "@/types/jarvis";
import { OptionsPayoffChart } from "./OptionsPayoffChart";
import { SpotlightCard } from "./SpotlightCard";

interface OptionsBoardProps {
  options: OptionPick[];
}

export function OptionsBoard({ options }: OptionsBoardProps) {
  const [selectedIdx, setSelectedIdx] = useState(0);

  if (!options || options.length === 0) {
    return (
      <SpotlightCard className="p-8 text-center">
        <AlertCircle className="w-8 h-8 text-amber-400 mx-auto mb-3" />
        <h3 className="text-lg font-semibold">No 3–12 Month Contracts Cleared Quality Gates</h3>
        <p className="mt-1 text-sm text-[var(--text-secondary)] max-w-xl mx-auto">
          Options are only surfaced when the underlying passes Buffett/Munger/Ackman quality gates and listed
          90–365 DTE contracts clear open-interest, bid-ask spread, and IV/RV filters. Click &ldquo;Run Live Refresh&rdquo;
          above to re-scan chains.
        </p>
      </SpotlightCard>
    );
  }

  const active = options[Math.min(selectedIdx, options.length - 1)];
  const c = active.contract;

  return (
    <div className="space-y-5">
      {/* Top 5 Selector Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {options.map((opt, idx) => {
          const isSelected = idx === selectedIdx;
          const isLeaps = opt.contract.days_to_expiry >= 180;
          return (
            <SpotlightCard
              key={opt.contract.contract_symbol}
              active={isSelected}
              onClick={() => setSelectedIdx(idx)}
              className="p-4"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold px-2 py-0.5 rounded-full bg-teal-500/15 text-teal-400 border border-teal-400/30">
                  #{opt.rank}
                </span>
                <span
                  className={`text-[11px] font-mono px-2 py-0.5 rounded border ${
                    isLeaps
                      ? "bg-indigo-500/15 text-indigo-300 border-indigo-400/30"
                      : "bg-amber-500/15 text-amber-300 border-amber-400/30"
                  }`}
                >
                  {opt.contract.days_to_expiry}D {isLeaps ? "LEAPS" : "SWING"}
                </span>
              </div>

              <div className="mt-2.5 flex items-baseline justify-between">
                <span className="text-xl font-bold tracking-tight">{opt.underlying_ticker}</span>
                <span className="font-mono text-sm font-bold text-teal-400 tabular-nums">
                  {opt.setup_score.toFixed(1)}
                </span>
              </div>
              <div className="text-xs text-[var(--text-muted)] truncate">{opt.underlying_name}</div>

              <div className="mt-3 pt-2.5 border-t border-[var(--border-subtle)] space-y-1 text-xs font-mono tabular-nums">
                <div className="flex justify-between">
                  <span className="text-[var(--text-muted)]">Call Strike</span>
                  <span className="font-bold">${opt.contract.strike.toFixed(0)} ({opt.contract.expiration})</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--text-muted)]">1-Ct Cost</span>
                  <span>${opt.cost_per_contract.toLocaleString()}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--text-muted)]">Delta / IV:RV</span>
                  <span className="text-indigo-400">
                    Δ {opt.greeks.delta.toFixed(2)} · {opt.iv_to_realized_volatility.toFixed(2)}×
                  </span>
                </div>
              </div>
            </SpotlightCard>
          );
        })}
      </div>

      {/* Selected Option Dossier */}
      <SpotlightCard className="p-6" active>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-bold bg-indigo-500/15 text-indigo-300 border border-indigo-400/30">
                #{active.rank} · {active.horizon_bucket}
              </span>
              <span className="font-mono text-xs text-[var(--text-muted)]">{c.contract_symbol}</span>
            </div>
            <h2 className="mt-2 text-2xl sm:text-3xl font-bold tracking-tight">
              {active.underlying_ticker} ${c.strike.toFixed(2)} Call{" "}
              <span className="font-normal text-[var(--text-secondary)] text-lg">
                expiring {c.expiration} ({c.days_to_expiry} DTE)
              </span>
            </h2>
          </div>

          <div className="text-right font-mono tabular-nums">
            <div className="text-2xl font-bold text-teal-400">
              Mid ${c.midpoint.toFixed(2)}{" "}
              <span className="text-sm font-normal text-[var(--text-muted)]">
                (${active.cost_per_contract.toLocaleString()} / contract)
              </span>
            </div>
            <div className="text-xs text-[var(--text-muted)] mt-1">
              Bid ${c.bid.toFixed(2)} / Ask ${c.ask.toFixed(2)} · Spread {c.spread_percent.toFixed(1)}% · OI{" "}
              {(c.open_interest ?? 0).toLocaleString()}
            </div>
          </div>
        </div>

        {/* Metrics & Modeled Greeks */}
        <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
          {[
            { label: "Spot Price", value: `$${c.underlying_price.toFixed(2)}` },
            { label: "Break-Even", value: `$${c.break_even.toFixed(2)}`, sub: `${active.breakeven_move_pct >= 0 ? "+" : ""}${active.breakeven_move_pct}%` },
            { label: "Implied Vol", value: `${c.implied_volatility.toFixed(1)}%`, sub: `IV/RV ${active.iv_to_realized_volatility.toFixed(2)}×` },
            { label: "1σ Expected ±", value: `±${c.iv_implied_move_percent.toFixed(1)}%`, sub: `±$${c.iv_implied_move_dollars.toFixed(2)}` },
            { label: "Delta (Δ)", value: active.greeks.delta.toFixed(3), sub: "Modeled" },
            { label: "Gamma (Γ)", value: active.greeks.gamma.toFixed(4), sub: "Modeled" },
            { label: "Theta (Θ/day)", value: `$${active.greeks.theta_daily.toFixed(2)}`, sub: "Per share/day" },
            { label: "Vega (V/1%)", value: `$${active.greeks.vega_per_1pct_iv.toFixed(2)}`, sub: "Per 1% IV" },
          ].map((m) => (
            <div
              key={m.label}
              className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface-solid)]/60 p-3"
            >
              <div className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">{m.label}</div>
              <div className="mt-1 font-mono text-base font-bold tabular-nums">{m.value}</div>
              {m.sub && <div className="text-[11px] font-mono text-[var(--text-muted)]">{m.sub}</div>}
            </div>
          ))}
        </div>

        <div className="mt-5">
          <OptionsPayoffChart option={active} />
        </div>

        <div className="mt-5 grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="rounded-xl border border-[var(--border-subtle)] p-4">
            <div className="flex items-center gap-2 text-sm font-semibold mb-2.5">
              <Sparkles className="w-4 h-4 text-teal-400" />
              Institutional Selection Evidence
            </div>
            <ul className="space-y-2 text-sm text-[var(--text-secondary)]">
              {active.evidence.map((ev, i) => (
                <li key={i} className="flex items-start gap-2">
                  <CheckCircle2 className="w-4 h-4 text-teal-400 shrink-0 mt-0.5" />
                  <span>{ev}</span>
                </li>
              ))}
            </ul>
            {active.council_summary && (
              <div className="mt-4 pt-3 border-t border-[var(--border-subtle)] flex flex-wrap gap-3 text-xs font-mono">
                <span>Buffett: {active.council_summary.buffett_score.toFixed(0)}</span>
                <span>Munger: {active.council_summary.munger_score.toFixed(0)}</span>
                <span>Ackman: {active.council_summary.ackman_score.toFixed(0)}</span>
                <span className="text-indigo-400">
                  Kev: {(active.council_summary.kev_p_outperform * 100).toFixed(0)}% ({active.council_summary.kev_conviction})
                </span>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-[var(--border-subtle)] p-4">
            <div className="flex items-center gap-2 text-sm font-semibold mb-2.5">
              <Shield className="w-4 h-4 text-amber-400" />
              Risk Controls &amp; Public Data Disclosures
            </div>
            <ul className="space-y-2 text-sm text-[var(--text-secondary)]">
              {active.warnings.map((w, i) => (
                <li key={i} className="flex items-start gap-2">
                  <Layers className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                  <span>{w}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </SpotlightCard>
    </div>
  );
}
