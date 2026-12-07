from __future__ import annotations

import regex as re

from .cbeta_xml_parser import GAIJI_PLACEHOLDER

_PUNCT = re.compile(r"[\p{P}\p{S}\s]+")
_NON_HAN = re.compile(r"[^\p{Han}]+")


def strip_punct_ws(text: str) -> str:
    return _PUNCT.sub("", text)


def han_only(text: str) -> str:
    return _NON_HAN.sub("", text)


def clean(text: str, *, keep_gaiji: bool = False, mode: str = "han") -> str:
    if not keep_gaiji:
        text = text.replace(GAIJI_PLACEHOLDER, "")
    if mode == "han":
        return han_only(text)
    if mode == "punct":
        return strip_punct_ws(text)
    raise ValueError(f"unknown clean mode: {mode!r}")
