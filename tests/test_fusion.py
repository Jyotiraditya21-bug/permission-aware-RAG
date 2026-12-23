import math

import pytest

from src.retrieval.fusion import reciprocal_rank_fusion


def test_reciprocal_rank_fusion():
    lexical = (
        ("c1", 0.9),
        ("c2", 0.5),
        ("c3", 0.2),
    )
    dense = (
        ("c2", 0.95),
        ("c4", 0.8),
        ("c1", 0.7),
    )

    # rank 1 for c1 (lex) and c2 (den)
    # rank 2 for c2 (lex) and c4 (den)
    # rank 3 for c3 (lex) and c1 (den)

    fused = reciprocal_rank_fusion(lexical, dense, k=60)

    assert len(fused) == 4

    c1_score = 1.0 / (60 + 1) + 1.0 / (60 + 3)
    c2_score = 1.0 / (60 + 2) + 1.0 / (60 + 1)

    assert fused["c2"][1] == c2_score
    assert fused["c1"][1] == c1_score

    # c2 > c1
    assert fused["c2"][0] == 1
    assert fused["c1"][0] == 2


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
