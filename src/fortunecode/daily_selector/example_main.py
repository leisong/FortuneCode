from __future__ import annotations

import pandas as pd

from .config import StrategyConfig
from .data_interface import InMemoryDataProvider
from .pipeline import DailySelectorPipeline


def build_mock_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dates = pd.date_range("2026-01-01", periods=12, freq="B")

    sector_daily = pd.DataFrame(
        [
            # S1: strong rise then 2-day pullback near the end.
            *[
                {
                    "trade_date": d,
                    "sector_code": "S1",
                    "sector_name": "新能源",
                    "close": p,
                    "pct_change": c,
                }
                for d, p, c in zip(dates, [100, 103, 106, 109, 113, 118, 121, 124, 127, 125, 124, 126], [1.0] * 12)
            ],
            # S2: weaker.
            *[
                {
                    "trade_date": d,
                    "sector_code": "S2",
                    "sector_name": "消费",
                    "close": p,
                    "pct_change": c,
                }
                for d, p, c in zip(dates, [100, 101, 102, 103, 104, 105, 106, 107, 106, 105, 104, 104], [0.6] * 12)
            ],
            # S3: volatile but often top-K.
            *[
                {
                    "trade_date": d,
                    "sector_code": "S3",
                    "sector_name": "科技",
                    "close": p,
                    "pct_change": c,
                }
                for d, p, c in zip(dates, [100, 104, 108, 112, 116, 121, 126, 130, 134, 132, 131, 132], [1.2] * 12)
            ],
        ]
    )

    stock_daily = pd.DataFrame(
        [
            *[
                {
                    "trade_date": d,
                    "stock_code": "A1",
                    "stock_name": "新能A",
                    "close": p,
                    "pct_change": c,
                }
                for d, p, c in zip(dates, [10, 10.5, 11, 11.6, 12.3, 13, 13.7, 14.2, 14.8, 14.4, 14.2, 14.3], [1.0] * 12)
            ],
            *[
                {
                    "trade_date": d,
                    "stock_code": "A2",
                    "stock_name": "新能B",
                    "close": p,
                    "pct_change": c,
                }
                for d, p, c in zip(dates, [8, 8.4, 8.9, 9.4, 9.9, 10.4, 11, 11.6, 12.1, 11.9, 11.8, 11.9], [0.8] * 12)
            ],
            *[
                {
                    "trade_date": d,
                    "stock_code": "T1",
                    "stock_name": "科技A",
                    "close": p,
                    "pct_change": c,
                }
                for d, p, c in zip(dates, [12, 12.5, 13, 13.8, 14.6, 15.5, 16.4, 17.2, 18.1, 17.8, 17.5, 17.6], [1.1] * 12)
            ],
        ]
    )

    sector_members = pd.DataFrame(
        [
            {"sector_code": "S1", "stock_code": "A1"},
            {"sector_code": "S1", "stock_code": "A2"},
            {"sector_code": "S3", "stock_code": "T1"},
        ]
    )
    return sector_daily, stock_daily, sector_members


def main() -> None:
    sector_daily, stock_daily, sector_members = build_mock_data()
    provider = InMemoryDataProvider(sector_daily=sector_daily, stock_daily=stock_daily, sector_members=sector_members)
    cfg = StrategyConfig(top_k_sectors=3, lookback_days=10, top_m_sectors=2, top_j_stocks=3)
    pipeline = DailySelectorPipeline(provider, cfg)
    result = pipeline.run()

    print("=== Sector Scores ===")
    print(result.sector_scores.tail(10).to_string(index=False))
    print("\n=== Stock Scores ===")
    print(result.stock_scores.tail(10).to_string(index=False))
    print("\n=== Final Picks ===")
    print(result.final_picks.tail(10).to_string(index=False))


if __name__ == "__main__":
    main()
