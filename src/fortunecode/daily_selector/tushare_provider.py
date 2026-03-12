from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

import pandas as pd
import tushare as ts


@dataclass(slots=True)
class TuShareDailyDataProvider:
    """
    TuShare-backed provider for DailySelectorPipeline.

    Assumptions:
    - ths_member uses latest constituents (not historical snapshots).
    - stock history is loaded lazily per stock to reduce request volume.
    """

    token: str
    sector_type: str = "I"
    start_date: str | None = None
    end_date: str | None = None

    pro: Any = field(init=False, repr=False)
    _sector_daily: pd.DataFrame = field(init=False, repr=False)
    _members_cache: dict[str, list[str]] = field(init=False, repr=False)
    _stock_hist_cache: dict[str, pd.DataFrame] = field(init=False, repr=False)
    _stock_name_map: dict[str, str] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.pro = ts.pro_api(self.token)
        self.sector_type = (self.sector_type or "I").upper()
        if self.end_date is None:
            self.end_date = date.today().strftime("%Y%m%d")
        if self.start_date is None:
            self.start_date = (pd.to_datetime(self.end_date) - timedelta(days=180)).strftime("%Y%m%d")

        self._members_cache = {}
        self._stock_hist_cache = {}
        self._stock_name_map = {}

        self._init_sector_daily()
        self._init_stock_name_map()

    def _init_sector_daily(self) -> None:
        index_meta = self.pro.ths_index(fields="ts_code,name,type")
        index_meta = index_meta[index_meta["type"] == self.sector_type].copy()
        if index_meta.empty:
            self._sector_daily = pd.DataFrame(
                columns=["trade_date", "sector_code", "sector_name", "open", "high", "low", "close", "pct_change"]
            )
            return

        cal = self.pro.trade_cal(
            exchange="SSE",
            start_date=self.start_date,
            end_date=self.end_date,
            is_open="1",
            fields="cal_date",
        )
        trade_dates = sorted(cal["cal_date"].dropna().astype(str).unique().tolist()) if not cal.empty else []

        daily_frames: list[pd.DataFrame] = []
        for trade_date in trade_dates:
            day = self.pro.ths_daily(
                trade_date=trade_date,
                fields="ts_code,trade_date,open,high,low,close,pct_change",
            )
            if day is not None and not day.empty:
                daily_frames.append(day)

        daily = (
            pd.concat(daily_frames, ignore_index=True)
            if daily_frames
            else pd.DataFrame(columns=["ts_code", "trade_date", "open", "high", "low", "close", "pct_change"])
        )
        merged = daily.merge(index_meta[["ts_code", "name"]], on="ts_code", how="inner")
        merged = merged.rename(columns={"ts_code": "sector_code", "name": "sector_name"})
        merged["trade_date"] = pd.to_datetime(merged["trade_date"])
        self._sector_daily = merged[
            ["trade_date", "sector_code", "sector_name", "open", "high", "low", "close", "pct_change"]
        ].sort_values(["trade_date", "sector_code"])

    def _init_stock_name_map(self) -> None:
        basic = self.pro.stock_basic(exchange="", list_status="L", fields="ts_code,name")
        if basic.empty:
            self._stock_name_map = {}
            return
        basic = basic.dropna(subset=["ts_code"])
        self._stock_name_map = dict(zip(basic["ts_code"].astype(str), basic["name"].astype(str)))

    def trade_dates(self, end_date: str | None = None) -> list[pd.Timestamp]:
        if self._sector_daily.empty:
            return []
        dates = pd.Index(sorted(self._sector_daily["trade_date"].dropna().unique()))
        if end_date is None:
            return list(dates)
        end_ts = pd.to_datetime(end_date)
        return [x for x in dates if x <= end_ts]

    def sector_snapshot(self, trade_date: pd.Timestamp) -> pd.DataFrame:
        frame = self._sector_daily[self._sector_daily["trade_date"] == trade_date]
        return frame.copy()

    def sector_history(self, sector_code: str, end_date: pd.Timestamp, lookback_days: int) -> pd.DataFrame:
        frame = self._sector_daily[
            (self._sector_daily["sector_code"] == sector_code) & (self._sector_daily["trade_date"] <= end_date)
        ].sort_values("trade_date")
        return frame.tail(lookback_days).copy()

    def stocks_in_sector(self, sector_code: str) -> list[str]:
        if sector_code in self._members_cache:
            return self._members_cache[sector_code]

        members = self.pro.ths_member(ts_code=sector_code, fields="con_code")
        if members.empty:
            self._members_cache[sector_code] = []
            return []

        stock_codes = (
            members["con_code"]
            .dropna()
            .astype(str)
            .loc[lambda s: s.str.endswith((".SH", ".SZ"), na=False)]
            .unique()
            .tolist()
        )
        self._members_cache[sector_code] = stock_codes
        return stock_codes

    def stock_history(self, stock_code: str, end_date: pd.Timestamp, lookback_days: int) -> pd.DataFrame:
        code = str(stock_code)
        if code not in self._stock_hist_cache:
            frame = self.pro.daily(
                ts_code=code,
                start_date=self.start_date,
                end_date=self.end_date,
                fields="ts_code,trade_date,close,pct_chg",
            )
            if frame.empty:
                self._stock_hist_cache[code] = pd.DataFrame(
                    columns=["trade_date", "stock_code", "stock_name", "close", "pct_change"]
                )
            else:
                out = frame.rename(columns={"ts_code": "stock_code", "pct_chg": "pct_change"})
                out["trade_date"] = pd.to_datetime(out["trade_date"])
                out["stock_name"] = self._stock_name_map.get(code, code)
                self._stock_hist_cache[code] = out[
                    ["trade_date", "stock_code", "stock_name", "close", "pct_change"]
                ].sort_values("trade_date")

        hist = self._stock_hist_cache[code]
        hist = hist[hist["trade_date"] <= end_date].sort_values("trade_date")
        return hist.tail(lookback_days).copy()

    def stock_name(self, stock_code: str, end_date: pd.Timestamp) -> str:
        _ = end_date
        return self._stock_name_map.get(str(stock_code), str(stock_code))
