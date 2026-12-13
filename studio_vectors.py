"""Rebuild local studio embeddings once per colorway, shared by sizes."""
from functools import lru_cache
from pathlib import Path
import hashlib
import numpy as np
from catalogue import CSV, load

ROOT = Path(__file__).parent


def cache_file():
    digest = hashlib.sha256()
    for file in (CSV, ROOT/"illustrations.py", ROOT/"catalogue.py"):
        digest.update(file.read_bytes())
    return ROOT/".venv"/f"studio-{digest.hexdigest()[:16]}.npz"


@lru_cache(maxsize=1)
def vectors():
    if not cache_file().exists():
        raise ValueError("Build the studio index with python studio_vectors.py first.")
    with np.load(cache_file(), allow_pickle=False) as data:
        return {str(key): i for i,key in enumerate(data["ids"])}, data["vision"], data["text"]


def build():
    import visual, semantic
    from illustrations import illustration
    designs = {p["design_id"]:p for p in load()}
    image_vectors = []
    text_vectors = []
    for i,p in enumerate(designs.values(), 1):
        image_vectors.append(visual.image_vector(illustration(p)))
        text_vectors.append(semantic.embed([f"{p['description']} {p['material']} {p['rim_type']} glasses"])[0])
        if i % 250 == 0:
            print(i, flush=True)
    np.savez(cache_file(), ids=list(designs), vision=image_vectors, text=text_vectors)


if __name__ == "__main__":
    build()
