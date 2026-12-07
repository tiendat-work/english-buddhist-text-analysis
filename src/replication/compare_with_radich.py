from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .radich_case_setup import ReplicationCase, load_case
from .run_replication import run


@dataclass
class ReplicationMetrics:
    accuracy: float
    radich_agreement: float
    n: int
    passed: bool


def evaluate(predictions: pd.DataFrame, case: ReplicationCase) -> ReplicationMetrics:
    n = len(predictions)
    if n == 0:
        return ReplicationMetrics(0.0, 0.0, 0, False)
    correct = (predictions["predicted"] == predictions["truth"]).sum()
    accuracy = correct / n
    with_radich = predictions[predictions["radich"] != ""]
    agree = (with_radich["predicted"] == with_radich["radich"]).sum()
    radich_agreement = agree / len(with_radich) if len(with_radich) else float("nan")
    min_acc = case.acceptance.get("min_accuracy", 0.8)
    passed = accuracy >= min_acc
    return ReplicationMetrics(accuracy, radich_agreement, n, passed)


def _report_md(case: ReplicationCase, pred: pd.DataFrame, m: ReplicationMetrics) -> str:
    lines = [
        f"# Replication report — {case.case_name}", "",
        f"Reference: {case.reference}", "",
        f"- Documents: **{m.n}**",
        f"- Accuracy vs. ground truth: **{m.accuracy:.2%}**",
        f"- Agreement with Radich: **"
        + ("—" if m.radich_agreement != m.radich_agreement
           else f"{m.radich_agreement:.2%}") + "** "
        + ("(no Radich labels provided)" if m.radich_agreement != m.radich_agreement else ""),
        f"- Acceptance threshold (min accuracy): {case.acceptance.get('min_accuracy')}",
        f"- **Gate: {'PASS' if m.passed else 'FAIL'}**", "",
        "## Per-document", "",
        "| label | truth | predicted | Δ | Radich |",
        "|---|---|---|---|---|",
    ]
    for _, r in pred.iterrows():
        lines.append(
            f"| {r['label']} | {r['truth']} | {r['predicted']} | "
            f"{r['predicted_delta']:.4f} | {r['radich']} |"
        )
    if not m.passed:
        lines += ["", "> Gate FAILED. Debug per plan risk: check variant readings "
                  "(`<rdg>`), MFW/n-gram params, normalisation — a mismatch is a "
                  "debugging signal, not a dead end."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    case = load_case()
    pred = run(case)
    m = evaluate(pred, case)
    (PATHS.results / "replication_report.md").write_text(_report_md(case, pred, m),
                                                         encoding="utf-8")
    pd.DataFrame([{
        "accuracy": m.accuracy, "radich_agreement": m.radich_agreement,
        "n": m.n, "passed": m.passed,
    }]).to_csv(PATHS.results / "replication_metrics.csv", index=False)
    print(f"[replication] gate {'PASS' if m.passed else 'FAIL'} "
          f"(acc={m.accuracy:.2%}, n={m.n}) -> results/replication_report.md")
    return 0 if m.passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
