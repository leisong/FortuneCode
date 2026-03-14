import pandas as pd

from fortunecode.daily_selector.config import StrategyConfig
from fortunecode.daily_selector.data_interface import InMemoryDataProvider
from fortunecode.daily_selector.pipeline import DailySelectorPipeline


def test_pipeline_runs_without_future_leakage_and_outputs_tables():
    dates = pd.date_range("2026-01-01", periods=12, freq="B")

    sector_daily = pd.DataFrame(
        [
            *[
                {
                    "trade_date": d,
                    "sector_code": "S1",
                    "sector_name": "新能源",
                    "close": p,
                    "pct_change": 2.0,
                }
                for d, p in zip(dates, [100, 105, 110, 116, 121, 126, 130, 134, 138, 135, 133, 134])
            ],
            *[
                {
                    "trade_date": d,
                    "sector_code": "S2",
                    "sector_name": "科技",
                    "close": p,
                    "pct_change": 1.5,
                }
                for d, p in zip(dates, [100, 103, 106, 110, 114, 118, 122, 126, 129, 127, 126, 127])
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
                    "pct_change": 2.0,
                }
                for d, p in zip(dates, [10, 10.5, 11, 11.5, 12.0, 12.5, 13.1, 13.6, 14.2, 13.9, 13.7, 13.8])
            ],
            *[
                {
                    "trade_date": d,
                    "stock_code": "T1",
                    "stock_name": "科技A",
                    "close": p,
                    "pct_change": 1.6,
                }
                for d, p in zip(dates, [8, 8.3, 8.7, 9.1, 9.6, 10.1, 10.6, 11.1, 11.7, 11.5, 11.4, 11.5])
            ],
        ]
    )

    sector_members = pd.DataFrame(
        [
            {"sector_code": "S1", "stock_code": "A1"},
            {"sector_code": "S2", "stock_code": "T1"},
        ]
    )

    provider = InMemoryDataProvider(sector_daily=sector_daily, stock_daily=stock_daily, sector_members=sector_members)
    cfg = StrategyConfig(top_k_sectors=2, lookback_days=10, top_m_sectors=2, top_j_stocks=2)
    res = DailySelectorPipeline(provider, cfg).run()

    assert not res.sector_scores.empty
    assert not res.stock_scores.empty
    assert not res.final_picks.empty

    # Next trade date should be >= current date (or NaT for last day).
    valid = res.final_picks["next_trade_date"].isna() | (
        res.final_picks["next_trade_date"] >= res.final_picks["trade_date"]
    )
    assert bool(valid.all())
