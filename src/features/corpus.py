from __future__ import annotations

from pathlib import Path

from config.settings import PATHS


def load_corpus(clean_dir: Path | None = None) -> dict[str, str]:
    clean_dir = clean_dir or PATHS.clean
    docs: dict[str, str] = {}
    for txt in sorted(Path(clean_dir).glob("*.txt")):
        docs[txt.stem] = txt.read_text(encoding="utf-8")
    return docs
