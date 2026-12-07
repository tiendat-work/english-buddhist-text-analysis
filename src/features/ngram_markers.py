from __future__ import annotations

from collections import Counter

import pandas as pd

from config.settings import NGRAM, DDB_FILE


def load_ddb_terms(path=DDB_FILE) -> set[str]:
    terms: set[str] = set()
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                t = line.strip()
                if t and not t.startswith("#"):
                    terms.add(t)
    except FileNotFoundError:
        pass
    return terms


def char_ngrams(text: str, min_n: int, max_n: int) -> list[str]:
    grams: list[str] = []
    L = len(text)
    for n in range(min_n, max_n + 1):
        if L < n:
            continue
        for i in range(L - n + 1):
            grams.append(text[i:i + n])
    return grams


def _is_topic_term(gram: str, ddb: set[str]) -> bool:
    return any(term in gram for term in ddb)


def select_markers(
    docs: dict[str, str],
    cfg=NGRAM,
    ddb: set[str] | None = None,
) -> list[str]:
    if cfg.filter_ddb and ddb is None:
        ddb = load_ddb_terms()
    ddb = ddb or set()
    doc_freq: Counter[str] = Counter()
    for text in docs.values():
        present = set(char_ngrams(text, cfg.min_n, cfg.max_n))
        doc_freq.update(present)
    candidates = []
    for gram, df in doc_freq.items():
        if df < cfg.min_doc_freq:
            continue
        if cfg.filter_ddb and _is_topic_term(gram, ddb):
            continue
        candidates.append((gram, df))
    candidates.sort(key=lambda kv: (-kv[1], kv[0]))
    return [g for g, _ in candidates[:cfg.top_k]]


def ngram_table(docs: dict[str, str], cfg=NGRAM, ddb: set[str] | None = None) -> pd.DataFrame:
    markers = select_markers(docs, cfg, ddb)
    marker_set = set(markers)
    rows: dict[str, list[float]] = {}
    for label, text in docs.items():
        grams = char_ngrams(text, cfg.min_n, cfg.max_n)
        n = len(grams) or 1
        counts = Counter(g for g in grams if g in marker_set)
        rows[label] = [counts.get(m, 0) / n for m in markers]
    return pd.DataFrame.from_dict(rows, orient="index", columns=markers)


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    from .corpus import load_corpus
    PATHS.ensure()
    docs = load_corpus()
    if not docs:
        print("[ngram] no documents in data/clean — run build_corpus first.")
        return 1
    df = ngram_table(docs)
    out = PATHS.results / "ngram_markers.csv"
    df.to_csv(out, encoding="utf-8")
    print(f"[ngram] {df.shape[0]} docs x {df.shape[1]} markers -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
