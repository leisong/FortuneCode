from __future__ import annotations

import argparse

from .config import Settings
from .service import RankingService
from .tushare_client import TuShareGateway


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch top sectors and top stocks in each sector.")
    parser.add_argument("--trade-date", help="Trade date in YYYYMMDD format. Default: latest open day")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()

    gateway = TuShareGateway(token=settings.tushare_token)
    service = RankingService.with_defaults(
        gateway,
        top_sector_count=settings.top_sector_count,
        top_stock_count=settings.top_stock_count,
    )

    sectors, stocks, trade_date = service.run(trade_date=args.trade_date)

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
