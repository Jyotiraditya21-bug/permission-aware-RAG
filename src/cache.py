"""Semantic answer caching with exact scope and evidence compatibility."""
import time
from collections.abc import Sequence

from src.acl import fingerprint
from src.indexes.dense import cosine_similarity
from src.models import AccessScope, Answer, RetrievalResult, Route


class CacheEntry:
    def __init__(
        self,
        query: str,
        query_vector: tuple[float, ...],
        scope_fingerprint: str,
        corpus_version: str,
        answer: Answer,
        evidence_ids: frozenset[str],
        expires_at: float,
        route: Route,
    ):
        self.query = query
        self.query_vector = query_vector
        self.scope_fingerprint = scope_fingerprint
        self.corpus_version = corpus_version
        self.answer = answer
        self.evidence_ids = evidence_ids
        self.expires_at = expires_at
        self.route = route


class SemanticCache:
    def __init__(
        self,
        similarity_threshold: float = 0.95,
        default_ttl_sec: float = 3600.0,
        max_entries: int = 256,
    ) -> None:
        self._entries: list[CacheEntry] = []
        self.similarity_threshold = similarity_threshold
        self.default_ttl_sec = default_ttl_sec
        self.max_entries = max_entries

    def _prune_expired(self, now: float) -> None:
        self._entries = [entry for entry in self._entries if entry.expires_at >= now]

    def put(
        self,
        query: str,
        query_vector: tuple[float, ...],
        scope: AccessScope,
        corpus_version: str,
        answer: Answer,
        evidence: Sequence[RetrievalResult],
        ttl_sec: float | None = None,
    ) -> None:
        if answer.status != "grounded":
            return

        now = time.time()
        self._prune_expired(now)

        ttl = ttl_sec if ttl_sec is not None else self.default_ttl_sec
        expires_at = now + ttl
        if self.max_entries > 0 and len(self._entries) >= self.max_entries:
            self._entries.pop(0)
        
        evidence_ids = frozenset(c.chunk_id for c in evidence)
        entry = CacheEntry(
            query=query,
            query_vector=query_vector,
            scope_fingerprint=fingerprint(scope),
            corpus_version=corpus_version,
            answer=answer,
            evidence_ids=evidence_ids,
            expires_at=expires_at,
            route=answer.route,
        )
        self._entries.append(entry)

    def get(
        self,
        query_vector: tuple[float, ...],
        scope: AccessScope,
        corpus_version: str,
        current_evidence: Sequence[RetrievalResult],
        route: Route,
    ) -> Answer | None:
        now = time.time()
        self._prune_expired(now)
        scope_fp = fingerprint(scope)
        current_evidence_ids = frozenset(c.chunk_id for c in current_evidence)
        
        best_entry = None
        best_sim = -1.0
        
        for entry in self._entries:
            if entry.scope_fingerprint != scope_fp:
                continue
            if entry.corpus_version != corpus_version:
                continue
            if entry.route != route:
                continue
                
            sim = cosine_similarity(query_vector, entry.query_vector)
            if sim >= self.similarity_threshold and sim > best_sim:
                best_entry = entry
                best_sim = sim
                
        if not best_entry:
            return None
            
        for citation in best_entry.answer.citations:
            if not frozenset(citation.chunk_ids).issubset(current_evidence_ids):
                return None
                
        return best_entry.answer
