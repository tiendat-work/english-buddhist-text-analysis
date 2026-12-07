from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Paths:
    root: Path = ROOT
    raw: Path = ROOT / "data" / "raw"
    clean: Path = ROOT / "data" / "clean"
    dict_dir: Path = ROOT / "data" / "dict"
    gold: Path = ROOT / "data" / "gold"
    results: Path = ROOT / "results"
    report: Path = ROOT / "report"

    def ensure(self) -> None:
        for p in (self.raw, self.clean, self.dict_dir, self.gold, self.results, self.report):
            p.mkdir(parents=True, exist_ok=True)


PATHS = Paths()

XUZI_FILE = PATHS.dict_dir / "xuzi_function_words.txt"
DDB_FILE = PATHS.dict_dir / "ddb_terms.txt"


@dataclass(frozen=True)
class NgramConfig:
    min_n: int = 2
    max_n: int = 4
    min_doc_freq: int = 2
    top_k: int = 5000
    filter_ddb: bool = True


@dataclass(frozen=True)
class MfwConfig:
    top_n: int = 500
    unit: str = "char"


NGRAM = NgramConfig()
MFW = MfwConfig()

DELTA_DISTANCE = "manhattan"

REPLICATION_TNUMBERS: tuple[str, ...] = ("T0005", "T0006", "T0007")

BERT_MODELS: tuple[str, ...] = ("SIKU-BERT/sikubert", "ethanyt/guwenbert-base")
