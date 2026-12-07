from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from config.settings import ROOT
from src.features.corpus import load_corpus

CONFIG_PATH = ROOT / "config" / "replication_radich.json"


@dataclass
class ReplicationCase:
    case_name: str
    reference: str
    docs: dict[str, str]
    ground_truth: dict[str, str]
    radich_attribution: dict[str, str]
    acceptance: dict
    features: dict


def load_case(config_path: Path = CONFIG_PATH, clean_dir: Path | None = None) -> ReplicationCase:
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    candidates = cfg.get("candidate_docs") or []
    if not candidates:
        raise ValueError(
            f"{config_path.name} still a template: fill 'candidate_docs' with "
            "data/clean stems (T-number_translator) before running the P3 gate."
        )
    corpus = load_corpus(clean_dir)
    missing = [c for c in candidates if c not in corpus]
    if missing:
        raise FileNotFoundError(
            f"candidate docs not found in cleaned corpus: {missing}. "
            "Run build_corpus and check label spelling."
        )
    docs = {c: corpus[c] for c in candidates}
    raw_features = cfg.get("features", {"use_ngram": False, "use_mfw": True, "use_xuzi": True})
    features = {k: bool(raw_features[k]) for k in ("use_ngram", "use_mfw", "use_xuzi")
                if k in raw_features}
    return ReplicationCase(
        case_name=cfg.get("case_name", "unnamed"),
        reference=cfg.get("reference", ""),
        docs=docs,
        ground_truth=cfg.get("ground_truth", {}),
        radich_attribution=cfg.get("radich_attribution", {}),
        acceptance=cfg.get("acceptance", {}),
        features=features,
    )
