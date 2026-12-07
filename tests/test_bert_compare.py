from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis.bert_compare import bert_distance, bert_clusters, plot_bert_dendrogram


def _emb():
    rows = {
        "a1": [1.0, 0.0, 0.0, 0.0],
        "a2": [0.9, 0.1, 0.0, 0.0],
        "b1": [0.0, 0.0, 1.0, 0.0],
        "b2": [0.0, 0.0, 0.9, 0.1],
    }
    return pd.DataFrame.from_dict(rows, orient="index")


def test_bert_distance_symmetric_zero_diag():
    d = bert_distance(_emb()).to_numpy()
    assert np.allclose(np.diag(d), 0.0)
    assert np.allclose(d, d.T)


def test_bert_clusters_separate_groups():
    lab = bert_clusters(_emb(), k=2)
    assert lab["a1"] == lab["a2"]
    assert lab["b1"] == lab["b2"]
    assert lab["a1"] != lab["b1"]


def test_bert_dendrogram_writes_png(tmp_path):
    out = tmp_path / "bert.png"
    plot_bert_dendrogram(_emb(), out)
    assert out.exists() and out.stat().st_size > 0
