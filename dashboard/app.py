from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from dashboard import data_loader as dl  # noqa: E402
from dashboard.components.mfw_compare import mfw_compare  # noqa: E402
from dashboard.components.pca_view import pca_figure  # noqa: E402

st.set_page_config(page_title="CBETA Stylometry", layout="wide")
st.title("Buddhist Canon — Stylometric Attribution")
st.caption("Character n-gram + Burrows' Delta (primary) · MFW/xuzi (interpretive) · "
           "SikuBERT (supplementary). Presentation layer over results/.")

manifest = dl.load_manifest()
translators = manifest["translator"] if manifest is not None and "translator" in manifest else None

pca = dl.load_pca()
mfw = dl.load_mfw()

if pca is None and mfw is None:
    st.warning("No results yet. Run the pipeline first:\n\n"
               "```\npython -m src.preprocess.build_corpus\n"
               "python -m src.features.feature_matrix\n"
               "python -m src.analysis.delta\n"
               "python -m src.analysis.pca_cluster\n```")
    st.stop()

st.sidebar.header("Filters")
all_labels = sorted(set((pca.index if pca is not None else mfw.index)))
translator_opts = sorted(set(translators.dropna())) if translators is not None else []
picked_tr = st.sidebar.multiselect("Translator", translator_opts)
if picked_tr and translators is not None:
    keep = [l for l in all_labels if translators.get(l) in picked_tr]
else:
    keep = all_labels
picked_docs = st.sidebar.multiselect("Sutra / document", all_labels, default=keep)
top_mfw = st.sidebar.slider("MFW rows to show", 5, 100, 30)

tab_space, tab_find = st.tabs(["Vector space", "Attribution & clustering"])

with tab_space:
    col1, col2 = st.columns([3, 2])
    with col1:
        st.subheader("PCA vector space")
        if pca is not None:
            sub = pca.loc[[l for l in picked_docs if l in pca.index]]
            if not sub.empty:
                st.plotly_chart(pca_figure(sub, translators), use_container_width=True)
            else:
                st.info("No documents selected.")
        else:
            st.info("pca_coords.csv missing — run pca_cluster.")
        dpath = dl.dendrogram_path()
        if dpath:
            st.subheader("Dendrogram")
            st.image(str(dpath), use_container_width=True)
    with col2:
        st.subheader("MFW comparison")
        if mfw is not None:
            table = mfw_compare(mfw, picked_docs, top=top_mfw)
            st.dataframe(table, use_container_width=True, height=600)
        else:
            st.info("mfw_table.csv missing — run mfw_extractor.")

with tab_find:
    st.subheader("Anonymous-sutra attribution — 般泥洹經 (T0006, 失譯)")
    attr = dl.load_attribution()
    if attr is not None and not attr.empty:
        pivot = (attr.pivot_table(index="translator", columns="axis",
                                  values="mean_delta", observed=True)
                 .sort_values(attr["axis"].iloc[0]))
        st.dataframe(pivot.style.format("{:.3f}").highlight_min(axis=0, color="#1b5e20"),
                     use_container_width=True)
        st.caption("Lower mean Burrows' Δ = stylistically closer. Green = closest "
                   "candidate on each axis. XUZI (function words) is the most "
                   "content-independent axis.")
    else:
        st.info("unknown_attribution.csv missing — run "
                "`python -m src.analysis.attribute_anonymous`.")
    for title, fname in (("Attribution — full reasoning", "unknown_attribution.md"),
                         ("Full-corpus clustering summary", "clustering_summary.md")):
        text = dl.load_text(fname)
        if text:
            with st.expander(title):
                st.markdown(text)
