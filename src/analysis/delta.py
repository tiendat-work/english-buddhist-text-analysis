from __future__ import annotations

import numpy as np
import pandas as pd


def delta_matrix(z: pd.DataFrame) -> pd.DataFrame:
    if z.shape[1] == 0:
        raise ValueError(
            "feature matrix has 0 features (all zero-variance?) — cannot compute "
            "Delta; check the corpus has >1 document with varying features."
        )
    if z.isnull().any().any():
        raise ValueError("feature matrix contains NaN; z-score/clean it first")
    X = z.to_numpy(dtype=float)
    diff = np.abs(X[:, None, :] - X[None, :, :]).sum(axis=2)
    dist = diff / X.shape[1]
    return pd.DataFrame(dist, index=z.index, columns=z.index)


def nearest(dist: pd.DataFrame, target: str, k: int | None = None) -> pd.Series:
    if target not in dist.index:
        raise KeyError(f"{target!r} not in distance matrix")
    s = dist.loc[target].drop(labels=[target]).sort_values()
    return s.head(k) if k else s


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    from src.features.feature_matrix import load
    mpath = PATHS.results / "feature_matrix_z.csv"
    if not mpath.exists():
        print("[delta] run feature_matrix first (results/feature_matrix_z.csv missing).")
        return 1
    z = load(mpath)
    dist = delta_matrix(z)
    out = PATHS.results / "delta_matrix.csv"
    dist.to_csv(out, encoding="utf-8")
    print(f"[delta] {dist.shape[0]}x{dist.shape[0]} Delta matrix -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
