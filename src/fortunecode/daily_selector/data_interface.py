from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(slots=True)
class InMemoryDataProvider:
    """
    In-memory data gateway.

    Required columns:
    - sector_daily: trade_date, sector_code, sector_name, close, pct_change
    - stock_daily: trade_date, stock_code, stock_name, close, pct_change
    - sector_members: sector_code, stock_code
    """

    sector_daily: pd.DataFrame
    stock_daily: pd.DataFrame
    sector_members: pd.DataFrame

    def __post_init__(self) -> None:
        self.sector_daily = self.sector_daily.copy()
        self.stock_daily = self.stock_daily.copy()
        self.sector_members = self.sector_members.copy()

        self.sector_daily["trade_date"] = pd.to_datetime(self.sector_daily["trade_date"])
        self.stock_daily["trade_date"] = pd.to_datetime(self.stock_daily["trade_date"])

    def trade_dates(self, end_date: str | None = None) -> list[pd.Timestamp]:
        dates = pd.Index(sorted(self.sector_daily["trade_date"].dropna().unique()))
        if end_date is None:
            return list(dates)
        end_ts = pd.to_datetime(end_date)
        return [x for x in dates if x <= end_ts]

    def sector_snapshot(self, trade_date: pd.Timestamp) -> pd.DataFrame:
        frame = self.sector_daily[self.sector_daily["trade_date"] == trade_date]
        return frame.copy()

    def sector_history(self, sector_code: str, end_date: pd.Timestamp, lookback_days: int) -> pd.DataFrame:
        frame = self.sector_daily[
            (self.sector_daily["sector_code"] == sector_code) & (self.sector_daily["trade_date"] <= end_date)
        ].sort_values("trade_date")
        return frame.tail(lookback_days).copy()

    def stock_history(self, stock_code: str, end_date: pd.Timestamp, lookback_days: int) -> pd.DataFrame:
        frame = self.stock_daily[
            (self.stock_daily["stock_code"] == stock_code) & (self.stock_daily["trade_date"] <= end_date)
        ].sort_values("trade_date")
        return frame.tail(lookback_days).copy()

    def stocks_in_sector(self, sector_code: str) -> list[str]:
        frame = self.sector_members[self.sector_members["sector_code"] == sector_code]
        return frame["stock_code"].dropna().astype(str).unique().tolist()

    def stock_name(self, stock_code: str, end_date: pd.Timestamp) -> str:
        frame = self.stock_daily[
            (self.stock_daily["stock_code"] == stock_code) & (self.stock_daily["trade_date"] <= end_date)
        ].sort_values("trade_date")
        if frame.empty:
            return stock_code
        return str(frame.iloc[-1].get("stock_name", stock_code))
