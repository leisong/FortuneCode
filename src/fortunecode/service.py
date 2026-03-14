from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pandas as pd

from .models import SectorRank, StockRank
from .ranking.filters import TopByColumn
from .tushare_client import MarketDataGateway


FilterFn = Callable[[pd.DataFrame], pd.DataFrame]


@dataclass(slots=True)
class RankingService:
    gateway: MarketDataGateway
    sector_selector: FilterFn
    stock_selector: FilterFn
    sector_type: str = "I"

    @classmethod
    def with_defaults(
        cls,
        gateway: MarketDataGateway,
        top_sector_count: int = 3,
        top_stock_count: int = 3,
        sector_type: str = "I",
    ) -> "RankingService":
        return cls(
            gateway=gateway,
            sector_selector=TopByColumn(column="pct_change", top_n=top_sector_count),
            stock_selector=TopByColumn(column="pct_chg", top_n=top_stock_count),
            sector_type=(sector_type or "I").upper(),
        )

    def run(self, trade_date: str | None = None) -> tuple[list[SectorRank], list[StockRank], str]:
        target_date = trade_date or self.gateway.get_last_open_trade_date()
        mainland_suffixes = (".SH", ".SZ")

        sector_daily = self.gateway.get_sector_daily(target_date, sector_type=self.sector_type)
        selected_sectors = self.sector_selector(sector_daily)

        sectors = self._to_sector_ranks(selected_sectors)

        all_daily = self.gateway.get_stock_daily(target_date)
        stock_basic = self.gateway.get_stock_basic()
        all_daily = all_daily[all_daily["ts_code"].astype(str).str.endswith(mainland_suffixes, na=False)].copy()
        stock_basic = stock_basic[
            stock_basic["ts_code"].astype(str).str.endswith(mainland_suffixes, na=False)
        ].copy()
        enriched_daily = all_daily.merge(stock_basic, on="ts_code", how="left")

        ranked_stocks: list[StockRank] = []
        for sector in sectors:
            members = self.gateway.get_sector_members(sector.sector_code)
            member_codes = members["con_code"].dropna().astype(str)
            pool = enriched_daily[enriched_daily["ts_code"].isin(member_codes)]
            if pool.empty:
                continue
            picked = self.stock_selector(pool)
            ranked_stocks.extend(self._to_stock_ranks(sector.sector_code, picked))

        return sectors, ranked_stocks, target_date

    @staticmethod
    def _to_sector_ranks(frame: pd.DataFrame) -> list[SectorRank]:
        result = []
        for idx, row in enumerate(frame.itertuples(index=False), start=1):
            result.append(
                SectorRank(
                    sector_code=getattr(row, "ts_code"),
                    sector_name=getattr(row, "name", getattr(row, "ts_code")),
                    pct_change=float(getattr(row, "pct_change")),
                    rank=idx,
                )
            )
        return result

    @staticmethod
    def _to_stock_ranks(sector_code: str, frame: pd.DataFrame) -> list[StockRank]:
        result = []
        for idx, row in enumerate(frame.itertuples(index=False), start=1):
            result.append(
                StockRank(
                    sector_code=sector_code,
                    stock_code=getattr(row, "ts_code"),
                    stock_name=getattr(row, "name", ""),
                    pct_change=float(getattr(row, "pct_chg")),
                    rank=idx,
                )
            )
        return result
