from __future__ import annotations

import numpy as np
import pandas as pd


def normalize_01(series: pd.Series, reverse: bool = False) -> pd.Series:
    s = series.astype(float)
    if s.empty:
        return s
    lo = float(s.min())
    hi = float(s.max())
    if np.isclose(lo, hi):
        base = pd.Series(np.full(len(s), 0.5), index=s.index)
    else:
        base = (s - lo) / (hi - lo)
    return 1.0 - base if reverse else base


def add_composite_score(
    frame: pd.DataFrame,
    rise_col: str,
    adjust_col: str,
    rise_weight: float,
    adjust_weight: float,
    out_col: str,
) -> pd.DataFrame:
    if frame.empty:
        return frame.copy()
    out = frame.copy()
    out["rise_score"] = normalize_01(out[rise_col], reverse=False)
    out["adjust_score"] = normalize_01(out[adjust_col], reverse=True)
    out[out_col] = adjust_weight * out["adjust_score"] + rise_weight * out["rise_score"]
    return out
