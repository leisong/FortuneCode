from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(slots=True)
class PatternMetrics:
    start_date: pd.Timestamp | None
    start_price: float
    high_date: pd.Timestamp | None
    high_price: float
    rise_pct: float
    in_adjustment: bool
    adjust_days: int
    adjust_low_price: float
    adjust_ratio: float
    current_price: float


def detect_pattern(window: pd.DataFrame, price_col: str = "close", date_col: str = "trade_date") -> PatternMetrics | None:
    """
    Pattern detection on a trailing window without future leakage.

    Assumptions:
    - `window` is already filtered to dates <= evaluation date.
    - `price_col` uses close price as stage reference.
    """
    if window.empty or price_col not in window.columns:
        return None

    ordered = window.sort_values(date_col).reset_index(drop=True)
    prices = ordered[price_col].astype(float)
    dates = pd.to_datetime(ordered[date_col])

    high_idx = int(prices.idxmax())
    high_price = float(prices.iloc[high_idx])
    high_date = dates.iloc[high_idx]

    rise_slice = prices.iloc[: high_idx + 1]
    start_idx = int(rise_slice.idxmin())
    start_price = float(prices.iloc[start_idx])
    start_date = dates.iloc[start_idx]

    denom = high_price - start_price
    rise_pct = float(denom / start_price) if start_price > 0 else np.nan

    adjust_days = max(len(prices) - high_idx - 1, 0)
    current_price = float(prices.iloc[-1])
    in_adjustment = adjust_days >= 2 and current_price < high_price

    if adjust_days > 0:
        adjust_low_price = float(prices.iloc[high_idx + 1 :].min())
    else:
        adjust_low_price = high_price

    if denom <= 0:
        adjust_ratio = np.nan
    else:
        adjust_ratio = float((high_price - adjust_low_price) / denom)

    return PatternMetrics(
        start_date=start_date,
        start_price=start_price,
        high_date=high_date,
        high_price=high_price,
        rise_pct=rise_pct,
        in_adjustment=in_adjustment,
        adjust_days=adjust_days,
        adjust_low_price=adjust_low_price,
        adjust_ratio=adjust_ratio,
        current_price=current_price,
    )
