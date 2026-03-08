from dataclasses import dataclass


@dataclass(slots=True)
class SectorRank:
    sector_code: str
    sector_name: str
    pct_change: float
    rank: int


@dataclass(slots=True)
class StockRank:
    sector_code: str
    stock_code: str
    stock_name: str
    pct_change: float
    rank: int
