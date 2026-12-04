"""Vector similarity and Tool Library catalogue retrieval."""

import math
from time import perf_counter

from data.tools import tools
from llm import embed

store = []


def dot_product(a: list[float], b: list[float]) -> float:
    return sum(left * right for left, right in zip(a, b, strict=True))


def magnitude(vector: list[float]) -> float:
    return math.sqrt(sum(value * value for value in vector))


def cosine_similarity(a: list[float], b: list[float]) -> float:
    product = dot_product(a, b)
    scale = magnitude(a) * magnitude(b)
    if scale == 0:
        raise ValueError("Cosine similarity requires non-zero vectors.")
    return product / scale


def tool_to_text(tool: dict) -> str:
    return tool["description"]


def tool_to_prompt_text(tool: dict) -> str:
    availability = "available" if tool["available"] else "unavailable"
    return (
        f'{tool["name"]}. Category: {tool["category"]}. {tool["description"]} '
        f'Loan period: {tool["loan_period_days"]} days. Availability: {availability}.'
    )


def store_entry(tool: dict) -> dict:
    return {"tool": tool, "text": tool_to_prompt_text(tool), "vector": embed(tool_to_text(tool))}


def build_store() -> None:
    started = perf_counter()
    store[:] = [store_entry(tool) for tool in tools]
    print(f"Embedded {len(store)} tools in {(perf_counter() - started) * 1000:.0f}ms", flush=True)


def refresh_tool(tool: dict) -> None:
    replacement = store_entry(tool)
    for index, entry in enumerate(store):
        if entry["tool"]["id"] == tool["id"]:
            store[index] = replacement
            return
    store.append(replacement)


def retrieve(question: str, k: int = 3) -> list[dict]:
    if k <= 0:
        return []

    query_vector = embed(question)
    scored = [
        {**entry, "score": cosine_similarity(query_vector, entry["vector"])}
        for entry in store
    ]
    return sorted(scored, key=lambda entry: entry["score"], reverse=True)[:k]
