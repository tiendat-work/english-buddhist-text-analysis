from __future__ import annotations

from pathlib import Path

import pandas as pd

from config.settings import PATHS


def _read_csv(name: str, index_col=0) -> pd.DataFrame | None:
    path = PATHS.results / name
    if not path.exists():
        return None
    return pd.read_csv(path, index_col=index_col, encoding="utf-8")


def load_pca() -> pd.DataFrame | None:
    return _read_csv("pca_coords.csv")


def load_delta() -> pd.DataFrame | None:
    return _read_csv("delta_matrix.csv")


def load_mfw() -> pd.DataFrame | None:
    return _read_csv("mfw_table.csv")


def load_manifest() -> pd.DataFrame | None:
    return _read_csv("corpus_manifest.csv", index_col="label")


def load_attribution() -> pd.DataFrame | None:
    return _read_csv("unknown_attribution.csv", index_col=None)


def load_text(name: str) -> str | None:
    path = PATHS.results / name
    return path.read_text(encoding="utf-8") if path.exists() else None


def pca_path() -> Path | None:
    p = PATHS.results / "pca.png"
    return p if p.exists() else None


def dendrogram_path() -> Path | None:
    p = PATHS.results / "dendrogram.png"
    return p if p.exists() else None
