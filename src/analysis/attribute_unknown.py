from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .delta import nearest


@dataclass
class AttributionResult:
    target: str
    ranked_translators: pd.Series
    nearest_docs: pd.Series

    def best(self) -> str:
        return str(self.ranked_translators.index[0])

    def to_markdown(self) -> str:
        lines = [f"### Attribution evidence for `{self.target}`", "",
                 "**Nearest documents (Burrows' Delta):**", ""]
        for doc, d in self.nearest_docs.items():
            lines.append(f"- `{doc}` — Δ = {d:.4f}")
        lines += ["", "**Candidate translators (mean Delta, ascending):**", ""]
        for tr, d in self.ranked_translators.items():
            lines.append(f"- {tr} — mean Δ = {d:.4f}")
        margin = ""
        if len(self.ranked_translators) >= 2:
            gap = self.ranked_translators.iloc[1] - self.ranked_translators.iloc[0]
            margin = f" (margin to 2nd = {gap:.4f})"
        lines += ["", f"_Closest candidate: **{self.best()}**{margin}. "
                  "This is internal-evidence consistency, not proof._"]
        return "\n".join(lines)


def attribute(
    dist: pd.DataFrame,
    target: str,
    labels_to_translator: dict[str, str],
    k_docs: int = 10,
) -> AttributionResult:
    near = nearest(dist, target)
    known = near.index.intersection(labels_to_translator.keys())
    by_tr: dict[str, list[float]] = {}
    for doc in known:
        tr = labels_to_translator[doc]
        by_tr.setdefault(tr, []).append(float(near[doc]))
    ranked = pd.Series(
        {tr: sum(v) / len(v) for tr, v in by_tr.items()}
    ).sort_values()
    return AttributionResult(target=target, ranked_translators=ranked,
                             nearest_docs=near.head(k_docs))
