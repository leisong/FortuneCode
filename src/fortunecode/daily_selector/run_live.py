from __future__ import annotations

import argparse
from pathlib import Path

import requests

from ..config import Settings
from .config import StrategyConfig
from .pipeline import DailySelectorPipeline
from .tushare_provider import TuShareDailyDataProvider


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run daily selector strategy with TuShare real data.")
    parser.add_argument("--start-date", help="Start date in YYYYMMDD. Default: end_date - 180 calendar days.")
    parser.add_argument("--end-date", help="End date in YYYYMMDD. Default: today.")
    parser.add_argument("--sector-type", default="I", help="THS index type, e.g. I/N/S/BB.")
    parser.add_argument("--top-k", type=int, default=3, help="Top K sectors per day for strong pool.")
    parser.add_argument("--lookback-days", type=int, default=10, help="Lookback window N.")
    parser.add_argument("--top-m", type=int, default=3, help="Top M sectors after scoring.")
    parser.add_argument("--top-j", type=int, default=10, help="Top J stocks in final picks.")
    parser.add_argument("--min-adjust-days", type=int, default=2)
    parser.add_argument("--max-adjust-days", type=int, default=3)
    parser.add_argument("--max-adjust-ratio", type=float, default=0.35)
    parser.add_argument("--min-rise-pct", type=float, default=0.05)
    parser.add_argument("--sector-adjust-weight", type=float, default=0.5)
    parser.add_argument("--sector-rise-weight", type=float, default=0.5)
    parser.add_argument("--stock-adjust-weight", type=float, default=0.5)
    parser.add_argument("--stock-rise-weight", type=float, default=0.5)
    parser.add_argument("--out-dir", default="outputs/daily_selector", help="Output directory for CSV files.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()

    cfg = StrategyConfig(
        top_k_sectors=args.top_k,
        lookback_days=args.lookback_days,
        top_m_sectors=args.top_m,
        top_j_stocks=args.top_j,
        min_adjust_days=args.min_adjust_days,
        max_adjust_days=args.max_adjust_days,
        max_adjust_ratio=args.max_adjust_ratio,
        min_rise_pct=args.min_rise_pct,
        sector_adjust_weight=args.sector_adjust_weight,
        sector_rise_weight=args.sector_rise_weight,
        stock_adjust_weight=args.stock_adjust_weight,
        stock_rise_weight=args.stock_rise_weight,
    )

    provider = TuShareDailyDataProvider(
        token=settings.tushare_token,
        sector_type=args.sector_type,
        start_date=args.start_date,
        end_date=args.end_date,
    )

    try:
        result = DailySelectorPipeline(provider=provider, config=cfg).run(end_date=args.end_date)
    except requests.exceptions.ProxyError as exc:
        raise SystemExit(
            "TuShare 请求失败：检测到代理连接异常。请检查 HTTP_PROXY/HTTPS_PROXY/ALL_PROXY 设置。"
        ) from exc
    except requests.exceptions.RequestException as exc:
        raise SystemExit(f"TuShare 请求失败：{exc}") from exc

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    sector_file = out_dir / "sector_scores.csv"
    stock_file = out_dir / "stock_scores.csv"
    final_file = out_dir / "final_picks.csv"

    result.sector_scores.to_csv(sector_file, index=False)
    result.stock_scores.to_csv(stock_file, index=False)
    result.final_picks.to_csv(final_file, index=False)

    print(f"sector_scores rows: {len(result.sector_scores)} -> {sector_file}")
    print(f"stock_scores rows: {len(result.stock_scores)} -> {stock_file}")
    print(f"final_picks rows: {len(result.final_picks)} -> {final_file}")
    if not result.final_picks.empty:
        print("\nTop final picks:")
        print(result.final_picks.tail(min(20, len(result.final_picks))).to_string(index=False))


if __name__ == "__main__":
    main()
