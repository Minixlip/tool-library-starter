import pytest

from retrieval import cosine_similarity, dot_product, magnitude


def test_dot_product():
    assert dot_product([3, 4], [6, 8]) == 50


def test_magnitude():
    assert magnitude([3, 4]) == pytest.approx(5)


def test_cosine_is_zero_for_orthogonal_vectors():
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0)


def test_cosine_is_negative_one_for_opposite_vectors():
    assert cosine_similarity([1, 0], [-1, 0]) == pytest.approx(-1)


def test_cosine_is_one_for_parallel_vectors_of_different_lengths():
    assert cosine_similarity([3, 4], [6, 8]) == pytest.approx(1)


def test_cosine_is_symmetric():
    assert cosine_similarity([1, 2], [3, 4]) == pytest.approx(cosine_similarity([3, 4], [1, 2]))


def test_cosine_rejects_a_zero_vector():
    with pytest.raises(ValueError, match="non-zero"):
        cosine_similarity([0, 0], [1, 0])
