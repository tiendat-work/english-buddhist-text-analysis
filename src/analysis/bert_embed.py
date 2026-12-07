from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from config.settings import BERT_MODELS


def _require_torch():
    try:
        import torch  # type: ignore
        from transformers import AutoModel, AutoTokenizer  # type: ignore
    except ImportError as e:  # pragma: no cover - separate venv
        raise RuntimeError(
            "BERT branch needs torch+transformers on Python 3.11/3.12. "
            "Create the BERT venv (see README) — do not install into the 3.14 core venv."
        ) from e
    return torch, AutoModel, AutoTokenizer


class BertEmbedder:
    def __init__(self, model_name: str = BERT_MODELS[0], max_len: int = 510, stride: int = 256):
        self.model_name = model_name
        self.max_len = max_len
        self.stride = stride
        self._torch, AutoModel, AutoTokenizer = _require_torch()
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModel.from_pretrained(model_name).eval()

    def embed_document(self, text: str) -> np.ndarray:
        torch = self._torch
        ids = self.tokenizer(text, add_special_tokens=False)["input_ids"]
        if not ids:
            return np.zeros(self.model.config.hidden_size, dtype=np.float32)
        vecs = []
        step = self.max_len - self.stride
        for start in range(0, len(ids), max(step, 1)):
            window = ids[start:start + self.max_len]
            if not window:
                break
            with torch.no_grad():
                inp = torch.tensor([window])
                out = self.model(inp).last_hidden_state
            vecs.append(out.mean(dim=1).squeeze(0).cpu().numpy())
            if start + self.max_len >= len(ids):
                break
        return np.mean(vecs, axis=0).astype(np.float32)

    def embed_corpus(self, docs: dict[str, str]) -> pd.DataFrame:
        rows = {label: self.embed_document(text) for label, text in docs.items()}
        return pd.DataFrame.from_dict(rows, orient="index")


def main(argv: list[str] | None = None) -> int:
    from config.settings import PATHS
    from src.features.corpus import load_corpus
    docs = load_corpus()
    if not docs:
        print("[bert] no documents in data/clean — run build_corpus first.")
        return 1
    embedder = BertEmbedder()
    emb = embedder.embed_corpus(docs)
    out = PATHS.results / "bert_embeddings.csv"
    emb.to_csv(out, encoding="utf-8")
    print(f"[bert] {emb.shape[0]} docs x {emb.shape[1]}-dim embeddings -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
