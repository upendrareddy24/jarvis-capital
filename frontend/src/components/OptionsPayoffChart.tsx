"use client";

import React, { useMemo, useState } from "react";
import type { OptionPick } from "@/types/jarvis";

interface OptionsPayoffChartProps {
  option: OptionPick;
}

export function OptionsPayoffChart({ option }: OptionsPayoffChartProps) {
  const [contracts, setContracts] = useState<number>(1);
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const curve = option.payoff_curve;
  const totalCost = option.cost_per_contract * contracts;

  const chart = useMemo(() => {
    if (!curve || curve.length < 2) return null;
    const width = 680;
    const height = 220;
    const padL = 56;
    const padR = 20;
    const padT = 16;
    const padB = 30;
    const innerW = width - padL - padR;
    const innerH = height - padT - padB;

    const values = curve.flatMap((p) => [
      p.expiry_pnl_dollars * contracts,
      p.mid_horizon_pnl_dollars * contracts,
      0,
    ]);
    const minV = Math.min(...values);
    const maxV = Math.max(...values);
    const span = Math.max(100, maxV - minV);

    const toX = (i: number) => padL + (i / (curve.length - 1)) * innerW;
    const toY = (v: number) => padT + innerH - ((v - minV) / span) * innerH;

    const expiryPath = curve
      .map((p, i) => `${i === 0 ? "M" : "L"} ${toX(i).toFixed(1)} ${toY(p.expiry_pnl_dollars * contracts).toFixed(1)}`)
      .join(" ");
    const midPath = curve
      .map((p, i) => `${i === 0 ? "M" : "L"} ${toX(i).toFixed(1)} ${toY(p.mid_horizon_pnl_dollars * contracts).toFixed(1)}`)
      .join(" ");

    return { width, height, padL, padR, padT, padB, innerW, innerH, minV, maxV, toX, toY, expiryPath, midPath };
  }, [curve, contracts]);

  if (!chart) return null;
  const active = hoverIdx !== null ? curve[hoverIdx] : curve[Math.min(curve.length - 1, 8)];
  const activeExpiryPnl = active.expiry_pnl_dollars * contracts;
  const activeMidPnl = active.mid_horizon_pnl_dollars * contracts;

  return (
    <div className="rounded-xl border border-[var(--border-subtle)] p-4 bg-[var(--bg-surface-solid)]/60">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Interactive Payoff Scenario ({contracts} Contract{contracts > 1 ? "s" : ""} · Capital at Risk ${totalCost.toLocaleString()})
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-4 text-sm font-mono tabular-nums">
            <span>
              Spot {active.move_pct >= 0 ? "+" : ""}
              {active.move_pct}% (${active.spot_price.toFixed(2)})
            </span>
            <span className={activeExpiryPnl >= 0 ? "text-teal-400 font-bold" : "text-rose-400 font-bold"}>
              Expiry P&amp;L: {activeExpiryPnl >= 0 ? "+" : ""}${activeExpiryPnl.toLocaleString()} ({active.expiry_pnl_pct >= 0 ? "+" : ""}
              {active.expiry_pnl_pct}%)
            </span>
            <span className="text-indigo-400">
              T/2 Mid-Horizon: {activeMidPnl >= 0 ? "+" : ""}${activeMidPnl.toLocaleString()}
            </span>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          {[1, 2, 5, 10].map((qty) => (
            <button
              key={qty}
              type="button"
              onClick={() => setContracts(qty)}
              className={`px-2.5 py-1 rounded-lg text-xs font-mono font-semibold transition ${
                contracts === qty
                  ? "bg-teal-500/20 text-teal-300 border border-teal-400/50"
                  : "border border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
              }`}
            >
              {qty}×
            </button>
          ))}
        </div>
      </div>

      <svg
        viewBox={`0 0 ${chart.width} ${chart.height}`}
        className="w-full h-[210px] select-none overflow-visible"
        onMouseLeave={() => setHoverIdx(null)}
        onMouseMove={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          const relX = ((e.clientX - rect.left) / rect.width) * chart.width;
          const ratio = Math.max(0, Math.min(1, (relX - chart.padL) / chart.innerW));
          setHoverIdx(Math.round(ratio * (curve.length - 1)));
        }}
      >
        {/* Zero P&L line */}
        <line
          x1={chart.padL}
          y1={chart.toY(0)}
          x2={chart.padL + chart.innerW}
          y2={chart.toY(0)}
          stroke="currentColor"
          strokeOpacity="0.3"
          strokeDasharray="4 4"
        />
        <text x={4} y={chart.toY(0) + 4} fontSize="11" className="fill-[var(--text-muted)] font-mono">
          $0
        </text>
        <text x={4} y={chart.padT + 8} fontSize="11" className="fill-teal-400 font-mono">
          +${Math.round(chart.maxV).toLocaleString()}
        </text>
        <text x={4} y={chart.padT + chart.innerH} fontSize="11" className="fill-rose-400 font-mono">
          -${Math.abs(Math.round(chart.minV)).toLocaleString()}
        </text>

        {/* X-axis move labels */}
        {curve.map((pt, i) =>
          i % 2 === 0 ? (
            <text
              key={pt.move_pct}
              x={chart.toX(i)}
              y={chart.height - 6}
              textAnchor="middle"
              fontSize="11"
              className="fill-[var(--text-muted)] font-mono"
            >
              {pt.move_pct > 0 ? `+${pt.move_pct}%` : `${pt.move_pct}%`}
            </text>
          ) : null
        )}

        <path d={chart.midPath} fill="none" stroke="#818cf8" strokeWidth="2" strokeDasharray="5 3" />
        <path d={chart.expiryPath} fill="none" stroke="#2dd4bf" strokeWidth="2.5" />

        {hoverIdx !== null && (
          <g>
            <line
              x1={chart.toX(hoverIdx)}
              y1={chart.padT}
              x2={chart.toX(hoverIdx)}
              y2={chart.padT + chart.innerH}
              stroke="currentColor"
              strokeOpacity="0.25"
            />
            <circle
              cx={chart.toX(hoverIdx)}
              cy={chart.toY(activeExpiryPnl)}
              r="4.5"
              fill="#2dd4bf"
              stroke="#070b12"
              strokeWidth="2"
            />
            <circle
              cx={chart.toX(hoverIdx)}
              cy={chart.toY(activeMidPnl)}
              r="4"
              fill="#818cf8"
              stroke="#070b12"
              strokeWidth="1.5"
            />
          </g>
        )}
      </svg>

      <div className="mt-2 flex items-center gap-5 text-xs text-[var(--text-muted)]">
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-3 h-0.5 bg-teal-400" /> At Expiration ({option.contract.days_to_expiry} DTE)
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-3 h-0.5 bg-indigo-400 border-b border-dashed" /> Mid-Horizon (T/2 Modeled)
        </span>
      </div>
    </div>
  );
}
