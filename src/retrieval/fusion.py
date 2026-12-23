"""Reciprocal rank fusion for deduplication and candidate ranking."""


def reciprocal_rank_fusion(
    *candidate_lists: tuple[tuple[str, float], ...],
    k: int = 60,
) -> dict[str, tuple[int, float]]:
    """Fuse ranked lists using Reciprocal Rank Fusion.

    Returns a mapping of chunk_id -> (fusion_rank, fusion_score).
    Duplicate chunk IDs within a single candidate list are counted once at
    their first rank in that list.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("k must be a non-negative integer.")

    scores: dict[str, float] = {}

    for candidates in candidate_lists:
        seen_in_list: set[str] = set()
        for rank, (chunk_id, _) in enumerate(candidates, start=1):
            if chunk_id in seen_in_list:
                continue
            seen_in_list.add(chunk_id)
            scores[chunk_id] = scores.get(chunk_id, 0.0) + (1.0 / (k + rank))

    # Sort by score descending, breaking ties deterministically by chunk_id.
    sorted_items = sorted(scores.items(), key=lambda item: (-item[1], item[0]))

    # Return mapping of chunk_id to (rank, score)
    return {
        chunk_id: (rank, score)
        for rank, (chunk_id, score) in enumerate(sorted_items, start=1)
    }
