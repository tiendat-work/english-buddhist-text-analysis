from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable, Protocol

import regex as re

_SENT_SPLIT = re.compile(r"(?<=[。！？；\n])")


def split_sentences(text: str) -> list[str]:
    parts = [s.strip() for s in _SENT_SPLIT.split(text) if s.strip()]
    return parts or ([text.strip()] if text.strip() else [])


class Segmenter(Protocol):
    def segment(self, sentence: str) -> list[str]: ...


class CharacterSegmenter:
    name = "character"

    def segment(self, sentence: str) -> list[str]:
        return [c for c in sentence if not c.isspace()]


class LlmSegmenter:
    name = "llm"

    def __init__(
        self,
        api_key_env: str = "ANTHROPIC_API_KEY",
        model: str = "claude-haiku-4-5-20251001",
        cache_dir: str | os.PathLike | None = None,
    ):
        self.api_key = os.environ.get(api_key_env)
        self.model = model
        self.cache_dir = cache_dir

    def available(self) -> bool:
        return bool(self.api_key)

    def segment(self, sentence: str) -> list[str]:
        if not self.available():
            raise RuntimeError(
                "LlmSegmenter has no API key; use CharacterSegmenter or set the key."
            )
        try:
            import anthropic  # type: ignore
        except ImportError as e:  # pragma: no cover - environment dependent
            raise RuntimeError("pip install anthropic to use LlmSegmenter") from e
        client = anthropic.Anthropic(api_key=self.api_key)
        prompt = (
            "Segment this Literary Chinese sentence into words. "
            "Return ONLY the words separated by single spaces, nothing else:\n\n"
            + sentence
        )
        resp = client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        out = "".join(block.text for block in resp.content if block.type == "text")
        return out.split()


@dataclass
class SegmentationScore:
    precision: float
    recall: float
    f1: float
    n_gold_boundaries: int


def _boundary_set(words: list[str]) -> set[int]:
    bounds, pos = set(), 0
    for w in words[:-1]:
        pos += len(w)
        bounds.add(pos)
    return bounds


def boundary_f1(pred_words: list[str], gold_words: list[str]) -> SegmentationScore:
    if "".join(pred_words) != "".join(gold_words):
        raise ValueError("pred and gold cover different characters; cannot compare")
    p, g = _boundary_set(pred_words), _boundary_set(gold_words)
    tp = len(p & g)
    precision = tp / len(p) if p else 1.0
    recall = tp / len(g) if g else 1.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return SegmentationScore(precision, recall, f1, len(g))


def evaluate(seg: Segmenter, gold_pairs: list[tuple[str, list[str]]]) -> SegmentationScore:
    tp = fp = fn = 0
    for raw, gold in gold_pairs:
        pred = seg.segment(raw)
        p, g = _boundary_set(pred), _boundary_set(gold)
        tp += len(p & g)
        fp += len(p - g)
        fn += len(g - p)
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return SegmentationScore(precision, recall, f1, tp + fn)


def load_gold(path: str | os.PathLike) -> list[tuple[str, list[str]]]:
    pairs: list[tuple[str, list[str]]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            words = line.split()
            pairs.append(("".join(words), words))
    return pairs
