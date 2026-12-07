from __future__ import annotations

from src.preprocess.cbeta_xml_parser import CbetaXmlParser, GAIJI_PLACEHOLDER
from src.preprocess.text_cleaner import clean, han_only
from src.preprocess import segmenter as seg


def test_parser_keeps_lemma_drops_variant_and_note(sample_tei):
    parsed = CbetaXmlParser().parse_string(sample_tei)
    assert "佛" in parsed.text
    assert "世尊" not in parsed.text
    assert "modern editor note" not in parsed.text
    assert "note" not in parsed.text
    assert parsed.variant_readings_dropped == 1


def test_parser_metadata_and_gaiji(sample_tei):
    parsed = CbetaXmlParser().parse_string(sample_tei)
    assert parsed.translator == "竺法護"
    assert parsed.t_number == "T0005"
    assert parsed.title == "測試經"
    assert parsed.n_gaiji == 1
    assert GAIJI_PLACEHOLDER in parsed.text
    assert parsed.label() == "T0005_竺法護"


def test_parser_preserves_reading_order(sample_tei):
    parsed = CbetaXmlParser().parse_string(sample_tei)
    t = parsed.text
    assert t.index("如是我聞") < t.index("一時") < t.index("佛") < t.index("在")


def test_cleaner_han_only_and_gaiji_removal(sample_tei):
    parsed = CbetaXmlParser().parse_string(sample_tei)
    cleaned = clean(parsed.text, mode="han")
    assert GAIJI_PLACEHOLDER not in cleaned
    assert "。" not in cleaned and "," not in cleaned
    assert all("一" <= c <= "鿿" for c in cleaned)


def test_han_only_strips_latin_digits_punct():
    assert han_only("如是1,2 abc我聞。") == "如是我聞"


def test_character_segmenter():
    s = seg.CharacterSegmenter()
    assert s.segment("如是我聞") == ["如", "是", "我", "聞"]


def test_boundary_f1_perfect_and_partial():
    gold = ["如是", "我", "聞"]
    perfect = seg.boundary_f1(["如是", "我", "聞"], gold)
    assert perfect.f1 == 1.0
    partial = seg.boundary_f1(["如", "是", "我", "聞"], gold)
    assert 0.0 < partial.f1 < 1.0


def test_boundary_f1_rejects_mismatched_chars():
    import pytest
    with pytest.raises(ValueError):
        seg.boundary_f1(["如是"], ["我聞"])


def test_evaluate_micro_average():
    s = seg.CharacterSegmenter()
    gold_pairs = [("如是我聞", ["如是", "我聞"])]
    score = seg.evaluate(s, gold_pairs)
    assert 0.0 < score.f1 < 1.0
    assert score.n_gold_boundaries == 1


def test_llm_segmenter_unavailable_without_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    s = seg.LlmSegmenter()
    assert not s.available()
    import pytest
    with pytest.raises(RuntimeError):
        s.segment("如是我聞")
