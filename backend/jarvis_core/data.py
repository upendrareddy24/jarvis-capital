"""Market, fundamental, and catalyst data adapters.

The default adapter is intentionally marked as a research fallback. A public
deployment should replace it with licensed, point-in-time market and estimate
data while retaining the same returned records.
"""

from __future__ import annotations

import atexit
import json
import os
import ssl
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, quote_plus
from urllib.request import Request, urlopen
from xml.etree import ElementTree

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from .models import CatalystEvent, FundamentalSnapshot, Instrument, TechnicalSnapshot, utc_now


_WINDOWS_TRUST_BUNDLE: str | None = None


def _windows_trust_bundle() -> str | None:
    """Expose Windows' trusted roots to requests without disabling TLS checks.

    Some managed Windows environments install an enterprise TLS root in the
    operating-system certificate store but not in certifi. yfinance uses
    requests/certifi by default, so using the system roots here retains full
    certificate validation while allowing the configured public provider to
    connect normally.
    """

    global _WINDOWS_TRUST_BUNDLE
    if _WINDOWS_TRUST_BUNDLE:
        return _WINDOWS_TRUST_BUNDLE
    if os.name != "nt" or not hasattr(ssl, "enum_certificates"):
        return None
    try:
        certificates = [
            certificate
            for certificate, encoding, _ in ssl.enum_certificates("ROOT")
            if encoding == "x509_asn"
        ]
        if not certificates:
            return None
        bundle = tempfile.NamedTemporaryFile(mode="w", encoding="ascii", suffix=".pem", delete=False)
        with bundle:
            for certificate in certificates:
                bundle.write(ssl.DER_cert_to_PEM_cert(certificate))
        _WINDOWS_TRUST_BUNDLE = bundle.name
    except (OSError, ssl.SSLError, ValueError):
        return None
    return _WINDOWS_TRUST_BUNDLE


@atexit.register
def _remove_windows_trust_bundle() -> None:
    if _WINDOWS_TRUST_BUNDLE:
        try:
            os.unlink(_WINDOWS_TRUST_BUNDLE)
        except OSError:
            pass


class RequiredBenchmarkUnavailable(RuntimeError):
    """Raised when a fresh benchmark cannot support an honest market regime."""

    def __init__(self, ticker: str, detail: str) -> None:
        super().__init__(
            f"Fresh {ticker} history was unavailable from the public market-data provider. "
            f"{detail} No new rankings were produced."
        )


def _number(value: object) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _timestamp(value: object) -> datetime:
    converted = pd.Timestamp(value)
    if converted.tzinfo is None:
        converted = converted.tz_localize("UTC")
    return converted.to_pydatetime().astimezone(timezone.utc)


def _return(close: pd.Series, days: int) -> float | None:
    if len(close) <= days:
        return None
    past = _number(close.iloc[-days - 1])
    current = _number(close.iloc[-1])
    if past is None or current is None or past <= 0:
        return None
    return (current / past - 1) * 100


def _rsi(close: pd.Series, period: int = 14) -> float | None:
    if len(close) < period + 1:
        return None
    delta = close.diff()
    gains = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    losses = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    last_loss = _number(losses.iloc[-1])
    last_gain = _number(gains.iloc[-1])
    if last_loss is None or last_gain is None:
        return None
    if last_loss == 0:
        return 100.0
    return 100 - (100 / (1 + last_gain / last_loss))


