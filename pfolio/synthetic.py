"""Synthetic files in Ken French's CSV layout, used by the tests and by `--synthetic` smoke runs.
Never used for the published results."""
from __future__ import annotations

import numpy as np
import pandas as pd

INDUSTRIES = ["NoDur", "Durbl", "Manuf", "Enrgy", "Chems", "BusEq", "Telcm", "Utils", "Shops", "Hlth", "Money", "Other"]


def _table(title: str, idx: list[str], cols: list[str], data: np.ndarray) -> list[str]:
    lines = [f"  {title}", "," + ",".join(f"{c:>6}" for c in cols)]
    lines += [f"{d}," + ",".join(f"{v:8.2f}" for v in row) for d, row in zip(idx, data)]
    return lines + [""]


def french_files(months: int = 480, seed: int = 0) -> tuple[str, str]:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("1960-01-31", periods=months, freq="ME").strftime("%Y%m").tolist()
    n = len(INDUSTRIES)
    beta = rng.uniform(0.6, 1.4, n)
    mkt = rng.standard_t(5, months) * 3.5 + 0.6
    ind = beta * mkt[:, None] + rng.normal(0, 2.5, (months, n)) + 0.1
    rf = np.full((months, 1), 0.3)
    intro = ["This file was created using a synthetic generator.", ""]
    ind_txt = "\n".join(intro + _table("Average Value Weighted Returns -- Monthly", dates, INDUSTRIES, ind)
                        + _table("Average Equal Weighted Returns -- Monthly", dates, INDUSTRIES, ind * 1.1)
                        + [" Annual Factors: January-December ", ",Mkt-RF", "1960,   12.00", ""])
    fac = np.column_stack([mkt - 0.3, rng.normal(0, 2, months), rng.normal(0, 2, months), rf[:, 0]])
    fac_txt = "\n".join(intro + _table("", dates, ["Mkt-RF", "SMB", "HML", "RF"], fac)
                        + [" Annual Factors: January-December ", ",Mkt-RF,SMB,HML,RF", "1960,1,2,3,4"])
    return ind_txt, fac_txt
