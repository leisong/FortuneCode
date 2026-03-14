from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import pandas as pd


class DataFilter(Protocol):
    """Strategy protocol for configurable ranking conditions."""

    def __call__(self, frame: pd.DataFrame) -> pd.DataFrame:  # pragma: no cover - protocol
        ...


@dataclass(slots=True)
class TopByColumn:
    """Generic ranking strategy by numeric column."""

    column: str
    top_n: int
    ascending: bool = False

    def __call__(self, frame: pd.DataFrame) -> pd.DataFrame:
        ordered = frame.sort_values(by=self.column, ascending=self.ascending)
        return ordered.head(self.top_n).copy()


@dataclass(slots=True)
class AboveMovingAverage:
    """Filter rows where close > moving average."""

    window: int = 20

    def __call__(self, frame: pd.DataFrame) -> pd.DataFrame:
        if "close" not in frame.columns:
            return frame.copy()

        df = frame.copy()
        if "ts_code" in df.columns:
            df[f"ma_{self.window}"] = (
                df.groupby("ts_code", group_keys=False)["close"]
                .rolling(self.window)
                .mean()
                .reset_index(level=0, drop=True)
            )
        else:
            df[f"ma_{self.window}"] = df["close"].rolling(self.window).mean()
        return df[df["close"] > df[f"ma_{self.window}"]]


def add_macd(frame: pd.DataFrame, close_col: str = "close") -> pd.DataFrame:
    """Add MACD columns for later filtering."""

    df = frame.copy()
    ema12 = df[close_col].ewm(span=12, adjust=False).mean()
    ema26 = df[close_col].ewm(span=26, adjust=False).mean()
    df["dif"] = ema12 - ema26
    df["dea"] = df["dif"].ewm(span=9, adjust=False).mean()
    df["macd"] = 2 * (df["dif"] - df["dea"])
    return df
