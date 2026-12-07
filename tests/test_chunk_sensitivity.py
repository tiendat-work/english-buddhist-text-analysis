from __future__ import annotations

import pytest

from src.analysis.chunk_sensitivity import analyze, split_chunks


def test_split_chunks_keeps_only_equal_nonoverlapping_slices():
    assert split_chunks("abcdefghijk", 4) == ["abcd", "efgh"]
    assert split_chunks("abcdefghijk", 4, offset=2) == ["cdef", "ghij"]
    assert split_chunks("abc", 4) == []
    with pytest.raises(ValueError):
        split_chunks("abcdef", 0)


def test_analyze_reproducible_and_treats_chi_as_two_documents():
    docs = {
        "target": "乃而之以" * 12,
        "T5": "乃而之以" * 12,
        "chi_a": "若則於其" * 12,
        "chi_b": "若則於其" * 12,
    }
    candidates = {"T5": "白法祖", "chi_a": "支謙", "chi_b": "支謙"}
    a = analyze(docs, "target", candidates, size=8, offset=0, n_resamples=50, seed=42)
    b = analyze(docs, "target", candidates, size=8, offset=0, n_resamples=50, seed=42)
    assert a == b
    assert a["target_chunks"] == 6
    assert a["target_wins"] == 6
    assert a["observed_gap"] > 0
    assert a["bootstrap_ci_low"] > 0


def test_analyze_rejects_insufficient_reference_chunks():
    docs = {"target": "之" * 20, "T5": "之" * 3,
            "chi_a": "而" * 20, "chi_b": "乎" * 20}
    with pytest.raises(ValueError, match="T5"):
        analyze(docs, "target", {"T5": "白法祖", "chi_a": "支謙",
                                 "chi_b": "支謙"}, size=5)
