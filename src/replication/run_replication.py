from __future__ import annotations

import pandas as pd

from src.analysis.attribute_unknown import attribute
from src.analysis.delta import delta_matrix
from src.features.feature_matrix import build_matrix, zscore
from .radich_case_setup import ReplicationCase, load_case


def run(case: ReplicationCase | None = None) -> pd.DataFrame:
    case = case or load_case()
    z = zscore(build_matrix(case.docs, **case.features))
    dist = delta_matrix(z)
    rows = []
    for label in case.docs:
        others = {d: t for d, t in case.ground_truth.items() if d != label}
        if not others:
            continue
        res = attribute(dist, label, others)
        rows.append({
            "label": label,
            "truth": case.ground_truth.get(label, ""),
            "predicted": res.best(),
            "predicted_delta": float(res.ranked_translators.iloc[0]),
            "radich": case.radich_attribution.get(label, ""),
        })
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    result = run()
    out = PATHS.results / "replication_predictions.csv"
    result.to_csv(out, index=False, encoding="utf-8")
    print(f"[replication] {len(result)} predictions -> {out}")
    print(result.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
