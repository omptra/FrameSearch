"""Shared search orchestration and bounded, observable retrieval experiment."""
import json
from typing import Literal
from catalogue import load

from search import (CATALOGUE, Query, build_index, fuse_ranks, hybrid_search, next_turn,
                    preference_score, rank_bm25, semantic_search)

PRODUCTS = json.loads(CATALOGUE.read_text())
INDEX = build_index(PRODUCTS)
STUDIO = list(load())
STUDIO_INDEX = build_index(STUDIO)
BY_ID = {p["id"]: p for p in PRODUCTS + STUDIO}
Mode = Literal["auto", "keyword", "hybrid", "visual", "multi"]


def resolve(turns: list[str]) -> Query:
    state = None
    for text in turns:
        state = next_turn(state, text)
    return state or Query(set())


def retrieve(turns: list[str], mode: Mode = "auto", photo: bytes | None = None,
             studio: bool = False) -> dict:
    products, index = (STUDIO, STUDIO_INDEX) if studio else (PRODUCTS, INDEX)
    query = resolve(turns)
    trace = []
    hits = None
    required = query.terms.intersection(index)
    candidates = [
        p for i, p in enumerate(products)
        if query.accepts(p) and all(i in index[word] for word in required)]
    trace.append(f"{len(candidates)} eligible after filters and known keywords")
    text = " ".join(word for word in query.ordered_terms if word in query.terms)
    if photo is not None and mode not in {"auto", "multi", "visual"}:
        raise ValueError("Select Auto, Visual or Multimodal to search with a photo.")
    if mode == "auto":
        if photo is not None:
            mode = "multi" if text else "visual"
        elif not text or not candidates:
            mode = "keyword"
        else:
            # One bounded retry on missing lexical evidence. Never relax hard filters.
            hits = rank_bm25(products, index, query)
            trace.append(f"BM25 found {len(hits)} exact matches")
            mode = "keyword" if hits else "hybrid"
    if not turns and photo is None:
        results = [(p, 0.0) for p in candidates]
    elif not candidates:
        results = []
    elif mode == "keyword":
        results = hits if hits is not None else rank_bm25(products, index, query)
        trace.append("BM25 order")
    elif mode == "hybrid":
        results = hybrid_search(products, index, query)
        trace.append("MiniLM and known keywords")
    else:
        from visual import rank
        images = rank(candidates, text, photo) if photo is not None or text else []
        trace.append("CLIP image similarity" if photo is not None else "CLIP text to image")
        if mode == "multi" and text:
            lexical = rank_bm25(products, index, Query(terms=required)) if required else []
            allowed = {p["id"] for p in candidates}
            lexical = [(p, s) for p, s in lexical if p["id"] in allowed]
            results = fuse_ranks(images, semantic_search(products, index, query), lexical)
            trace.append("Fused visual, semantic and available keyword ranks")
        else:
            results = images or [(p, 0.0) for p in candidates]
    if query.preferences:
        results.sort(key=lambda pair: preference_score(pair[0], query), reverse=True)
        trace.append("Preferred " + ", ".join(value for _, value in query.preferences))
    return {"steps": trace, "items": [p for p, _ in results]}
