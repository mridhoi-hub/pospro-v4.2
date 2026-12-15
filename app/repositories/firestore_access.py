from __future__ import annotations

import copy
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, TypeVar

from app.repositories.firestore_metrics import (
    increment_cache_hit,
    increment_cache_miss,
    increment_read,
    increment_write,
)

T = TypeVar("T")
_MAX_CACHE_ENTRIES = 256
_MAX_CACHED_QUERY_DOCS = 1000
_MAX_CACHED_DOCS = 5000
_cache_lock = threading.RLock()
_cache: OrderedDict[tuple[Any, ...], tuple[float, Any, int, Any]] = OrderedDict()
_load_locks = tuple(threading.Lock() for _ in range(64))
_collection_generations: dict[tuple[int, str], int] = {}
_cached_docs = 0


def _cache_key(db: Any, collection: str) -> tuple[int, str]:
    return id(db), collection


def invalidate_collection(db: Any, collection: str) -> None:
    global _cached_docs
    prefix = _cache_key(db, collection)
    with _cache_lock:
        _collection_generations[prefix] = _collection_generations.get(prefix, 0) + 1
        for key in [key for key in _cache if key[:2] == prefix]:
            _, _, size, _ = _cache.pop(key)
            _cached_docs -= size


def _get_or_load(
    key: tuple[Any, ...],
    ttl: float,
    loader: Callable[[], T],
    saved_reads: Callable[[T], int],
    owner: Any,
) -> T:
    global _cached_docs
    if ttl <= 0:
        increment_cache_miss()
        return loader()

    now = time.monotonic()
    with _cache_lock:
        entry = _cache.get(key)
        if entry is not None and entry[0] > now and entry[3] is owner:
            _cache.move_to_end(key)
            increment_cache_hit(saved_reads(entry[1]))
            return copy.deepcopy(entry[1])
        if entry is not None:
            _, _, size, _ = _cache.pop(key)
            _cached_docs -= size

    lock = _load_locks[hash(key) % len(_load_locks)]
    with lock:
        now = time.monotonic()
        with _cache_lock:
            entry = _cache.get(key)
            if entry is not None and entry[0] > now and entry[3] is owner:
                _cache.move_to_end(key)
                increment_cache_hit(saved_reads(entry[1]))
                return copy.deepcopy(entry[1])
            if entry is not None:
                _, _, size, _ = _cache.pop(key)
                _cached_docs -= size
            generation = _collection_generations.get((key[0], key[1]), 0)

        increment_cache_miss()
        value = loader()
        read_count = saved_reads(value)
        cache_size = max(read_count, 1)
        should_cache = (
            read_count <= _MAX_CACHED_QUERY_DOCS
            and cache_size <= _MAX_CACHED_DOCS
        )
        with _cache_lock:
            if (
                should_cache
                and generation == _collection_generations.get((key[0], key[1]), 0)
            ):
                while _cache and (
                    len(_cache) >= _MAX_CACHE_ENTRIES
                    or _cached_docs + cache_size > _MAX_CACHED_DOCS
                ):
                    _, (_, _, removed_size, _) = _cache.popitem(last=False)
                    _cached_docs -= removed_size
                _cache[key] = (
                    time.monotonic() + ttl, copy.deepcopy(value), cache_size, owner
                )
                _cached_docs += cache_size
                _cache.move_to_end(key)
        return value


def firestore_get(doc_ref: Any, transaction: Any | None = None) -> Any:
    snapshot = (
        doc_ref.get()
        if transaction is None
        else doc_ref.get(transaction=transaction)
    )
    increment_read()
    return snapshot


def firestore_query(query: Any) -> list[Any]:
    snapshots = list(query.stream())
    increment_read(len(snapshots))
    return snapshots


def firestore_set(
    doc_ref: Any,
    payload: dict[str, Any],
    *,
    merge: bool = False,
    db: Any,
    collection: str,
) -> None:
    doc_ref.set(payload, merge=merge)
    increment_write()
    invalidate_collection(db, collection)


def firestore_update(
    doc_ref: Any, fields: dict[str, Any], *, db: Any, collection: str
) -> None:
    doc_ref.update(fields)
    increment_write()
    invalidate_collection(db, collection)


def firestore_delete(
    doc_ref: Any,
    *,
    db: Any,
    collection: str,
    transaction: Any | None = None,
) -> None:
    if transaction is None:
        doc_ref.delete()
    else:
        transaction.delete(doc_ref)
    increment_write()
    invalidate_collection(db, collection)


def firestore_transaction(db: Any, callback: Callable[[Any], T]) -> T:
    if hasattr(db, "run_in_transaction"):
        return db.run_in_transaction(callback)

    from firebase_admin import firestore

    @firestore.transactional
    def run(tx: Any) -> T:
        return callback(tx)

    return run(db.transaction())


def firestore_cached_get(
    db: Any,
    collection: str,
    doc_id: str,
    ttl: float,
    loader: Callable[[], T],
) -> T:
    key = (*_cache_key(db, collection), "doc", doc_id)
    return _get_or_load(key, ttl, loader, lambda _value: 1, db)


def firestore_cached_query(
    db: Any,
    collection: str,
    query_key: tuple[Any, ...],
    ttl: float,
    loader: Callable[[], list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    key = (*_cache_key(db, collection), "query", *query_key)
    return _get_or_load(key, ttl, loader, len, db)
