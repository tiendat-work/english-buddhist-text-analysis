from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from config.settings import PATHS
from src.analysis.attribute_unknown import AttributionResult, attribute
from src.analysis.delta import delta_matrix
from src.features.corpus import load_corpus
from src.features.feature_matrix import build_matrix, zscore

TARGET = "T0006_失譯"

XUZI_FEATURES = {"use_ngram": False, "use_mfw": False, "use_xuzi": True}
STYLE_FEATURES = {"use_ngram": False, "use_mfw": True, "use_xuzi": True}
NGRAM_FEATURES = {"use_ngram": True, "use_mfw": False, "use_xuzi": False}

AXES: tuple[tuple[str, dict], ...] = (
    ("XUZI", XUZI_FEATURES),
    ("STYLE", STYLE_FEATURES),
    ("NGRAM", NGRAM_FEATURES),
)

ANONYMOUS_TRANSLATORS = {"失譯"}
CONTESTED_LABELS = {"T0007_法顯"}
NON_SINGLE_HAND_MARKERS = ("共", "等", "記")


def translator_map(manifest_path=None) -> dict[str, str]:
    manifest_path = manifest_path or (PATHS.results / "corpus_manifest.csv")
    man = pd.read_csv(manifest_path, encoding="utf-8")
    return {str(r.label): str(r.translator).strip() for r in man.itertuples()}


def candidate_map(tmap: dict[str, str], target: str = TARGET) -> dict[str, str]:
    out: dict[str, str] = {}
    for label, tr in tmap.items():
        if label == target or label in CONTESTED_LABELS:
            continue
        if tr in ANONYMOUS_TRANSLATORS:
            continue
        if any(m in tr for m in NON_SINGLE_HAND_MARKERS):
            continue
        out[label] = tr
    return out


def attribute_on(
    docs: dict[str, str], target: str, cmap: dict[str, str], features: dict
) -> AttributionResult:
    z = zscore(build_matrix(docs, **features))
    dist = delta_matrix(z)
    return attribute(dist, target, cmap)


@dataclass
class AxisRun:
    name: str
    features: dict
    result: AttributionResult
    counts: dict[str, int]


def run(target: str = TARGET) -> list[AxisRun]:
    corpus = load_corpus()
    if target not in corpus:
        raise KeyError(f"{target!r} not in cleaned corpus — run build_corpus first")
    cmap = candidate_map(translator_map(), target)
    missing = [c for c in cmap if c not in corpus]
    if missing:
        raise FileNotFoundError(f"candidate docs missing from clean corpus: {missing}")
    docs = {target: corpus[target], **{c: corpus[c] for c in cmap}}
    counts: dict[str, int] = {}
    for tr in cmap.values():
        counts[tr] = counts.get(tr, 0) + 1
    runs = []
    for name, feats in AXES:
        runs.append(AxisRun(name, feats, attribute_on(docs, target, cmap, feats), counts))
    return runs


def _axis_section(run: AxisRun) -> str:
    r = run.result
    feat = ", ".join(k.replace("use_", "") for k, v in run.features.items() if v)
    lines = [f"### Axis: {run.name} ({feat})", "",
             "| rank | translator | n | mean Δ |", "|---|---|---|---|"]
    for i, (tr, d) in enumerate(r.ranked_translators.items(), 1):
        lines.append(f"| {i} | {tr} | {run.counts.get(tr, 0)} | {d:.4f} |")
    gap = ""
    if len(r.ranked_translators) >= 2:
        gap = f" (margin to 2nd = {r.ranked_translators.iloc[1] - r.ranked_translators.iloc[0]:.4f})"
    lines += ["", f"Nearest documents: " +
              ", ".join(f"`{d}` Δ={v:.3f}" for d, v in r.nearest_docs.head(5).items()),
              "", f"**Closest on this axis: {r.best()}**{gap}", ""]
    return "\n".join(lines)


def to_csv_frame(runs: list[AxisRun]) -> pd.DataFrame:
    rows = []
    for run in runs:
        for rank, (tr, d) in enumerate(run.result.ranked_translators.items(), 1):
            rows.append({"axis": run.name, "rank": rank, "translator": tr,
                         "n_docs": run.counts.get(tr, 0), "mean_delta": round(float(d), 6)})
    return pd.DataFrame(rows)


