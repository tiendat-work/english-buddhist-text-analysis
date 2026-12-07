from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from config.settings import PATHS
from src.features.corpus import load_corpus
from src.features.ngram_markers import char_ngrams
from .delta import delta_matrix


def python_delta_stylo_like(docs: dict[str, str], ngram: int = 3, top_n: int = 100) -> pd.DataFrame:
    total: Counter[str] = Counter()
    for t in docs.values():
        total.update(char_ngrams(t, ngram, ngram))
    vocab = [g for g, _ in sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]]
    rows = {}
    for lab, t in docs.items():
        grams = char_ngrams(t, ngram, ngram)
        n = len(grams) or 1
        c = Counter(grams)
        rows[lab] = [c.get(v, 0) / n for v in vocab]
    m = pd.DataFrame.from_dict(rows, orient="index", columns=vocab)
    z = (m - m.mean()) / m.std(ddof=0)
    z = z.loc[:, z.std(ddof=0) > 0]
    return delta_matrix(z)


def compare(py: pd.DataFrame, r: pd.DataFrame) -> dict:
    r = r.copy()
    r.index = [str(i) for i in r.index]
    r.columns = [str(c) for c in r.columns]
    common = [c for c in py.index if c in r.index]
    a = py.loc[common, common].to_numpy()
    b = r.loc[common, common].to_numpy()
    iu = np.triu_indices(len(common), k=1)
    rho, p = spearmanr(a[iu], b[iu])
    agree = sum(
        py.loc[d, [c for c in common if c != d]].idxmin()
        == r.loc[d, [c for c in common if c != d]].idxmin()
        for d in common
    )
    return {"n": len(common), "spearman": float(rho), "p_value": float(p),
            "nn_agreement": agree}


def main(argv: list[str] | None = None) -> int:
    r_path = PATHS.results / "delta_matrix_R.csv"
    if not r_path.exists():
        print("[cross_check] run `Rscript stylo/delta_pca.R data/clean results` first.")
        return 1
    docs = load_corpus()
    py = python_delta_stylo_like(docs)
    r = pd.read_csv(r_path, index_col=0)
    res = compare(py, r)
    print(f"[cross_check] Python vs R Delta (aligned char-3gram top-100): "
          f"rho={res['spearman']:.3f} (p={res['p_value']:.2g}), "
          f"NN agree={res['nn_agreement']}/{res['n']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
