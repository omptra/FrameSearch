"""Local CLIP retrieval. Only synthetic catalogue vectors are cached."""
import io
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps
from tokenizers import Tokenizer

from illustrations import illustration

MODEL = Path(__file__).parent / ".venv/clip"


@lru_cache(maxsize=2)
def session(kind: str) -> ort.InferenceSession:
    path = MODEL / f"{kind}_model_quantized.onnx"
    if not path.is_file():
        raise FileNotFoundError("Run bash setup_clip.sh")
    config = ort.SessionOptions()
    config.intra_op_num_threads = 2
    return ort.InferenceSession(str(path), config, providers=["CPUExecutionProvider"])


def normalize(vector: np.ndarray) -> np.ndarray:
    return vector / max(np.linalg.norm(vector), 1e-12)


def image_vector(content: bytes) -> np.ndarray:
    try:
        with Image.open(io.BytesIO(content), formats=["PNG", "JPEG", "WEBP"]) as im:
            if im.width * im.height > 12_000_000 or im.is_animated:
                raise ValueError("Use a still image of at most 12 megapixels.")
            thumb = ImageOps.exif_transpose(im).convert("RGBA")
            thumb.thumbnail((224, 224), Image.Resampling.BICUBIC)
    except (OSError, Image.DecompressionBombError, SyntaxError) as error:
        raise ValueError("Use a valid PNG, JPEG or WebP image.") from error
    canvas = Image.new("RGB", (224, 224), "white")
    canvas.paste(thumb, ((224-thumb.width)//2, (224-thumb.height)//2), thumb)
    values = np.asarray(canvas, dtype=np.float32) / 255
    values = (values - [0.48145466, 0.4578275, 0.40821073]) / [0.26862954, 0.26130258, 0.27577711]
    pixels = values.transpose(2, 0, 1)[None].astype(np.float32)
    return normalize(session("vision").run(None, {"pixel_values": pixels})[0][0])


@lru_cache(maxsize=1)
def tokenizer() -> Tokenizer:
    model = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
    model.enable_truncation(max_length=77)
    return model


def text_vector(text: str) -> np.ndarray:
    ids = tokenizer().encode(f"a pair of {text} eyeglasses").ids
    return normalize(session("text").run(None, {"input_ids": np.array([ids], dtype=np.int64)})[0][0])


@lru_cache(maxsize=64)
def catalogue_vector(illustration_bytes: bytes) -> np.ndarray:
    return image_vector(illustration_bytes)


def rank(candidates: list[dict], text: str, photo: bytes | None) -> list[tuple[dict, float]]:
    vector = image_vector(photo) if photo is not None else text_vector(text)
    if candidates and "design_id" in candidates[0]:
        from studio_vectors import vectors
        lookup, matrix, _ = vectors()
        rows = [lookup[p["design_id"]] for p in candidates]
        values = matrix[rows] @ vector
        return sorted(((p, float(v)) for p, v in zip(candidates, values)),
                      key=lambda pair: pair[1], reverse=True)
    scores = [(p, float(catalogue_vector(illustration(p)) @ vector)) for p in candidates]
    return sorted(scores, key=lambda pair: pair[1], reverse=True)
