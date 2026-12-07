from __future__ import annotations

import pandas as pd


def mfw_compare(mfw: pd.DataFrame, labels: list[str], top: int = 30) -> pd.DataFrame:
    sel = mfw.loc[[l for l in labels if l in mfw.index]]
    if sel.empty:
        return pd.DataFrame()
    order = sel.sum(axis=0).sort_values(ascending=False).head(top).index
    return sel[order].T
