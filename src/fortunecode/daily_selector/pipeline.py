from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .config import StrategyConfig
from .data_interface import InMemoryDataProvider
from .scoring import add_composite_score
from .signals import detect_pattern


@dataclass(slots=True)
class PipelineResult:
    sector_scores: pd.DataFrame
    stock_scores: pd.DataFrame
    final_picks: pd.DataFrame


class DailySelectorPipeline:
    def __init__(self, provider: InMemoryDataProvider, config: StrategyConfig):
        self.provider = provider
        self.cfg = config

    def run(self, end_date: str | None = None) -> PipelineResult:
        trade_dates = self.provider.trade_dates(end_date=end_date)
        all_sector_scores: list[pd.DataFrame] = []
        all_stock_scores: list[pd.DataFrame] = []
        all_final_picks: list[pd.DataFrame] = []

        for i, trade_date in enumerate(trade_dates):
            lookback_dates = trade_dates[max(0, i - self.cfg.lookback_days + 1) : i + 1]
            pool_codes = self._build_strong_sector_pool(lookback_dates)
            if not pool_codes:
                continue

            sector_frame = self._score_sectors_for_day(trade_date, pool_codes)
            if not sector_frame.empty:
                all_sector_scores.append(sector_frame)

            top_sectors = sector_frame.head(self.cfg.top_m_sectors)
            stock_frame = self._score_stocks_for_day(trade_date, top_sectors)
            if not stock_frame.empty:
                all_stock_scores.append(stock_frame)
                final_frame = stock_frame.head(self.cfg.top_j_stocks).copy()
                final_frame["next_trade_date"] = self._next_trade_date_label(trade_dates, i)
                all_final_picks.append(final_frame)

        return PipelineResult(
            sector_scores=pd.concat(all_sector_scores, ignore_index=True) if all_sector_scores else pd.DataFrame(),
            stock_scores=pd.concat(all_stock_scores, ignore_index=True) if all_stock_scores else pd.DataFrame(),
            final_picks=pd.concat(all_final_picks, ignore_index=True) if all_final_picks else pd.DataFrame(),
        )

    def _build_strong_sector_pool(self, lookback_dates: list[pd.Timestamp]) -> list[str]:
        # First run special handling: when history < N, use all available dates in hand.
        pool: set[str] = set()
        for dt in lookback_dates:
            snap = self.provider.sector_snapshot(dt)
            if snap.empty:
                continue
            topk = snap.sort_values("pct_change", ascending=False).head(self.cfg.top_k_sectors)
            pool.update(topk["sector_code"].astype(str).tolist())
        return sorted(pool)

    def _score_sectors_for_day(self, trade_date: pd.Timestamp, pool_codes: list[str]) -> pd.DataFrame:
        rows: list[dict] = []
        for sector_code in pool_codes:
            hist = self.provider.sector_history(sector_code, end_date=trade_date, lookback_days=self.cfg.lookback_days)
            metrics = detect_pattern(hist)
            if metrics is None:
                continue
            sector_name = str(hist.iloc[-1].get("sector_name", sector_code)) if not hist.empty else sector_code
            rows.append(
                {
                    "trade_date": trade_date,
                    "sector_code": sector_code,
                    "sector_name": sector_name,
                    "rise_pct": metrics.rise_pct,
                    "in_adjustment": metrics.in_adjustment,
                    "adjust_days": metrics.adjust_days,
                    "adjust_ratio": metrics.adjust_ratio,
                    "start_date": metrics.start_date,
                    "high_date": metrics.high_date,
                    "current_price": metrics.current_price,
                    "adjust_low_price": metrics.adjust_low_price,
                }
            )

        frame = pd.DataFrame(rows)
        if frame.empty:
            return frame

        filtered = frame[
            frame["in_adjustment"]
            & frame["adjust_days"].between(self.cfg.min_adjust_days, self.cfg.max_adjust_days)
            & (frame["adjust_ratio"] <= self.cfg.max_adjust_ratio)
            & (frame["rise_pct"] >= self.cfg.min_rise_pct)
        ].copy()
        if filtered.empty:
            return filtered
        scored = add_composite_score(
            filtered,
            rise_col="rise_pct",
            adjust_col="adjust_ratio",
            rise_weight=self.cfg.sector_rise_weight,
            adjust_weight=self.cfg.sector_adjust_weight,
            out_col="sector_score",
        )
        return scored.sort_values("sector_score", ascending=False).reset_index(drop=True)

    def _score_stocks_for_day(self, trade_date: pd.Timestamp, top_sectors: pd.DataFrame) -> pd.DataFrame:
        if top_sectors.empty:
            return pd.DataFrame()

        rows: list[dict] = []
        for sector in top_sectors.itertuples(index=False):
            stock_codes = self.provider.stocks_in_sector(sector.sector_code)
            for stock_code in stock_codes:
                hist = self.provider.stock_history(stock_code, end_date=trade_date, lookback_days=self.cfg.lookback_days)
                metrics = detect_pattern(hist)
                if metrics is None:
                    continue
                rows.append(
                    {
                        "trade_date": trade_date,
                        "sector_code": sector.sector_code,
                        "sector_name": sector.sector_name,
                        "stock_code": stock_code,
                        "stock_name": self.provider.stock_name(stock_code, end_date=trade_date),
                        "rise_pct": metrics.rise_pct,
                        "in_adjustment": metrics.in_adjustment,
                        "adjust_days": metrics.adjust_days,
                        "adjust_ratio": metrics.adjust_ratio,
                        "start_date": metrics.start_date,
                        "high_date": metrics.high_date,
                        "current_price": metrics.current_price,
                        "adjust_low_price": metrics.adjust_low_price,
                    }
                )

        frame = pd.DataFrame(rows)
        if frame.empty:
            return frame

        filtered = frame[
            frame["in_adjustment"]
            & frame["adjust_days"].between(self.cfg.min_adjust_days, self.cfg.max_adjust_days)
            & (frame["adjust_ratio"] <= self.cfg.max_adjust_ratio)
            & (frame["rise_pct"] >= self.cfg.min_rise_pct)
        ].copy()
        if filtered.empty:
            return filtered
        scored = add_composite_score(
            filtered,
            rise_col="rise_pct",
            adjust_col="adjust_ratio",
            rise_weight=self.cfg.stock_rise_weight,
            adjust_weight=self.cfg.stock_adjust_weight,
            out_col="stock_score",
        )
        return scored.sort_values("stock_score", ascending=False).reset_index(drop=True)

    @staticmethod
    def _next_trade_date_label(trade_dates: list[pd.Timestamp], i: int) -> pd.Timestamp | pd.NaT:
        if i + 1 >= len(trade_dates):
            return pd.NaT
        return trade_dates[i + 1]
