"""Vector similarity and Tool Library catalogue retrieval."""

import math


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
