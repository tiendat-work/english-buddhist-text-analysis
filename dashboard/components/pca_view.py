from __future__ import annotations

import pandas as pd
import plotly.express as px


def pca_figure(coords: pd.DataFrame, translators: pd.Series | None = None):
    df = coords.reset_index().rename(columns={"index": "label"})
    if translators is not None:
        df["translator"] = df["label"].map(translators).fillna("unknown")
        color = "translator"
    else:
        color = None
    y = "PC2" if "PC2" in df.columns else "PC1"
    fig = px.scatter(df, x="PC1", y=y, color=color, hover_name="label",
                     title="Stylometric feature space (PCA)")
    fig.update_traces(marker=dict(size=11))
    return fig
