from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import pandas as pd
import tushare as ts


class MarketDataGateway(Protocol):
    def get_last_open_trade_date(self) -> str: ...

    def get_sector_daily(self, trade_date: str) -> pd.DataFrame: ...

    def get_sector_members(self, sector_code: str) -> pd.DataFrame: ...

    def get_stock_daily(self, trade_date: str) -> pd.DataFrame: ...

    def get_stock_basic(self) -> pd.DataFrame: ...


@dataclass(slots=True)
class TuShareGateway:
    token: str

    def __post_init__(self) -> None:
        ts.set_token(self.token)
        self.pro = ts.pro_api()

    def get_last_open_trade_date(self) -> str:
        cal = self.pro.trade_cal(exchange="SSE", is_open="1", fields="cal_date", limit=1)
        if cal.empty:
            raise RuntimeError("No open trade date returned from trade_cal.")
        return str(cal.iloc[0]["cal_date"])

    def get_sector_daily(self, trade_date: str) -> pd.DataFrame:
        return self.pro.ths_daily(trade_date=trade_date, fields="ts_code,name,pct_change,trade_date")

    def get_sector_members(self, sector_code: str) -> pd.DataFrame:
        return self.pro.ths_member(ts_code=sector_code, fields="ts_code,con_code,name")

    def get_stock_daily(self, trade_date: str) -> pd.DataFrame:
        return self.pro.daily(trade_date=trade_date, fields="ts_code,pct_chg,close,vol")

    def get_stock_basic(self) -> pd.DataFrame:
        return self.pro.stock_basic(exchange="", list_status="L", fields="ts_code,name")
