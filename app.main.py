# app/router.py
from dataclasses import dataclass
import time

@dataclass
class RouteResult:
    answer: str
    source: str          # "verified_dataset" | "experimental_gpt" | "fallback_abstain"
    confidence: float
    latency_ms: float
    gibberish_flagged: bool = False

def looks_like_gibberish(text: str) -> bool:
    cleaned = text.strip()
    if not cleaned:
        return True
    # euristică rapidă: prea puține spații sau caractere non-alfanumerice dominante
    words = cleaned.split()
    if len(words) >= 4 and (sum(len(w) for w in words) / len(words)) > 18:
        return True
    non_alpha = sum(1 for c in cleaned if not c.isalnum() and not c.isspace())
    return (non_alpha / len(cleaned)) > 0.45

def route_query(query: str, mode: str, retriever, model_adapter, threshold: float = 0.82) -> RouteResult:
    t0 = time.perf_counter()

    if mode in ("hybrid", "dataset_only"):
        hit = retriever.search(query) # -> {"answer": ..., "score": ...} or None
        if hit and hit["score"] >= threshold:
            return RouteResult(
                answer=hit["answer"],
                source="verified_dataset",
                confidence=round(hit["score"], 4),
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            )
        if mode == "dataset_only":
            return RouteResult(
                answer="Nu există acoperire verificată în dataset pentru această întrebare.",
                source="fallback_abstain",
                confidence=hit["score"] if hit else 0.0,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            )

    raw = model_adapter.generate(query)
    flagged = looks_like_gibberish(raw)
    answer = (
        "Modelul experimental a produs un răspuns instabil (blocat de guardrail)."
        if flagged else raw
    )
    return RouteResult(
        answer=answer,
        source="fallback_abstain" if flagged else "experimental_gpt",
        confidence=0.0,
        latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        gibberish_flagged=flagged,
    )