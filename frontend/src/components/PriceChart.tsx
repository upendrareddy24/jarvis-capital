"use client";

import React, { useMemo, useState } from "react";

export interface CandleBar {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface PriceChartProps {
  ticker: string;
  candles: CandleBar[];
  sma50?: number | null;
  sma200?: number | null;
  stopLoss?: number | null;
  targetPrice?: number | null;
}

export function PriceChart({
  ticker,
  candles,
  sma50,
  sma200,
  stopLoss,
  targetPrice,
}: PriceChartProps) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const metrics = useMemo(() => {
    if (!candles || candles.length < 2) return null;
    const closes = candles.map((c) => c.close);
    const allPrices = [...closes];
    if (sma50) allPrices.push(sma50);
    if (sma200) allPrices.push(sma200);
    if (stopLoss) allPrices.push(stopLoss);
    if (targetPrice) allPrices.push(targetPrice);

    const minP = Math.min(...allPrices) * 0.985;
    const maxP = Math.max(...allPrices) * 1.015;
    const span = Math.max(0.01, maxP - minP);

    const width = 760;
    const height = 240;
    const padL = 12;
    const padR = 64;
    const padT = 14;
    const padB = 26;
    const innerW = width - padL - padR;
    const innerH = height - padT - padB;

    const toX = (i: number) => padL + (i / (candles.length - 1)) * innerW;
    const toY = (p: number) => padT + innerH - ((p - minP) / span) * innerH;

    const pathD = candles
      .map((c, i) => `${i === 0 ? "M" : "L"} ${toX(i).toFixed(1)} ${toY(c.close).toFixed(1)}`)
      .join(" ");
    const areaD = `${pathD} L ${toX(candles.length - 1).toFixed(1)} ${(padT + innerH).toFixed(1)} L ${toX(0).toFixed(1)} ${(padT + innerH).toFixed(1)} Z`;

    const first = candles[0].close;
    const last = candles[candles.length - 1].close;
    const isUp = last >= first;

    return { width, height, padL, padR, padT, padB, innerW, innerH, minP, maxP, toX, toY, pathD, areaD, isUp, first, last };
  }, [candles, sma50, sma200, stopLoss, targetPrice]);

  if (!metrics) {
    return (
      <div className="h-[220px] flex items-center justify-center rounded-xl border border-[var(--border-subtle)] text-sm text-[var(--text-muted)]">
        Loading 1-year daily price history for {ticker}...
      </div>
    );
  }

  const activeBar = hoverIdx !== null ? candles[hoverIdx] : candles[candles.length - 1];
  const pctChange = ((activeBar.close - metrics.first) / metrics.first) * 100;
  const strokeColor = metrics.isUp ? "#2dd4bf" : "#f87171";

  return (
    <div className="rounded-xl border border-[var(--border-subtle)] p-4 bg-[var(--bg-surface-solid)]/60">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="flex items-baseline gap-3">
          <span className="text-sm font-semibold tracking-wide text-[var(--text-secondary)]">
            {ticker} · 1Y DAILY PRICE
          </span>
          <span className="font-mono text-lg font-bold tabular-nums">${activeBar.close.toFixed(2)}</span>
          <span
            className={`font-mono text-sm font-semibold tabular-nums ${
              pctChange >= 0 ? "text-teal-400" : "text-rose-400"
            }`}
          >
            {pctChange >= 0 ? "+" : ""}
            {pctChange.toFixed(1)}%
          </span>
        </div>
        <div className="flex items-center gap-4 text-xs font-mono text-[var(--text-muted)]">
          <span>{activeBar.time}</span>
          {sma50 && <span className="text-amber-400">SMA50: ${sma50.toFixed(2)}</span>}
          {sma200 && <span className="text-indigo-400">SMA200: ${sma200.toFixed(2)}</span>}
        </div>
      </div>

      <svg
        viewBox={`0 0 ${metrics.width} ${metrics.height}`}
        className="w-full h-[220px] select-none overflow-visible"
        onMouseLeave={() => setHoverIdx(null)}
        onMouseMove={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          const relX = ((e.clientX - rect.left) / rect.width) * metrics.width;
          const clamped = Math.max(metrics.padL, Math.min(metrics.padL + metrics.innerW, relX));
          const ratio = (clamped - metrics.padL) / metrics.innerW;
          const idx = Math.min(candles.length - 1, Math.max(0, Math.round(ratio * (candles.length - 1))));
          setHoverIdx(idx);
        }}
      >
        <defs>
          <linearGradient id={`grad-${ticker}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={strokeColor} stopOpacity="0.28" />
            <stop offset="100%" stopColor={strokeColor} stopOpacity="0.0" />
          </linearGradient>
        </defs>

        {[0, 0.25, 0.5, 0.75, 1].map((t) => {
          const y = metrics.padT + t * metrics.innerH;
          const p = metrics.maxP - t * (metrics.maxP - metrics.minP);
          return (
            <g key={t}>
              <line
                x1={metrics.padL}
                y1={y}
                x2={metrics.padL + metrics.innerW}
                y2={y}
                stroke="currentColor"
                strokeOpacity="0.08"
              />
              <text
                x={metrics.padL + metrics.innerW + 8}
                y={y + 4}
                fontSize="11"
                className="fill-[var(--text-muted)] font-mono"
              >
                ${p.toFixed(0)}
              </text>
            </g>
          );
        })}

        {sma200 && (
          <line
            x1={metrics.padL}
            y1={metrics.toY(sma200)}
            x2={metrics.padL + metrics.innerW}
            y2={metrics.toY(sma200)}
            stroke="#818cf8"
            strokeDasharray="5 4"
            strokeWidth="1.3"
            strokeOpacity="0.75"
          />
        )}
        {sma50 && (
          <line
            x1={metrics.padL}
            y1={metrics.toY(sma50)}
            x2={metrics.padL + metrics.innerW}
            y2={metrics.toY(sma50)}
            stroke="#f59e0b"
            strokeDasharray="4 3"
            strokeWidth="1.3"
            strokeOpacity="0.75"
          />
        )}
        {stopLoss && (
          <line
            x1={metrics.padL}
            y1={metrics.toY(stopLoss)}
            x2={metrics.padL + metrics.innerW}
            y2={metrics.toY(stopLoss)}
            stroke="#f87171"
            strokeDasharray="3 3"
            strokeWidth="1.4"
          />
        )}
        {targetPrice && (
          <line
            x1={metrics.padL}
            y1={metrics.toY(targetPrice)}
            x2={metrics.padL + metrics.innerW}
            y2={metrics.toY(targetPrice)}
            stroke="#34d399"
            strokeDasharray="3 3"
            strokeWidth="1.4"
          />
        )}

        <path d={metrics.areaD} fill={`url(#grad-${ticker})`} />
        <path d={metrics.pathD} fill="none" stroke={strokeColor} strokeWidth="2.2" />

        {hoverIdx !== null && (
          <g>
            <line
              x1={metrics.toX(hoverIdx)}
              y1={metrics.padT}
              x2={metrics.toX(hoverIdx)}
              y2={metrics.padT + metrics.innerH}
              stroke="currentColor"
              strokeOpacity="0.25"
              strokeDasharray="3 3"
            />
            <circle
              cx={metrics.toX(hoverIdx)}
              cy={metrics.toY(activeBar.close)}
              r="4.5"
              fill={strokeColor}
              stroke="#070b12"
              strokeWidth="2"
            />
          </g>
        )}
      </svg>
    </div>
  );
}
