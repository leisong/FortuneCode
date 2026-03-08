import pandas as pd

from fortunecode.ranking.filters import AboveMovingAverage
from fortunecode.service import RankingService


class FakeGateway:
    def get_last_open_trade_date(self) -> str:
        return "20260102"

    def get_sector_daily(self, trade_date: str) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {"ts_code": "885001.TI", "name": "AI", "pct_change": 5.2},
                {"ts_code": "885002.TI", "name": "Robot", "pct_change": 3.1},
                {"ts_code": "885003.TI", "name": "Chip", "pct_change": 7.4},
                {"ts_code": "885004.TI", "name": "Car", "pct_change": 1.2},
            ]
        )

    def get_sector_members(self, sector_code: str) -> pd.DataFrame:
        mapping = {
            "885003.TI": ["000001.SZ", "000002.SZ", "000003.SZ"],
            "885001.TI": ["000001.SZ", "000004.SZ", "000005.SZ"],
            "885002.TI": ["000003.SZ", "000004.SZ", "000006.SZ"],
        }
        return pd.DataFrame({"con_code": mapping.get(sector_code, [])})

    def get_stock_daily(self, trade_date: str) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {"ts_code": "000001.SZ", "pct_chg": 1.2, "close": 10.0, "vol": 100},
                {"ts_code": "000002.SZ", "pct_chg": 2.2, "close": 11.0, "vol": 90},
                {"ts_code": "000003.SZ", "pct_chg": 3.2, "close": 12.0, "vol": 80},
                {"ts_code": "000004.SZ", "pct_chg": 4.2, "close": 13.0, "vol": 70},
                {"ts_code": "000005.SZ", "pct_chg": -1.0, "close": 9.0, "vol": 120},
                {"ts_code": "000006.SZ", "pct_chg": 6.1, "close": 14.0, "vol": 130},
            ]
        )

    def get_stock_basic(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {"ts_code": "000001.SZ", "name": "PingAn"},
                {"ts_code": "000002.SZ", "name": "Vanke"},
                {"ts_code": "000003.SZ", "name": "TestA"},
                {"ts_code": "000004.SZ", "name": "TestB"},
                {"ts_code": "000005.SZ", "name": "TestC"},
                {"ts_code": "000006.SZ", "name": "TestD"},
            ]
        )


def test_default_ranking_service():
    service = RankingService.with_defaults(FakeGateway(), top_sector_count=3, top_stock_count=3)

    sectors, stocks, trade_date = service.run()

    assert trade_date == "20260102"
    assert [s.sector_name for s in sectors] == ["Chip", "AI", "Robot"]
    assert len([x for x in stocks if x.sector_code == "885003.TI"]) == 3
    assert len(stocks) == 9


def test_above_moving_average_grouped_by_stock_code():
    frame = pd.DataFrame(
        [
            {"ts_code": "000001.SZ", "close": 10.0},
            {"ts_code": "000001.SZ", "close": 12.0},
            {"ts_code": "000002.SZ", "close": 1.0},
            {"ts_code": "000002.SZ", "close": 2.0},
        ]
    )

    picked = AboveMovingAverage(window=2)(frame)

    assert list(picked["ts_code"]) == ["000001.SZ", "000002.SZ"]
    assert list(picked["close"]) == [12.0, 2.0]
