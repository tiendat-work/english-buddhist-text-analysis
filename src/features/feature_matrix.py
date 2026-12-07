from __future__ import annotations

import pandas as pd

from .corpus import load_corpus
from .mfw_extractor import mfw_table
from .ngram_markers import ngram_table
from .xuzi_frequency import xuzi_table


def build_matrix(
    docs: dict[str, str] | None = None,
    *,
    use_ngram: bool = True,
    use_mfw: bool = False,
    use_xuzi: bool = False,
) -> pd.DataFrame:
    docs = docs if docs is not None else load_corpus()
    if not docs:
        raise ValueError("empty corpus — run build_corpus first")
    blocks: list[pd.DataFrame] = []
    if use_ngram:
        blocks.append(ngram_table(docs).add_prefix("ng:"))
    if use_mfw:
        blocks.append(mfw_table(docs).add_prefix("mfw:"))
    if use_xuzi:
        blocks.append(xuzi_table(docs).add_prefix("xz:"))
    if not blocks:
        raise ValueError("no feature block selected")
    return pd.concat(blocks, axis=1)


def zscore(matrix: pd.DataFrame) -> pd.DataFrame:
    std = matrix.std(axis=0, ddof=0)
    keep = std[std > 0].index
    m = matrix[keep]
    return (m - m.mean(axis=0)) / m.std(axis=0, ddof=0)


def save(matrix: pd.DataFrame, path) -> None:
    matrix.to_csv(path, encoding="utf-8")


def load(path) -> pd.DataFrame:
    return pd.read_csv(path, index_col=0, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    PATHS.ensure()
    docs = load_corpus()
    if not docs:
        print("[feature_matrix] no documents in data/clean — run build_corpus first.")
        return 1
    raw = build_matrix(docs, use_ngram=True, use_mfw=True, use_xuzi=True)
    z = zscore(raw)
    save(z, PATHS.results / "feature_matrix_z.csv")
    print(f"[feature_matrix] {z.shape[0]} docs x {z.shape[1]} features (z-scored) "
          f"-> results/feature_matrix_z.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
