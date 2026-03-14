from __future__ import annotations

import argparse
from pathlib import Path
import re

from ..config import Settings
from .tushare_provider import TuShareDailyDataProvider
from .visualization import (
    build_strong_pool_snapshot,
    build_topk_daily_records,
    render_sector_chart,
    save_pool_summary_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Visualize strong sector pool with K-line and MA.")
    parser.add_argument("--start-date", help="Start date in YYYYMMDD. Default: end_date - 180 calendar days.")
    parser.add_argument("--end-date", help="End date in YYYYMMDD. Default: today.")
    parser.add_argument("--sector-type", default="I", help="THS index type, default I (industry).")
    parser.add_argument("--top-k", type=int, default=3, help="Top K sectors per day.")
    parser.add_argument("--lookback-days", type=int, default=10, help="Lookback days for strong pool record.")
    parser.add_argument(
        "--plot-history-days",
        type=int,
        default=40,
        help="How many trailing days to draw for each sector chart.",
    )
    parser.add_argument("--out-dir", default="outputs/daily_selector/plots", help="Output directory.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()
    provider = TuShareDailyDataProvider(
        token=settings.tushare_token,
        sector_type=args.sector_type,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    trade_dates = provider.trade_dates(end_date=args.end_date)
    if not trade_dates:
        raise SystemExit("No trade dates loaded from TuShare for the given range.")

    snapshots = build_strong_pool_snapshot(
        provider=provider,
        trade_dates=trade_dates,
        top_k=args.top_k,
        lookback_days=args.lookback_days,
    )
    if not snapshots:
        raise SystemExit("Strong sector pool is empty for the given parameters.")

    out_dir = Path(args.out_dir)
    summary_file = out_dir / "strong_pool_summary.csv"
    summary = save_pool_summary_csv(snapshots, summary_file)
    daily_record_file = out_dir / "topk_daily_records.csv"
    topk_records = build_topk_daily_records(provider, trade_dates, top_k=args.top_k, lookback_days=args.lookback_days)
    topk_records.to_csv(daily_record_file, index=False)
    print(f"Strong pool size: {len(summary)} -> {summary_file}")
    print(f"TopK daily records: {len(topk_records)} -> {daily_record_file}")

    end_dt = trade_dates[-1]
    for item in snapshots:
        hist = provider.sector_history(item.sector_code, end_date=end_dt, lookback_days=args.plot_history_days)
        title = f"{item.sector_name} ({item.sector_code})"
        subtitle = (
            f"end_date={end_dt.strftime('%Y-%m-%d')}  latest_pct_change={item.latest_pct_change:.2f}%  "
            f"enter_dates={','.join(x.strftime('%Y-%m-%d') for x in item.enter_dates)}"
        )
        safe_name = re.sub(r"[^0-9A-Za-z_\u4e00-\u9fff-]+", "_", item.sector_name)
        out_file = out_dir / f"{item.sector_code}_{safe_name}.png"
        render_sector_chart(history=hist, title=title, subtitle=subtitle, out_file=out_file)
    print(f"Charts exported to: {out_dir}")


if __name__ == "__main__":
    main()
