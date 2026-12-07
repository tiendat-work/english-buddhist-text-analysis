from __future__ import annotations

import numpy as np

from src.features.feature_matrix import build_matrix, zscore
from src.analysis.delta import delta_matrix, nearest
from src.analysis.pca_cluster import (pca_coords, clusters, plot_pca, plot_dendrogram,
                                      translators_from_labels, cluster_report)
from src.analysis.attribute_unknown import attribute


def _z(corpus):
    return zscore(build_matrix(corpus, use_ngram=True, use_mfw=True, use_xuzi=True))


def test_delta_matrix_symmetric_zero_diagonal(synthetic_corpus):
    dist = delta_matrix(_z(synthetic_corpus))
    d = dist.to_numpy()
    assert np.allclose(np.diag(d), 0.0)
    assert np.allclose(d, d.T)
    assert (d >= 0).all()


def test_delta_groups_same_style_closest(synthetic_corpus):
    dist = delta_matrix(_z(synthetic_corpus))
    assert nearest(dist, "T0001_A").index[0] == "T0002_A"
    assert nearest(dist, "T0003_B").index[0] == "T0004_B"


def test_clusters_separate_A_from_B(synthetic_corpus):
    dist = delta_matrix(_z(synthetic_corpus))
    lab = clusters(dist, k=2)
    assert lab["T0001_A"] == lab["T0002_A"]
    assert lab["T0003_B"] == lab["T0004_B"]
    assert lab["T0001_A"] != lab["T0003_B"]


def test_pca_coords_shape(synthetic_corpus):
    coords = pca_coords(_z(synthetic_corpus), n_components=2)
    assert coords.shape[0] == 4
    assert "PC1" in coords.columns
    assert "explained_variance_ratio" in coords.attrs


def test_plots_write_png(synthetic_corpus, tmp_path):
    z = _z(synthetic_corpus)
    dist = delta_matrix(z)
    p1 = plot_pca(pca_coords(z), tmp_path / "pca.png")
    p2 = plot_dendrogram(dist, tmp_path / "dendro.png")
    assert p1.exists() and p1.stat().st_size > 0
    assert p2.exists() and p2.stat().st_size > 0


def test_translators_from_labels_and_grouped_pca(synthetic_corpus, tmp_path):
    g = translators_from_labels(synthetic_corpus.keys())
    assert g["T0001_A"] == "A" and g["T0003_B"] == "B"
    p = plot_pca(pca_coords(_z(synthetic_corpus)), tmp_path / "pca_grouped.png", groups=g)
    assert p.exists() and p.stat().st_size > 0


def test_cluster_report_recovers_two_styles(synthetic_corpus):
    dist = delta_matrix(_z(synthetic_corpus))
    g = translators_from_labels(synthetic_corpus.keys())
    ari, table = cluster_report(dist, g)
    assert ari == 1.0
    assert set(table.columns) == {"translator", "cluster"}


def test_attribution_picks_correct_translator(synthetic_corpus):
    dist = delta_matrix(_z(synthetic_corpus))
    labels = {"T0002_A": "A", "T0003_B": "B", "T0004_B": "B"}
    res = attribute(dist, "T0001_A", labels)
    assert res.best() == "A"
    assert "T0001_A" in res.to_markdown()


from src.analysis.attribute_anonymous import (
    NGRAM_FEATURES, STYLE_FEATURES, attribute_on, candidate_map)


def test_candidate_map_excludes_non_single_hand_and_contested():
    tmap = {
        "T0006_失譯": "失譯",
        "T0007_法顯": "法顯",
        "T0005_白法祖": "白法祖",
        "T0263_竺法護": "竺法護",
        "T1425_佛陀跋陀羅共法顯": "佛陀跋陀羅共法顯",
        "T0210_吳-維祇難等": "吳 維祇難等",
        "T2085_法顯記": "法顯記",
    }
    cmap = candidate_map(tmap, target="T0006_失譯")
    assert set(cmap) == {"T0005_白法祖", "T0263_竺法護"}
    assert "失譯" not in cmap.values()


def test_attribute_on_ranks_same_style_first(synthetic_corpus):
    cmap = {"T0002_A": "A", "T0003_B": "B", "T0004_B": "B"}
    for feats in (STYLE_FEATURES, NGRAM_FEATURES):
        use = {**feats, "use_ngram": True}
        res = attribute_on(synthetic_corpus, "T0001_A", cmap, use)
        assert res.best() == "A"
