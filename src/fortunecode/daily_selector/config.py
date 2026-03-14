from dataclasses import dataclass


@dataclass(slots=True)
class StrategyConfig:
    """Centralized parameters for sector/stock pullback selection."""

    top_k_sectors: int = 3
    lookback_days: int = 10
    top_m_sectors: int = 3
    top_j_stocks: int = 10

    min_adjust_days: int = 2
    max_adjust_days: int = 3
    max_adjust_ratio: float = 0.35
    min_rise_pct: float = 0.05

    sector_adjust_weight: float = 0.5
    sector_rise_weight: float = 0.5
    stock_adjust_weight: float = 0.5
    stock_rise_weight: float = 0.5
