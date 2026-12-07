from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from config.settings import PATHS
from .cbeta_xml_parser import CbetaXmlParser
from .text_cleaner import clean


def build(raw_dir: Path, clean_dir: Path, *, mode: str = "han") -> list[dict]:
    PATHS.ensure()
    clean_dir.mkdir(parents=True, exist_ok=True)
    for stale in clean_dir.glob("*.txt"):
        stale.unlink()
    parser = CbetaXmlParser()
    xml_files = sorted(raw_dir.glob("*.xml"))
    if not xml_files:
        print(f"[build_corpus] no .xml in {raw_dir} — download CBETA first (see README).",
              file=sys.stderr)
    manifest: list[dict] = []
    for xml in xml_files:
        parsed = parser.parse_file(xml)
        cleaned = clean(parsed.text, mode=mode)
        label = parsed.label()
        out = clean_dir / f"{label}.txt"
        out.write_text(cleaned, encoding="utf-8")
        manifest.append({
            "label": label,
            "t_number": parsed.t_number or "",
            "translator": parsed.translator or "",
            "dynasty": parsed.dynasty or "",
            "title": parsed.title or "",
            "source": xml.name,
            "n_chars_clean": len(cleaned),
            "n_gaiji": parsed.n_gaiji,
            "variant_readings_dropped": parsed.variant_readings_dropped,
        })
        print(f"[build_corpus] {xml.name} -> {out.name} ({len(cleaned)} chars)")
    _write_manifest(manifest)
    return manifest


def _write_manifest(rows: list[dict]) -> None:
    if not rows:
        return
    path = PATHS.results / "corpus_manifest.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"[build_corpus] manifest -> {path} ({len(rows)} texts)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build cleaned CBETA corpus.")
    ap.add_argument("--raw", type=Path, default=PATHS.raw)
    ap.add_argument("--clean", type=Path, default=PATHS.clean)
    ap.add_argument("--keep-punct", action="store_true",
                    help="keep non-Han (strip punctuation only) instead of Han-only")
    args = ap.parse_args(argv)
    build(args.raw, args.clean, mode="punct" if args.keep_punct else "han")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
