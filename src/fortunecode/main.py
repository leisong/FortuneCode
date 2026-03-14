from __future__ import annotations

import argparse

import requests

from .config import Settings
from .service import RankingService
from .tushare_client import TuShareGateway


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch top sectors and top stocks in each sector.")
    parser.add_argument("--trade-date", help="Trade date in YYYYMMDD format. Default: latest open day")
    parser.add_argument(
        "--sector-type",
        help="THS板块类型（如 I=行业, N=概念, S=特色, BB=宽基）; 默认读取 SECTOR_TYPE 或 I",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()

    gateway = TuShareGateway(token=settings.tushare_token)
    service = RankingService.with_defaults(
        gateway,
        top_sector_count=settings.top_sector_count,
        top_stock_count=settings.top_stock_count,
        sector_type=(args.sector_type or settings.sector_type),
    )

    try:
        sectors, stocks, trade_date = service.run(trade_date=args.trade_date)
    except requests.exceptions.ProxyError as exc:
        raise SystemExit(
            "TuShare 请求失败：检测到代理连接异常。请检查 "
            "HTTP_PROXY/HTTPS_PROXY/ALL_PROXY 环境变量是否指向可用代理，"
            "或先临时取消代理后重试。"
        ) from exc
    except requests.exceptions.RequestException as exc:
        raise SystemExit(f"TuShare 请求失败：{exc}") from exc

    print(f"交易日: {trade_date}")
    print("\n板块排名:")
    for s in sectors:
        print(f"#{s.rank} {s.sector_name} ({s.sector_code}) 涨跌幅: {s.pct_change:.2f}%")

    print("\n板块内个股排名:")
    for stock in stocks:
        print(
            f"{stock.sector_code} -> #{stock.rank} {stock.stock_name} ({stock.stock_code}) "
            f"涨跌幅: {stock.pct_change:.2f}%"
        )


if __name__ == "__main__":
    main()