def render_report(target: str, runs: list[AxisRun]) -> str:
    headline = runs[0]
    winners = {r.name: r.result.best() for r in runs}
    unanimous = len(set(winners.values())) == 1
    head = [
        f"# Attribution — anonymous 般泥洹經 (`{target}`, Taishō: 失譯)", "",
        "Target: **T0006 般泥洹經**, a two-fascicle early Chinese *Mahāparinirvāṇa* "
        "translation whose translator the Taishō records as 失譯 (\"lost\"). We place "
        "it in the stylometric space of securely-attributed translators and rank "
        "candidates by mean Burrows' Delta (lower = stylistically closer).", "",
        "**Candidate pool** (single-hand, securely attributed): "
        + ", ".join(f"{tr}×{n}" for tr, n in sorted(headline.counts.items(), key=lambda x: -x[1]))
        + ". Excluded as non-candidates: 失譯 texts, the contested Radich target "
        "`T0007`, and non-single-hand texts (共 joint / 等 compilation / 記 travelogue).", "",
        "Axes are ordered by expected topic sensitivity: **XUZI** (function words, "
        "less topic-dependent but not topic-free) is the headline; **STYLE** (MFW + "
        "function words) mirrors the validated Phase-3 gate; **NGRAM** (raw character "
        "n-grams) is topic-confounded and shown only as a contrast.", "",
    ]
    body = [_axis_section(r) for r in runs]
    interp = ["## Reading the axes", ""]
    if unanimous:
        interp.append(
            f"**All three axes place `{target}` closest to {headline.result.best()}.** "
            "The agreement also holds on the **XUZI** axis (function words), "
            "which is less sensitive to shared terminology than raw n-grams. "
            "However, these axes use the same texts and are not independent tests; "
            "substring counts may include function words within content terms. "
            "Shared subject matter remains a possible confound.")
    else:
        interp.append(
            "The axes **do not all agree**: "
            + ", ".join(f"{n} → **{w}**" for n, w in winners.items())
            + ". The **XUZI** axis (function words) is less content-confounded "
            f"and is the one to weight: it points to **{headline.result.best()}**. Where "
            "NGRAM diverges, that is the expected content-drag signature (raw n-grams "
            "reward shared *wording* of the same sutra, not a shared hand).")
    interp += ["",
        "**Caveat (anti-overclaim).** T0005 (白法祖) is a *parallel translation of the "
        "same Nirvana sutra* and is a single-text profile (n=1), so any T0006↔T0005 "
        "proximity may reflect shared subject matter or a small sample rather than a "
        "shared hand. This is internal-evidence consistency, **not proof** of "
        "authorship. With n=1 for 白法祖, intra-translator between-text variance "
        "and an authorship p-value are not estimable from these data. A firm "
        "re-ascription would need a larger verified 白法祖 corpus and "
        "external (catalogue/colophon) evidence.", "",
        "**Semantic cross-check (SikuBERT, Phase-4 branch).** The BERT embedding "
        "groups T0005+T0006 together — but BERT keys on *content/genre* (it also "
        "groups Kumārajīva's Lotus+Vimalakīrti by theme), so it corroborates that the "
        "two 般泥洹 texts share subject matter, not that they share a translator. It "
        "therefore reinforces the caveat rather than the attribution.", ""]
    return "\n".join(head + body + interp)


def main(argv: list[str] | None = None) -> int:
    corpus = load_corpus()
    if not corpus:
        print("[attribute-anon] no documents in data/clean — run build_corpus first.")
        return 1
    runs = run()
    md = render_report(TARGET, runs)
    md_out = PATHS.results / "unknown_attribution.md"
    md_out.write_text(md, encoding="utf-8")
    csv_out = PATHS.results / "unknown_attribution.csv"
    to_csv_frame(runs).to_csv(csv_out, index=False, encoding="utf-8")
    for r in runs:
        print(f"[attribute-anon] {r.name}: closest = {r.result.best()} "
              f"(Δ={r.result.ranked_translators.iloc[0]:.4f})")
    print(f"[attribute-anon] report -> {md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
