from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as _fm


def _configure_cjk_font() -> None:
    available = {f.name for f in _fm.fontManager.ttflist}
    for name in ("Arial Unicode MS", "Heiti TC", "Songti SC", "STSong",
                 "Hiragino Sans GB", "PingFang SC"):
        if name in available:
            plt.rcParams["font.family"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False


_configure_cjk_font()
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from scipy.spatial.distance import squareform
from sklearn.decomposition import PCA


def pca_coords(z: pd.DataFrame, n_components: int = 2) -> pd.DataFrame:
    if z.shape[1] == 0:
        raise ValueError("feature matrix has 0 features; cannot run PCA (see delta.py).")
    n_components = min(n_components, z.shape[0], z.shape[1])
    model = PCA(n_components=n_components, random_state=0)
    coords = model.fit_transform(z.to_numpy(dtype=float))
    cols = [f"PC{i+1}" for i in range(coords.shape[1])]
    df = pd.DataFrame(coords, index=z.index, columns=cols)
    df.attrs["explained_variance_ratio"] = model.explained_variance_ratio_.tolist()
    return df


def linkage_from_delta(dist: pd.DataFrame, method: str = "ward") -> np.ndarray:
    d = dist.to_numpy(dtype=float)
    d = (d + d.T) / 2.0
    np.fill_diagonal(d, 0.0)
    return linkage(squareform(d, checks=False), method=method)


def clusters(dist: pd.DataFrame, k: int, method: str = "ward") -> pd.Series:
    Z = linkage_from_delta(dist, method)
    labels = fcluster(Z, t=k, criterion="maxclust")
    return pd.Series(labels, index=dist.index, name="cluster")


def translators_from_labels(labels) -> pd.Series:
    return pd.Series({str(l): str(l).split("_", 1)[1] if "_" in str(l) else str(l)
                      for l in labels}, name="translator")


def plot_pca(coords: pd.DataFrame, out: Path, title: str = "PCA of stylometric features",
             groups: pd.Series | None = None) -> Path:
    fig, ax = plt.subplots(figsize=(9, 7))
    y = coords.get("PC2", pd.Series(0, index=coords.index))
    if groups is not None:
        g = groups.reindex(coords.index)
        cats = list(dict.fromkeys(g.tolist()))
        cmap = plt.get_cmap("tab20", max(len(cats), 1))
        for i, cat in enumerate(cats):
            idx = g[g == cat].index
            ax.scatter(coords.loc[idx, "PC1"], y.loc[idx], color=cmap(i), label=cat, s=45)
        ax.legend(title="translator", fontsize=7, loc="best")
    else:
        ax.scatter(coords["PC1"], y)
    for label, row in coords.iterrows():
        ax.annotate(str(label).split("_", 1)[0], (row["PC1"], row.get("PC2", 0)),
                    fontsize=7, xytext=(3, 3), textcoords="offset points")
    evr = coords.attrs.get("explained_variance_ratio")
    if evr:
        ax.set_xlabel(f"PC1 ({evr[0]*100:.1f}%)")
        if len(evr) > 1:
            ax.set_ylabel(f"PC2 ({evr[1]*100:.1f}%)")
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_dendrogram(dist: pd.DataFrame, out: Path, method: str = "ward") -> Path:
    Z = linkage_from_delta(dist, method)
    fig, ax = plt.subplots(figsize=(10, 6))
    dendrogram(Z, labels=list(dist.index), ax=ax, leaf_rotation=90, leaf_font_size=8)
    ax.set_title(f"Hierarchical clustering ({method}) on Burrows' Delta")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def cluster_report(dist: pd.DataFrame, groups: pd.Series) -> tuple[float, pd.DataFrame]:
    from sklearn.metrics import adjusted_rand_score
    g = groups.reindex(dist.index)
    k = g.nunique()
    lab = clusters(dist, k=k)
    ari = float(adjusted_rand_score(g.to_numpy(), lab.to_numpy()))
    table = pd.DataFrame({"translator": g, "cluster": lab})
    return ari, table


def summarize_clustering(dist: pd.DataFrame, groups: pd.Series, coords: pd.DataFrame,
                         ari: float) -> str:
    from sklearn.metrics import adjusted_rand_score
    from src.analysis.delta import nearest
    evr = coords.attrs.get("explained_variance_ratio", [])
    multi = groups.value_counts()
    keep = groups[groups.isin(multi[multi >= 2].index)].index
    ari_multi = float(adjusted_rand_score(
        groups.reindex(keep).to_numpy(), clusters(dist.loc[keep, keep],
        k=groups.reindex(keep).nunique()).to_numpy())) if len(keep) > 2 else float("nan")
    lines = [
        "# Full-corpus clustering — STYLE features (MFW + function words)", "",
        f"- Documents: **{dist.shape[0]}** · PC1+PC2 variance: "
        f"**{sum(evr[:2])*100:.1f}%** (PC1 {evr[0]*100:.1f}%, PC2 {evr[1]*100:.1f}%)",
        f"- Translator-recovery ARI (all {groups.nunique()} translators, k=clusters): "
        f"**{ari:.3f}**",
        f"- ARI restricted to translators with ≥2 texts: **{ari_multi:.3f}** "
        "(singletons excluded — they cannot form a cluster)",
        "- MFW and function words are less topic-dependent than raw n-grams, "
        "but shared sutra content can still affect their frequencies.", "",
        "## Cross-checks against the two disputed texts", "",
    ]
    for tgt, note in ((f"T0006_失譯", "anonymous 般泥洹經 → Phase-4 attribution"),
                      (f"T0007_法顯", "Radich's re-ascription target")):
        if tgt in dist.index:
            nn = nearest(dist, tgt).head(3)
            lines.append(f"- `{tgt}` ({note}) nearest: " +
                         ", ".join(f"`{d}` Δ={v:.3f}" for d, v in nn.items()))
    lines += ["",
        "T0006 is nearest T0005 (labelled 白法祖), and T0007 is near a text "
        "labelled 求那跋陀羅. This clustering reuses the same documents and "
        "overlapping features as the dedicated analyses; it is a descriptive "
        "consistency check, not independent confirmation of either translator. "
        "For T0006, T0005 is the sole 白法祖 sample and a parallel translation "
        "of the same sutra, so shared content remains a confound.", ""]
    return "\n".join(lines)


def run_corpus_clustering():
    from src.analysis.delta import delta_matrix
    from src.features.corpus import load_corpus
    from src.features.feature_matrix import build_matrix, zscore
    docs = load_corpus()
    if not docs:
        raise ValueError("no documents in data/clean — run build_corpus first")
    z = zscore(build_matrix(docs, use_ngram=False, use_mfw=True, use_xuzi=True))
    dist = delta_matrix(z)
    coords = pca_coords(z)
    groups = translators_from_labels(z.index)
    ari, membership = cluster_report(dist, groups)
    return coords, dist, groups, ari, membership


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    PATHS.ensure()
    try:
        coords, dist, groups, ari, membership = run_corpus_clustering()
    except ValueError as exc:
        print(f"[pca_cluster] {exc}")
        return 1
    coords.to_csv(PATHS.results / "pca_coords.csv", encoding="utf-8")
    dist.to_csv(PATHS.results / "delta_matrix.csv", encoding="utf-8")
    plot_pca(coords, PATHS.results / "pca.png",
             title="PCA of STYLE features (MFW + function words), coloured by translator",
             groups=groups)
    plot_dendrogram(dist, PATHS.results / "dendrogram.png")
    membership.to_csv(PATHS.results / "clustering_membership.csv", encoding="utf-8")
    (PATHS.results / "clustering_summary.md").write_text(
        summarize_clustering(dist, groups, coords, ari), encoding="utf-8")
    evr = coords.attrs.get("explained_variance_ratio", [])
    print(f"[pca_cluster] {dist.shape[0]} docs · PC1+PC2 = "
          f"{sum(evr[:2])*100:.1f}% variance · translator-recovery ARI = {ari:.3f}")
    print("[pca_cluster] wrote pca_coords.csv, delta_matrix.csv, pca.png, "
          "dendrogram.png, clustering_membership.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
