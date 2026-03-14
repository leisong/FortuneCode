from __future__ import annotations

from datetime import date, timedelta
from dataclasses import dataclass, field
from typing import Any, Protocol

import pandas as pd
import tushare as ts


class MarketDataGateway(Protocol):
    def get_last_open_trade_date(self) -> str: ...

    def get_sector_daily(self, trade_date: str, sector_type: str = "I") -> pd.DataFrame: ...

    def get_sector_members(self, sector_code: str) -> pd.DataFrame: ...

    def get_stock_daily(self, trade_date: str) -> pd.DataFrame: ...

    def get_stock_basic(self) -> pd.DataFrame: ...


@dataclass(slots=True)
class TuShareGateway:
    token: str
    pro: Any = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.pro = ts.pro_api(self.token)

    def get_last_open_trade_date(self) -> str:
        today = date.today()
        start_date = (today - timedelta(days=60)).strftime("%Y%m%d")
        end_date = today.strftime("%Y%m%d")
        cal = self.pro.trade_cal(
            exchange="SSE",
            start_date=start_date,
            end_date=end_date,
            is_open="1",
            fields="cal_date",
        )
        if cal.empty:
            raise RuntimeError(
                f"No open trade date returned from trade_cal between {start_date} and {end_date}."
            )
        return str(cal["cal_date"].astype(str).max())

    def get_sector_daily(self, trade_date: str, sector_type: str = "I") -> pd.DataFrame:
        daily = self.pro.ths_daily(trade_date=trade_date, fields="ts_code,pct_change,trade_date")
        index_meta = self.pro.ths_index(fields="ts_code,name,type")
        enriched = daily.merge(index_meta, on="ts_code", how="left")
        target_type = (sector_type or "I").upper()
        return enriched[enriched["type"] == target_type].copy()

    def get_sector_members(self, sector_code: str) -> pd.DataFrame:
        return self.pro.ths_member(ts_code=sector_code, fields="ts_code,con_code,name")

    def get_stock_daily(self, trade_date: str) -> pd.DataFrame:
        return self.pro.daily(trade_date=trade_date, fields="ts_code,pct_chg,close,vol")

    def get_stock_basic(self) -> pd.DataFrame:
        return self.pro.stock_basic(exchange="", list_status="L", fields="ts_code,name")