def technical_snapshot(
    ticker: str,
    history: pd.DataFrame,
    benchmark_history: pd.DataFrame | None = None,
) -> TechnicalSnapshot | None:
    """Calculate end-of-day features using only data available on the as-of date."""

    required = {"Close", "Volume"}
    if history is None or history.empty or not required.issubset(history.columns):
        return None
    frame = history.copy().dropna(subset=["Close", "Volume"])
    if frame.empty:
        return None
    close = frame["Close"].astype(float)
    volume = frame["Volume"].astype(float)
    price = float(close.iloc[-1])
    returns = close.pct_change()
    high = frame["High"].astype(float) if "High" in frame else close
    low = frame["Low"].astype(float) if "Low" in frame else close

    average_dollar_volume = _number((close * volume).tail(20).mean())
    average_volume = _number(volume.tail(20).mean())
    volume_ratio = None
    if average_volume and average_volume > 0:
        volume_ratio = float(volume.iloc[-1] / average_volume)

    true_range = pd.concat(
        [
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = _number(true_range.rolling(14).mean().iloc[-1])
    atr_percent = (atr / price * 100) if atr and price else None

    year_high = _number(high.tail(252).max())
    distance_from_high = ((price / year_high) - 1) * 100 if year_high else None
    short_vol = _number(returns.tail(21).std())
    long_vol = _number(returns.tail(63).std())
    realized_volatility_21d = short_vol * float(np.sqrt(252)) if short_vol is not None else None
    realized_volatility_63d = long_vol * float(np.sqrt(252)) if long_vol is not None else None
    contraction = None
    if short_vol is not None and long_vol and long_vol > 0:
        contraction = max(-1.0, min(1.0, 1 - short_vol / long_vol))

    relative_strength = None
    if benchmark_history is not None and "Close" in benchmark_history:
        benchmark_return = _return(benchmark_history["Close"].dropna(), 63)
        stock_return = _return(close, 63)
        if benchmark_return is not None and stock_return is not None:
            relative_strength = stock_return - benchmark_return

    return TechnicalSnapshot(
        ticker=ticker,
        price=price,
        as_of=_timestamp(frame.index[-1]),
        return_5d=_return(close, 5),
        return_21d=_return(close, 21),
        return_63d=_return(close, 63),
        return_126d=_return(close, 126),
        return_252d=_return(close, 252),
        sma_50=_number(close.rolling(50).mean().iloc[-1]),
        sma_150=_number(close.rolling(150).mean().iloc[-1]),
        sma_200=_number(close.rolling(200).mean().iloc[-1]),
        rsi_14=_rsi(close),
        atr_percent=atr_percent,
        average_dollar_volume=average_dollar_volume,
        volume_ratio=volume_ratio,
        distance_from_52w_high=distance_from_high,
        relative_strength_63d=relative_strength,
        volatility_contraction=contraction,
        realized_volatility_21d=realized_volatility_21d,
        realized_volatility_63d=realized_volatility_63d,
        history_days=len(frame),
    )


class ResearchDataGateway:
    """Research fallback data gateway.

    Yahoo-derived data is suitable for local prototyping only. The class keeps
    all source access in one place so a commercial data vendor can be swapped in
    without changing scoring or product behavior.
    """

    history_cache_ttl = timedelta(minutes=15)

    def __init__(
        self,
        history_downloader: object | None = None,
        direct_history_fetcher: object | None = None,
    ) -> None:
        self._fundamentals: dict[str, FundamentalSnapshot | None] = {}
        self._catalysts: dict[str, list[CatalystEvent]] = {}
        self._option_expirations: dict[str, list[str]] = {}
        self._option_calls: dict[tuple[str, str], pd.DataFrame] = {}
        self._history_cache: dict[tuple[str, str], tuple[datetime, pd.DataFrame, str]] = {}
        self._history_downloader = history_downloader or yf.download
        self._direct_history_fetcher = direct_history_fetcher or self._direct_yahoo_history
        self._trust_bundle = _windows_trust_bundle()
        self._thread_local = threading.local()
        self._provider_pacing_lock = threading.Lock()
        self._next_provider_request_at = 0.0
        self.history_status: dict[str, str] = {}
        self.history_errors: dict[str, str] = {}

    def _yahoo_session(self) -> requests.Session:
        """Use one requests session per worker, with OS trust where available."""

        session = getattr(self._thread_local, "yahoo_session", None)
        if session is None:
            session = requests.Session()
            if self._trust_bundle:
                session.verify = self._trust_bundle
            self._thread_local.yahoo_session = session
        return session

    def _pace_provider_request(self) -> None:
        """Avoid a burst of public quote requests triggering a rate-limit wall."""

        with self._provider_pacing_lock:
            now = time.monotonic()
            wait_seconds = max(0.0, self._next_provider_request_at - now)
            self._next_provider_request_at = max(now, self._next_provider_request_at) + 0.6
        if wait_seconds:
            time.sleep(wait_seconds)

    @staticmethod
    def _valid_history(frame: pd.DataFrame | None) -> pd.DataFrame | None:
        if frame is None or frame.empty:
            return None
        cleaned = frame.copy().dropna(how="all")
        required = {"Close", "Volume"}
        if cleaned.empty or not required.issubset(cleaned.columns):
            return None
        return cleaned

    @staticmethod
    def _extract_batch_histories(raw: pd.DataFrame | None, symbols: list[str]) -> dict[str, pd.DataFrame]:
        if raw is None or raw.empty:
            return {}
        if len(symbols) == 1:
            frame = raw
            if isinstance(raw.columns, pd.MultiIndex) and symbols[0] in raw.columns.get_level_values(0):
                frame = raw[symbols[0]]
            frame = ResearchDataGateway._valid_history(frame)
            return {symbols[0]: frame} if frame is not None else {}
        if not isinstance(raw.columns, pd.MultiIndex):
            return {}
        histories: dict[str, pd.DataFrame] = {}
        available = set(raw.columns.get_level_values(0))
        for ticker in symbols:
            if ticker not in available:
                continue
            frame = ResearchDataGateway._valid_history(raw[ticker])
            if frame is not None:
                histories[ticker] = frame
        return histories

    def _direct_yahoo_history(self, ticker: str, period: str) -> pd.DataFrame | None:
        """Read Yahoo's public chart endpoint using the OS TLS trust store.

        This endpoint does not require the crumb flow used by yfinance. It is
        a bounded fallback for local research when the requests/certifi trust
        chain does not include a managed Windows root certificate.
        """

        url = (
            "https://query2.finance.yahoo.com/v8/finance/chart/"
            f"{quote(ticker, safe='.-')}?range={quote(period)}&interval=1d&events=history"
            "&includeAdjustedClose=true"
        )
        request = Request(url, headers={"User-Agent": "JARVIS-research/5.0"})
        try:
            with urlopen(request, timeout=15) as response:
                payload = json.load(response)
        except HTTPError as error:
            if error.code == 429:
                raise RuntimeError("Yahoo Finance rate-limited the fallback request.") from error
            raise RuntimeError(f"Yahoo Finance returned HTTP {error.code}.") from error
        except (URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
            raise RuntimeError("The public chart endpoint could not be reached securely.") from error

        chart = payload.get("chart", {})
        result = chart.get("result") or []
        if chart.get("error") or not result:
            raise RuntimeError("The public chart endpoint returned no market history.")
        record = result[0]
        timestamps = record.get("timestamp") or []
        indicators = record.get("indicators") or {}
        quote_data = (indicators.get("quote") or [{}])[0]
        if not timestamps or not quote_data:
            return None
        frame = pd.DataFrame(
            {
                "Open": quote_data.get("open"),
                "High": quote_data.get("high"),
                "Low": quote_data.get("low"),
                "Close": quote_data.get("close"),
                "Volume": quote_data.get("volume"),
            },
            index=pd.to_datetime(timestamps, unit="s", utc=True),
        )
        adjusted = (indicators.get("adjclose") or [{}])[0].get("adjclose")
        if adjusted and len(adjusted) == len(frame):
            adjusted_close = pd.Series(adjusted, index=frame.index, dtype="float64")
            raw_close = pd.to_numeric(frame["Close"], errors="coerce")
            adjustment = adjusted_close.div(raw_close.replace(0, np.nan))
            for column in ("Open", "High", "Low", "Close"):
                frame[column] = pd.to_numeric(frame[column], errors="coerce") * adjustment
        return self._valid_history(frame)

    def _cache_history(self, ticker: str, period: str, frame: pd.DataFrame, source: str) -> None:
        self._history_cache[(ticker, period)] = (datetime.now(timezone.utc), frame.copy(), source)

    def history_diagnostic(self, ticker: str) -> str:
        return self.history_errors.get(
            ticker,
            "The provider returned no usable daily bars. Check the secure network connection and try again.",
        )

    def market_data_status(self) -> str:
        if not self.history_status:
            return "No market-data status was recorded."
        counts: dict[str, int] = {}
        for source in self.history_status.values():
            counts[source] = counts.get(source, 0) + 1
        summary = "; ".join(f"{count} {source.lower()}" for source, count in sorted(counts.items()))
        if self.history_errors:
            summary += f"; {len(self.history_errors)} symbol(s) unavailable"
        return summary

    def histories(self, instruments: Iterable[Instrument], period: str) -> dict[str, pd.DataFrame]:
        symbols = list(dict.fromkeys(item.ticker for item in instruments))
        if not symbols:
            return {}
        histories: dict[str, pd.DataFrame] = {}
        self.history_status = {}
        self.history_errors = {}
        now = datetime.now(timezone.utc)
        missing: list[str] = []
        for ticker in symbols:
            cached = self._history_cache.get((ticker, period))
            if cached and now - cached[0] <= self.history_cache_ttl:
                histories[ticker] = cached[1].copy()
                self.history_status[ticker] = f"{cached[2]} (cached)"
            else:
                missing.append(ticker)

        if missing:
            try:
                raw = self._history_downloader(
                    tickers=missing,
                    period=period,
                    interval="1d",
                    auto_adjust=True,
                    progress=False,
                    group_by="ticker",
                    threads=True,
                    session=self._yahoo_session(),
                )
                batch_histories = self._extract_batch_histories(raw, missing)
            except Exception:
                batch_histories = {}
            for ticker, frame in batch_histories.items():
                histories[ticker] = frame
                self._cache_history(ticker, period, frame, "Yahoo Finance via yfinance")
                self.history_status[ticker] = "Yahoo Finance via yfinance"

        unresolved = [ticker for ticker in missing if ticker not in histories]
        # Benchmarks come first so a transient provider limit cannot turn a
        # valid scan into a misleading market-regime score.
        unresolved.sort(key=lambda ticker: (ticker not in {"SPY", "QQQ"}, ticker))
        if unresolved:
            from .providers.nasdaq import fetch_nasdaq_history

            asset_map = {item.ticker: item.asset_type.value for item in instruments}

            def _fetch_one(tkr: str) -> tuple[pd.DataFrame | None, str]:
                try:
                    frame = self._valid_history(self._direct_history_fetcher(tkr, period))
                    if frame is not None:
                        return frame, "Yahoo Finance public chart fallback"
                except Exception as err:
                    first_err = str(err)
                else:
                    first_err = "Empty Yahoo public chart"

                nas_frame = self._valid_history(fetch_nasdaq_history(tkr, asset_type=asset_map.get(tkr, "stock")))
                if nas_frame is not None:
                    return nas_frame, "Nasdaq public chart API"
                raise RuntimeError(first_err)

            with ThreadPoolExecutor(max_workers=min(5, len(unresolved))) as executor:
                pending = {executor.submit(_fetch_one, ticker): ticker for ticker in unresolved}
                for future in as_completed(pending):
                    ticker = pending[future]
                    try:
                        frame, src_label = future.result()
                    except Exception as error:
                        frame = None
                        src_label = ""
                        self.history_errors[ticker] = str(error)
                    if frame is None:
                        self.history_errors.setdefault(
                            ticker,
                            "Neither yfinance, Yahoo chart, nor Nasdaq chart returned usable daily history.",
                        )
                        continue
                    histories[ticker] = frame
                    self._cache_history(ticker, period, frame, src_label)
                    self.history_status[ticker] = src_label
        return histories

    def batch_fundamentals(self, tickers: Iterable[str]) -> dict[str, FundamentalSnapshot | None]:
        """Batch-fetch fundamentals via TradingView Scanner first (fast, zero rate-limit),
        falling back to Yahoo Finance for any missing symbols.
        """
        from .providers.tradingview import batch_tradingview_fundamentals

        syms = list(dict.fromkeys(t.upper().strip() for t in tickers if t))
        missing = [t for t in syms if t not in self._fundamentals]
        if missing:
            tv_map = batch_tradingview_fundamentals(missing)
            for tkr, snap in tv_map.items():
                self._fundamentals[tkr] = snap
        return {t: self._fundamentals.get(t) for t in syms}

    def fundamentals(self, ticker: str) -> FundamentalSnapshot | None:
        if ticker in self._fundamentals:
            return self._fundamentals[ticker]
        try:
            self._pace_provider_request()
            info = yf.Ticker(ticker, session=self._yahoo_session()).get_info()
            snapshot = FundamentalSnapshot(
                ticker=ticker,
                as_of=utc_now(),
                revenue_growth=_number(info.get("revenueGrowth")),
                earnings_growth=_number(info.get("earningsGrowth")),
                gross_margin=_number(info.get("grossMargins")),
                operating_margin=_number(info.get("operatingMargins")),
                profit_margin=_number(info.get("profitMargins")),
                return_on_equity=_number(info.get("returnOnEquity")),
                return_on_assets=_number(info.get("returnOnAssets")),
                debt_to_equity=_number(info.get("debtToEquity")),
                current_ratio=_number(info.get("currentRatio")),
                free_cashflow=_number(info.get("freeCashflow")),
                market_cap=_number(info.get("marketCap")),
                trailing_pe=_number(info.get("trailingPE")),
                forward_pe=_number(info.get("forwardPE")),
                peg_ratio=_number(info.get("pegRatio")),
                price_to_book=_number(info.get("priceToBook")),
                source_url=f"https://finance.yahoo.com/quote/{ticker}",
            )
        except Exception:
            snapshot = None
        self._fundamentals[ticker] = snapshot
        return snapshot

    def catalysts(self, ticker: str) -> list[CatalystEvent]:
        """Collect headlines as leads, not verified investment facts."""

        if ticker in self._catalysts:
            return self._catalysts[ticker]
        url = (
            "https://news.google.com/rss/search?q="
            + quote_plus(f"{ticker} (stock OR earnings OR guidance)")
            + "&hl=en-US&gl=US&ceid=US:en"
        )
        events: list[CatalystEvent] = []
        try:
            request = Request(url, headers={"User-Agent": "JARVIS-research/5.0"})
            with urlopen(request, timeout=8) as response:
                feed = ElementTree.fromstring(response.read())
            for entry in feed.findall(".//item")[:12]:
                headline = (entry.findtext("title") or "").strip()
                if not headline:
                    continue
                published_at = None
                try:
                    published_at = parsedate_to_datetime(entry.findtext("pubDate") or "")
                    if published_at.tzinfo is None:
                        published_at = published_at.replace(tzinfo=timezone.utc)
                except (TypeError, ValueError, IndexError):
                    pass
                categories, materiality, sentiment = classify_headline(headline)
                source_name = (entry.findtext("source") or "News RSS").strip()
                events.append(
                    CatalystEvent(
                        headline=headline,
                        published_at=published_at,
                        source_name=source_name,
                        url=(entry.findtext("link") or "").strip(),
                        categories=tuple(categories),
                        materiality=materiality,
                        sentiment=sentiment,
                    )
                )
        except Exception:
            events = []
        self._catalysts[ticker] = events
        return events

    def option_expirations(self, ticker: str) -> list[str]:
        """Return listed expiration dates available from the fallback source."""

        if ticker in self._option_expirations:
            return list(self._option_expirations[ticker])
        try:
            self._pace_provider_request()
            expirations = [str(item) for item in yf.Ticker(ticker, session=self._yahoo_session()).options]
        except Exception:
            expirations = []
        self._option_expirations[ticker] = expirations
        return list(expirations)

    def option_calls(self, ticker: str, expiration: str) -> pd.DataFrame:
        """Fetch one expiration's calls without inventing missing Greeks or IV history."""

        key = (ticker, expiration)
        if key in self._option_calls:
            return self._option_calls[key].copy()
        try:
            self._pace_provider_request()
            calls = yf.Ticker(ticker, session=self._yahoo_session()).option_chain(expiration).calls
            frame = calls.copy() if calls is not None else pd.DataFrame()
        except Exception:
            frame = pd.DataFrame()
        if not frame.empty:
            self._option_calls[key] = frame
            return frame.copy()
        try:
            from .providers.nasdaq import fetch_nasdaq_option_calls

            fallback = fetch_nasdaq_option_calls(ticker, expiration)
            if fallback is not None and not fallback.empty:
                frame = fallback
        except Exception:
            pass
        self._option_calls[key] = frame
        return frame.copy()

    def daily_candles(self, ticker: str, period: str = "1y") -> list[dict[str, float | str]]:
        """Return OHLCV bars for interactive charting using cached or direct Yahoo data."""

        sym = ticker.upper().strip()
        cached = self._history_cache.get((sym, "2y")) or self._history_cache.get((sym, period))
        frame = cached[1] if cached else None
        if frame is None or frame.empty:
            try:
                frame = self._direct_history_fetcher(sym, period)
            except Exception:
                frame = None
        if frame is None or frame.empty:
            return []
        tail = frame.tail(252)
        candles: list[dict[str, float | str]] = []
        for idx, row in tail.iterrows():
            close = _number(row.get("Close"))
            if close is None:
                continue
            open_p = _number(row.get("Open")) or close
            high_p = _number(row.get("High")) or max(open_p, close)
            low_p = _number(row.get("Low")) or min(open_p, close)
            vol = _number(row.get("Volume")) or 0.0
            candles.append(
                {
                    "time": pd.Timestamp(idx).strftime("%Y-%m-%d"),
                    "open": round(open_p, 2),
                    "high": round(high_p, 2),
                    "low": round(low_p, 2),
                    "close": round(close, 2),
                    "volume": round(vol, 0),
                }
            )
        return candles


def classify_headline(headline: str) -> tuple[list[str], float, float]:
    """Rule-based lead classification with explicit sentiment penalties."""

    text = headline.lower()
    categories: list[str] = []
    positive = {
        "earnings": ("earnings", "guidance", "revenue", "profit"),
        "contract": ("contract", "award", "agreement", "deal"),
        "product": ("launch", "approval", "fda", "platform"),
        "capital": ("buyback", "dividend", "acquisition"),
        "industry": ("demand", "shortage", "capacity", "backlog"),
    }
    negative_words = ("miss", "cuts guidance", "downgrade", "lawsuit", "investigation", "recall", "bankruptcy")
    for category, words in positive.items():
        if any(word in text for word in words):
            categories.append(category)
    sentiment = -1.0 if any(word in text for word in negative_words) else (1.0 if categories else 0.0)
    materiality = min(100.0, len(categories) * 18.0 + (20.0 if sentiment < 0 else 0.0))
    return categories, materiality, sentiment
