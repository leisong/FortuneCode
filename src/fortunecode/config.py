from dataclasses import dataclass
import os


@dataclass(slots=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    tushare_token: str
    top_sector_count: int = 3
    top_stock_count: int = 3
    sector_type: str = "I"

    @classmethod
    def from_env(cls) -> "Settings":
        token = os.getenv("TUSHARE_TOKEN", "").strip()
        if not token:
            raise ValueError("TUSHARE_TOKEN is required.")

        sector_type = os.getenv("SECTOR_TYPE", "I").strip().upper()
        if not sector_type:
            sector_type = "I"

        return cls(
            tushare_token=token,
            top_sector_count=int(os.getenv("TOP_SECTOR_COUNT", "3")),
            top_stock_count=int(os.getenv("TOP_STOCK_COUNT", "3")),
            sector_type=sector_type,
        )
