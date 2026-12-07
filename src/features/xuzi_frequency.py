from __future__ import annotations

import pandas as pd
import regex as re

from config.settings import XUZI_FILE


def _overlap_count(text: str, word: str) -> int:
    if len(word) == 1:
        return text.count(word)
    return len(re.findall(f"(?={re.escape(word)})", text))


def load_xuzi(path=XUZI_FILE) -> list[str]:
    words: list[str] = []
    seen: set[str] = set()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            w = line.strip()
            if not w or w.startswith("#") or w in seen:
                continue
            seen.add(w)
            words.append(w)
    return words


def xuzi_table(docs: dict[str, str], words: list[str] | None = None) -> pd.DataFrame:
    words = words if words is not None else load_xuzi()
    rows: dict[str, list[float]] = {}
    for label, text in docs.items():
        n = len(text) or 1
        rows[label] = [_overlap_count(text, w) / n for w in words]
    return pd.DataFrame.from_dict(rows, orient="index", columns=words)


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    from .corpus import load_corpus
    PATHS.ensure()
    docs = load_corpus()
    if not docs:
        print("[xuzi] no documents in data/clean — run build_corpus first.")
        return 1
    df = xuzi_table(docs)
    out = PATHS.results / "xuzi_table.csv"
    df.to_csv(out, encoding="utf-8")
    print(f"[xuzi] {df.shape[0]} docs x {df.shape[1]} function words -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
