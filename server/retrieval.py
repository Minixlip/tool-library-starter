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
    availability = "available" if tool["available"] else "unavailable"
    return (
        f'{tool["name"]}. Category: {tool["category"]}. {tool["description"]} '
        f'Loan period: {tool["loan_period_days"]} days. Availability: {availability}.'
    )


def build_store() -> None:
    started = perf_counter()
    entries = []
    for tool in tools:
        text = tool_to_text(tool)
        entries.append({"tool": tool, "text": text, "vector": embed(text)})
    store[:] = entries
    print(f"Embedded {len(store)} tools in {(perf_counter() - started) * 1000:.0f}ms", flush=True)
