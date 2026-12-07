from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from scipy.spatial.distance import pdist, squareform
from sklearn.metrics import adjusted_rand_score

from config.settings import PATHS
from src.analysis.delta import delta_matrix
from src.analysis.pca_cluster import clusters as delta_clusters
from src.features.feature_matrix import load


def bert_distance(emb: pd.DataFrame) -> pd.DataFrame:
    d = squareform(pdist(emb.to_numpy(dtype=float), metric="cosine"))
    return pd.DataFrame(d, index=emb.index, columns=emb.index)


def _bert_linkage(emb: pd.DataFrame):
    return linkage(pdist(emb.to_numpy(dtype=float), metric="cosine"), method="average")


def bert_clusters(emb: pd.DataFrame, k: int) -> pd.Series:
    Z = _bert_linkage(emb)
    return pd.Series(fcluster(Z, t=k, criterion="maxclust"), index=emb.index, name="bert_cluster")


def plot_bert_dendrogram(emb: pd.DataFrame, out) -> None:
    Z = _bert_linkage(emb)
    fig, ax = plt.subplots(figsize=(10, 6))
    dendrogram(Z, labels=list(emb.index), ax=ax, leaf_rotation=90, leaf_font_size=8)
    ax.set_title("SikuBERT semantic clustering (cosine, average linkage)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    epath = PATHS.results / "bert_embeddings.csv"
    zpath = PATHS.results / "feature_matrix_z.csv"
    mpath = PATHS.results / "corpus_manifest.csv"
    if not epath.exists():
        print("[bert_compare] run bert_embed (BERT venv) first — bert_embeddings.csv missing.")
        return 1
    emb = pd.read_csv(epath, index_col=0)
    man = pd.read_csv(mpath).set_index("label")["translator"]
    k = man.loc[emb.index].nunique()

    bert_lab = bert_clusters(emb, k)
    truth = man.loc[emb.index].astype("category").cat.codes

    ari_bert_truth = adjusted_rand_score(truth, bert_lab.loc[emb.index])
    line = [f"BERT vs translator (ARI): {ari_bert_truth:.3f}"]

    if zpath.exists():
        z = load(zpath)
        dist = delta_matrix(z)
        dlab = delta_clusters(dist, k)
        common = emb.index.intersection(dlab.index)
        ari_bert_delta = adjusted_rand_score(dlab.loc[common], bert_lab.loc[common])
        ari_delta_truth = adjusted_rand_score(man.loc[common].astype("category").cat.codes,
                                              dlab.loc[common])
        line.append(f"Delta vs translator (ARI): {ari_delta_truth:.3f}")
        line.append(f"BERT vs Delta (ARI): {ari_bert_delta:.3f}")

    out = PATHS.results / "bert_clusters.csv"
    pd.DataFrame({"bert_cluster": bert_lab, "translator": man.loc[emb.index]}).to_csv(out)
    plot_bert_dendrogram(emb, PATHS.results / "bert_clusters.png")
    print("[bert_compare] " + " | ".join(line))
    print(f"[bert_compare] assignments -> {out} ; dendrogram -> results/bert_clusters.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
