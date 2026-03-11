from datetime import date, timedelta

import pandas as pd
import pytest

from fortunecode.tushare_client import TuShareGateway


class _FakePro:
    def __init__(self, frame: pd.DataFrame):
        self.frame = frame
        self.kwargs = None

    def trade_cal(self, **kwargs):
        self.kwargs = kwargs
        return self.frame

    def ths_daily(self, **kwargs):
        return self.frame

    def ths_index(self, **kwargs):
        return self.frame


def test_get_last_open_trade_date_uses_bounded_window(monkeypatch):
    fake_pro = _FakePro(pd.DataFrame([{"cal_date": "20260310"}, {"cal_date": "20260311"}]))
    monkeypatch.setattr("fortunecode.tushare_client.ts.pro_api", lambda token: fake_pro)

    gateway = TuShareGateway(token="test-token")
    picked = gateway.get_last_open_trade_date()

    today = date.today().strftime("%Y%m%d")
    start = (date.today() - timedelta(days=60)).strftime("%Y%m%d")
    assert picked == "20260311"
    assert fake_pro.kwargs["start_date"] == start
    assert fake_pro.kwargs["end_date"] == today
    assert fake_pro.kwargs["is_open"] == "1"


def test_get_last_open_trade_date_raises_when_empty(monkeypatch):
    fake_pro = _FakePro(pd.DataFrame())
    monkeypatch.setattr("fortunecode.tushare_client.ts.pro_api", lambda token: fake_pro)

    gateway = TuShareGateway(token="test-token")
    with pytest.raises(RuntimeError, match="No open trade date returned from trade_cal"):
        gateway.get_last_open_trade_date()


def test_get_sector_daily_enriches_name_and_keeps_industry_only(monkeypatch):
    class _FakeSectorPro:
        def ths_daily(self, **kwargs):
            return pd.DataFrame(
                [
                    {"ts_code": "884304.TI", "pct_change": 8.8, "trade_date": "20260311"},
                    {"ts_code": "700020.TI", "pct_change": 9.9, "trade_date": "20260311"},
                    {"ts_code": "883998.TI", "pct_change": 9.9, "trade_date": "20260311"},
                ]
            )

        def ths_index(self, **kwargs):
            return pd.DataFrame(
                [
                    {"ts_code": "884304.TI", "name": "逆变器", "type": "I"},
                    {"ts_code": "700020.TI", "name": "同花顺港股通", "type": "BB"},
                    {"ts_code": "883998.TI", "name": "昨日非ST三板表现", "type": "S"},
                ]
            )

    monkeypatch.setattr("fortunecode.tushare_client.ts.pro_api", lambda token: _FakeSectorPro())

    gateway = TuShareGateway(token="test-token")
    sectors = gateway.get_sector_daily("20260311")

    assert list(sectors["ts_code"]) == ["884304.TI"]
    assert list(sectors["name"]) == ["逆变器"]


def test_get_sector_daily_supports_custom_sector_type(monkeypatch):
    class _FakeSectorPro:
        def ths_daily(self, **kwargs):
            return pd.DataFrame(
                [
                    {"ts_code": "884304.TI", "pct_change": 8.8, "trade_date": "20260311"},
                    {"ts_code": "885311.TI", "pct_change": 6.2, "trade_date": "20260311"},
                ]
            )

        def ths_index(self, **kwargs):
            return pd.DataFrame(
                [
                    {"ts_code": "884304.TI", "name": "逆变器", "type": "I"},
                    {"ts_code": "885311.TI", "name": "智能电网", "type": "N"},
                ]
            )

    monkeypatch.setattr("fortunecode.tushare_client.ts.pro_api", lambda token: _FakeSectorPro())

    gateway = TuShareGateway(token="test-token")
    sectors = gateway.get_sector_daily("20260311", sector_type="N")

    assert list(sectors["ts_code"]) == ["885311.TI"]
    assert list(sectors["name"]) == ["智能电网"]
