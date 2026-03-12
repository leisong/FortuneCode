from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

# Prefer common CJK fonts; matplotlib falls back automatically if missing.
plt.rcParams["font.sans-serif"] = [
    "PingFang SC",
    "Heiti TC",
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "Arial Unicode MS",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False


@dataclass(slots=True)
class StrongPoolSnapshot:
    trade_date: pd.Timestamp
    sector_code: str
    sector_name: str
    latest_pct_change: float
    enter_dates: list[pd.Timestamp]


def build_strong_pool_snapshot(provider, trade_dates: list[pd.Timestamp], top_k: int, lookback_days: int) -> list[StrongPoolSnapshot]:
    if not trade_dates:
        return []
    end_date = trade_dates[-1]
    scope_dates = trade_dates[max(0, len(trade_dates) - lookback_days) :]

    enters: dict[str, list[pd.Timestamp]] = {}
    names: dict[str, str] = {}

    for dt in scope_dates:
        snap = provider.sector_snapshot(dt)
        if snap.empty:
            continue
        topk = snap.sort_values("pct_change", ascending=False).head(top_k)
        for row in topk.itertuples(index=False):
            code = str(getattr(row, "sector_code"))
            enters.setdefault(code, []).append(dt)
            names[code] = str(getattr(row, "sector_name", code))

    out: list[StrongPoolSnapshot] = []
    for code, dates in sorted(enters.items()):
        latest = provider.sector_history(code, end_date=end_date, lookback_days=1)
        latest_pct = float(latest.iloc[-1]["pct_change"]) if not latest.empty else float("nan")
        out.append(
            StrongPoolSnapshot(
                trade_date=end_date,
                sector_code=code,
                sector_name=names.get(code, code),
                latest_pct_change=latest_pct,
                enter_dates=dates,
            )
        )
    return out


def build_topk_daily_records(provider, trade_dates: list[pd.Timestamp], top_k: int, lookback_days: int) -> pd.DataFrame:
    if not trade_dates:
        return pd.DataFrame()
    scope_dates = trade_dates[max(0, len(trade_dates) - lookback_days) :]
    rows: list[dict] = []
    for dt in scope_dates:
        snap = provider.sector_snapshot(dt)
        if snap.empty:
            continue
        topk = snap.sort_values("pct_change", ascending=False).head(top_k).reset_index(drop=True)
        for idx, row in topk.iterrows():
            rows.append(
                {
                    "trade_date": dt,
                    "rank": idx + 1,
                    "sector_code": row["sector_code"],
                    "sector_name": row.get("sector_name", row["sector_code"]),
                    "pct_change": row["pct_change"],
                }
            )
    return pd.DataFrame(rows)


def render_sector_chart(
    history: pd.DataFrame,
    title: str,
    subtitle: str,
    out_file: Path,
    ma_windows: tuple[int, int] = (5, 10),
) -> None:
    if history.empty:
        return

    df = history.sort_values("trade_date").copy()
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    dnums = mdates.date2num(df["trade_date"])

    fig, ax = plt.subplots(figsize=(12, 6))

    # Candle body + wick fallback: if open/high/low missing, draw close-only line.
    has_ohlc = all(col in df.columns for col in ["open", "high", "low", "close"])
    if has_ohlc:
        width = 0.6
        for x, o, h, l, c in zip(dnums, df["open"], df["high"], df["low"], df["close"]):
            color = "#d62728" if c >= o else "#2ca02c"
            ax.vlines(x, l, h, color=color, linewidth=1.0, alpha=0.9)
            low = min(o, c)
            height = abs(c - o)
            if height == 0:
                ax.hlines(c, x - width / 2, x + width / 2, color=color, linewidth=1.2)
            else:
                ax.add_patch(
                    plt.Rectangle((x - width / 2, low), width, height, edgecolor=color, facecolor=color, alpha=0.65)
                )
    else:
        ax.plot(df["trade_date"], df["close"], color="#1f77b4", linewidth=1.5, label="close")

    for win in ma_windows:
        ma_col = f"ma{win}"
        df[ma_col] = df["close"].rolling(win).mean()
        ax.plot(df["trade_date"], df[ma_col], linewidth=1.2, label=ma_col.upper())

    ax.set_title(f"{title}\n{subtitle}", fontsize=11)
    ax.set_xlabel("Date")
    ax.set_ylabel("Price")
    ax.grid(alpha=0.2)
    ax.legend(loc="upper left")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    fig.autofmt_xdate(rotation=30)
    fig.tight_layout()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_file, dpi=150)
    plt.close(fig)


def save_pool_summary_csv(snapshots: list[StrongPoolSnapshot], out_file: Path) -> pd.DataFrame:
    rows = []
    for s in snapshots:
        rows.append(
            {
                "trade_date": s.trade_date,
                "sector_code": s.sector_code,
                "sector_name": s.sector_name,
                "latest_pct_change": s.latest_pct_change,
                "enter_dates": ",".join(pd.to_datetime(x).strftime("%Y-%m-%d") for x in s.enter_dates),
                "enter_count": len(s.enter_dates),
            }
        )
    frame = pd.DataFrame(rows).sort_values(["enter_count", "latest_pct_change"], ascending=[False, False])
    out_file.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out_file, index=False)
    return frame
