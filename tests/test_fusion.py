"""Unit tests for reciprocal rank fusion."""

import math
import pytest

from src.retrieval.fusion import reciprocal_rank_fusion


def test_rrf_fuses_multiple_lists() -> None:
    list_a = (("c1", 0.9), ("c2", 0.8))
    list_b = (("c2", 0.95), ("c3", 0.7))

    result = reciprocal_rank_fusion(list_a, list_b, k=60)

    assert result["c2"][0] == 1
    assert math.isclose(result["c2"][1], 1.0 / 62 + 1.0 / 61)
    assert math.isclose(result["c1"][1], 1.0 / 61)
    assert math.isclose(result["c3"][1], 1.0 / 62)


def test_rrf_deduplicates_within_single_list() -> None:
    duplicated = (("c1", 0.9), ("c1", 0.8), ("c2", 0.7))

    result = reciprocal_rank_fusion(duplicated, k=60)

    assert math.isclose(result["c1"][1], 1.0 / 61)
    assert math.isclose(result["c2"][1], 1.0 / 63)
    assert result["c1"][0] == 1
    assert result["c2"][0] == 2


def test_rrf_breaks_ties_deterministically() -> None:
    list_a = (("b", 1.0),)
    list_b = (("a", 1.0),)

    result = reciprocal_rank_fusion(list_a, list_b, k=60)

    assert list(result.keys()) == ["a", "b"]
    assert result["a"][0] == 1
    assert result["b"][0] == 2


@pytest.mark.parametrize("bad_k", [-1, -60, True, False, 1.5])
def test_rrf_rejects_invalid_k(bad_k) -> None:
    with pytest.raises(ValueError, match="non-negative integer"):
        reciprocal_rank_fusion((("c1", 1.0),), k=bad_k)
