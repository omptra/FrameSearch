"""Optional local text retrieval with mean-pooled MiniLM embeddings."""
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODEL = Path(__file__).parent / ".venv/minilm"


@lru_cache(maxsize=1)
def load_model():
    if not all((MODEL / name).is_file() for name in ("tokenizer.json", "model.onnx")):
        raise FileNotFoundError("Run bash setup_model.sh to install MiniLM.")
    tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=256)
    tokenizer.enable_padding()
    session = ort.InferenceSession(str(MODEL / "model.onnx"), providers=["CPUExecutionProvider"])
    return tokenizer, session


def embed(texts: list[str]) -> np.ndarray:
    tokenizer, session = load_model()
    # Dynamic quantization uses batch-dependent scales. Encode each record
    # separately so unrelated catalogue entries cannot change its vector.
    return np.stack([encode_one(session, tokenizer.encode(text)) for text in texts])


def encode_one(session: ort.InferenceSession, item) -> np.ndarray:
    inputs = {key: np.asarray([getattr(item, attr)], dtype=np.int64)
              for key, attr in (("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                ("token_type_ids", "type_ids"))}
    hidden = session.run(None, inputs)[0]
    mask = inputs["attention_mask"][:, :, None].astype(np.float32)
    pooled = (hidden * mask).sum(axis=1) / mask.sum(axis=1)
    return pooled[0] / max(np.linalg.norm(pooled[0]), 1e-12)


@lru_cache(maxsize=1)
def catalogue_vectors(texts: tuple[str, ...]) -> np.ndarray:
    return embed(list(texts))


def rank(products: list[dict], positions: list[int], text: str) -> list[tuple[dict, float]]:
    if not positions:
        return []
    if not text:
        return [(products[i], 0.0) for i in positions]
    if "design_id" in products[0]:
        from studio_vectors import vectors
        lookup, _, matrix = vectors()
        rows = [lookup[products[i]["design_id"]] for i in positions]
        scores = matrix[rows] @ embed([text + " glasses"])[0]
        return sorted(((products[i], float(score)) for i, score in zip(positions, scores)),
                      key=lambda pair: pair[1], reverse=True)
    texts = tuple(f"{p['description']}, {p['material']}, {p['rim_type'].replace('_', ' ')} glasses"
                  for p in products)
    scores = catalogue_vectors(texts)[positions] @ embed([text + " glasses"])[0]
    return sorted(((products[i], float(score)) for i, score in zip(positions, scores)),
                  key=lambda pair: pair[1], reverse=True)
