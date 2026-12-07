from __future__ import annotations

import math

from src.features.mfw_extractor import mfw_table, most_frequent_units
from src.features.ngram_markers import char_ngrams, ngram_table, select_markers
from src.features.xuzi_frequency import xuzi_table
from src.features.feature_matrix import build_matrix, zscore
from config.settings import NgramConfig


def test_mfw_relative_frequencies_sum_to_one(synthetic_corpus):
    df = mfw_table(synthetic_corpus, top_n=1000, unit="char")
    for _, row in df.iterrows():
        assert math.isclose(row.sum(), 1.0, rel_tol=1e-9)


def test_mfw_top_n_limits_columns(synthetic_corpus):
    df = mfw_table(synthetic_corpus, top_n=3, unit="char")
    assert df.shape[1] == 3
    assert list(df.columns) == most_frequent_units(synthetic_corpus, 3, "char")


def test_xuzi_counts_function_words(synthetic_corpus):
    df = xuzi_table(synthetic_corpus)
    assert df.loc["T0001_A", "之"] > 0
    assert df.loc["T0003_B", "之"] == 0


def test_char_ngrams_counts():
    grams = char_ngrams("如是我聞", 2, 3)
    assert "如是" in grams and "是我" in grams and "我聞" in grams
    assert "如是我" in grams and "是我聞" in grams
    assert len(grams) == 5


def test_ngram_ddb_filter_drops_buddhist_terms(synthetic_corpus):
    cfg = NgramConfig(min_n=2, max_n=2, min_doc_freq=1, top_k=1000, filter_ddb=True)
    ddb = {"如來", "菩薩", "世尊", "比丘"}
    markers = select_markers(synthetic_corpus, cfg, ddb)
    assert "如來" not in markers
    assert "菩薩" not in markers
    assert "之乎" in markers


def test_ngram_ddb_filter_keeps_substrings_of_longer_terms():
    corpus = {
        "d1": "波羅波羅之乎波羅之乎波羅之乎" * 2,
        "d2": "波羅波羅而以波羅而以波羅而以" * 2,
    }
    cfg = NgramConfig(min_n=2, max_n=2, min_doc_freq=1, top_k=1000, filter_ddb=True)
    ddb = {"波羅蜜", "般若波羅蜜多", "如來"}
    markers = select_markers(corpus, cfg, ddb)
    assert "波羅" in markers


def test_ngram_ddb_filter_drops_ngram_containing_term():
    corpus = {"d1": "佛說佛說甲乙佛說甲乙", "d2": "佛說佛說丙丁佛說丙丁"}
    cfg = NgramConfig(min_n=3, max_n=3, min_doc_freq=1, top_k=1000, filter_ddb=True)
    ddb = {"佛"}
    markers = select_markers(corpus, cfg, ddb)
    assert all("佛" not in m for m in markers)


def test_ngram_doc_freq_threshold(synthetic_corpus):
    cfg = NgramConfig(min_n=2, max_n=2, min_doc_freq=4, top_k=1000, filter_ddb=False)
    markers = select_markers(synthetic_corpus, cfg)
    for m in markers:
        present = sum(1 for t in synthetic_corpus.values() if m in t)
        assert present >= 4


def test_zscore_drops_zero_variance_and_no_nan(synthetic_corpus):
    raw = build_matrix(synthetic_corpus, use_ngram=True, use_mfw=True, use_xuzi=True)
    z = zscore(raw)
    assert not z.isnull().any().any()
    for col in z.columns:
        assert math.isclose(z[col].std(ddof=0), 1.0, rel_tol=1e-6) or z[col].std(ddof=0) > 0
