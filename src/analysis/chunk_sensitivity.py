"""Conditional XUZI chunk sensitivity for the T0006/T0005 comparison.

Chunks are repeated measurements of texts, never independent author samples.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from config.settings import PATHS
from src.analysis.attribute_anonymous import TARGET, candidate_map, translator_map
from src.features.corpus import load_corpus
from src.features.xuzi_frequency import xuzi_table


def split_chunks(text: str, size: int, offset: int = 0) -> list[str]:
    if size <= 0 or offset < 0 or offset >= size:
        raise ValueError("size must be positive and 0 <= offset < size")
    return [text[i:i + size] for i in range(offset, len(text) - size + 1, size)]


def analyze(
    docs: dict[str, str], target: str, candidates: dict[str, str], *,
    size: int = 4000, offset: int = 0, n_resamples: int = 2000, seed: int = 2026,
) -> dict:
    if target not in docs or any(label not in docs for label in candidates):
        raise ValueError("target and all candidate documents must be present")
    if n_resamples < 1:
        raise ValueError("n_resamples must be positive")
    t5 = [k for k, v in candidates.items() if v == "白法祖"]
    chi = [k for k, v in candidates.items() if v == "支謙"]
    if len(t5) != 1 or len(chi) != 2:
        raise ValueError("comparison requires one 白法祖 and two 支謙 documents")

    # Fit feature scale on whole documents, as in the original attribution.
    whole = xuzi_table({target: docs[target], **{k: docs[k] for k in candidates}})
    sd = whole.std(axis=0, ddof=0)
    keep = sd[sd > 0].index
    if len(keep) == 0:
        raise ValueError("no varying XUZI features")
    center = whole[keep].mean(axis=0)
    z = (whole[keep] - center) / sd[keep]
    baseline_t5 = float(np.abs(z.loc[target] - z.loc[t5[0]]).mean())
    baseline_chi = float(np.mean([np.abs(z.loc[target] - z.loc[k]).mean() for k in chi]))

    chunks = {k: split_chunks(docs[k], size, offset) for k in (target, *candidates)}
    for k in (target, *t5, *chi):
        if not chunks[k]:
            raise ValueError(f"{k} has no full-length chunks at size={size}, offset={offset}")
    excluded = [k for k in candidates if not chunks[k]]
    labeled = {f"{k}#{i}": text for k, texts in chunks.items()
               for i, text in enumerate(texts)}
    cz = ((xuzi_table(labeled)[keep] - center) / sd[keep]).to_numpy(dtype=float)
    keys = list(labeled)
    by_doc = {k: cz[[i for i, name in enumerate(keys) if name.startswith(f"{k}#")]]
              for k, texts in chunks.items() if texts}
    source = by_doc[target]

    def distances(left: np.ndarray, right: np.ndarray) -> np.ndarray:
        return np.abs(left[:, None, :] - right[None, :, :]).mean(axis=2)

    per_doc = {k: distances(source, by_doc[k]) for k in candidates if k not in excluded}
    per_target = {k: d.mean(axis=1) for k, d in per_doc.items()}
    t5_distance = per_target[t5[0]]
    chi_distance = np.mean([per_target[k] for k in chi], axis=0)
    wins = int(np.sum(t5_distance < chi_distance))
    nearest = [min(per_target, key=lambda k: per_target[k][i])
               for i in range(len(source))]

    # Resample blocks WITHIN each document. Never resample translator labels or
    # count chunks as independent authors. The interval is conditional on these texts.
    rng = np.random.default_rng(seed)
    gaps = np.empty(n_resamples)
    for i in range(n_resamples):
        ti = rng.integers(len(source), size=len(source))
        means = {}
        for k in (*t5, *chi):
            d = per_doc[k]
            ri = rng.integers(d.shape[1], size=d.shape[1])
            means[k] = float(d[np.ix_(ti, ri)].mean())
        gaps[i] = np.mean([means[k] for k in chi]) - means[t5[0]]

    return {
        "size": size, "offset": offset, "target_chunks": len(source),
        "target_coverage": len(source) * size / len(docs[target]),
        "t5_chunks": len(by_doc[t5[0]]),
        "chi_chunks": {k: len(by_doc[k]) for k in chi},
        "excluded_short_candidates": excluded,
        "baseline_gap": baseline_chi - baseline_t5,
        "observed_gap": float(chi_distance.mean() - t5_distance.mean()),
        "target_wins": wins,
        "nearest_t5": nearest.count(t5[0]),
        "bootstrap_ci_low": float(np.quantile(gaps, .025)),
        "bootstrap_ci_high": float(np.quantile(gaps, .975)),
        "bootstrap_fraction_nonpositive": float(np.mean(gaps <= 0)),
        "n_resamples": n_resamples, "seed": seed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resamples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args(argv)
    corpus = load_corpus()
    cmap = candidate_map(translator_map())
    rows = [analyze(corpus, TARGET, cmap, size=size, offset=offset,
                    n_resamples=args.resamples, seed=args.seed)
            for size in (3000, 5000) for offset in (0, size // 2)]
    out = PATHS.results / "chunk_sensitivity.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[chunk-sensitivity] {len(rows)} settings -> {out}")
    for r in rows:
        print(f"{r['size']} offset={r['offset']}: T5 closer than Chi in "
              f"{r['target_wins']}/{r['target_chunks']} T6 chunks; "
              f"gap={r['observed_gap']:.4f}; "
              f"conditional 95% interval=[{r['bootstrap_ci_low']:.4f}, "
              f"{r['bootstrap_ci_high']:.4f}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
