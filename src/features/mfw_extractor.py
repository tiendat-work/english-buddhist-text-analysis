from __future__ import annotations

from collections import Counter

import pandas as pd

from config.settings import MFW


def _units(text: str, unit: str) -> list[str]:
    if unit == "char":
        return [c for c in text if not c.isspace()]
    if unit == "word":
        return text.split()
    raise ValueError(f"unit must be 'char' or 'word', got {unit!r}")


def most_frequent_units(docs: dict[str, str], top_n: int, unit: str) -> list[str]:
    total: Counter[str] = Counter()
    for text in docs.values():
        total.update(_units(text, unit))
    ranked = sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))
    return [u for u, _ in ranked[:top_n]]


def mfw_table(
    docs: dict[str, str],
    top_n: int | None = None,
    unit: str | None = None,
) -> pd.DataFrame:
    top_n = top_n or MFW.top_n
    unit = unit or MFW.unit
    vocab = most_frequent_units(docs, top_n, unit)
    rows: dict[str, list[float]] = {}
    for label, text in docs.items():
        units = _units(text, unit)
        n = len(units) or 1
        counts = Counter(units)
        rows[label] = [counts.get(u, 0) / n for u in vocab]
    return pd.DataFrame.from_dict(rows, orient="index", columns=vocab)


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    from .corpus import load_corpus
    PATHS.ensure()
    docs = load_corpus()
    if not docs:
        print("[mfw] no documents in data/clean — run build_corpus first.")
        return 1
    df = mfw_table(docs)
    out = PATHS.results / "mfw_table.csv"
    df.to_csv(out, encoding="utf-8")
    print(f"[mfw] {df.shape[0]} docs x {df.shape[1]} MFW units -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
