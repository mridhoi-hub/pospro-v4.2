from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import threading
import time

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_access import (
    firestore_cached_get,
    invalidate_collection,
)
from app.repositories.firestore_metrics import RequestCounters, request_counters
from app.repositories.jual_repo import JualRepo


def test_repository_cache_counts_reads_and_invalidates_after_write(fake_db) -> None:
    repo = BaseFirestoreRepo(fake_db, "kp_menu")
    counters = RequestCounters()
    token = request_counters.set(counters)
    try:
        repo.set_doc("m1", {"nama": "Nasi"})
        assert repo.get_doc("m1", cache_ttl=60) == {"nama": "Nasi", "id": "m1"}
        assert repo.get_doc("m1", cache_ttl=60) == {"nama": "Nasi", "id": "m1"}
        repo.update_doc("m1", {"harga": 12000})
        assert repo.get_doc("m1", cache_ttl=60) == {
            "nama": "Nasi",
            "harga": 12000,
            "id": "m1",
        }
    finally:
        request_counters.reset(token)

    assert counters.reads == 2
    assert counters.writes == 2
    assert counters.cache_hits == 1
    assert counters.cache_misses == 2


def test_list_query_counts_documents_and_respects_limit(fake_db) -> None:
    repo = BaseFirestoreRepo(fake_db, "kp_draft")
    for index in range(4):
        repo.set_doc(f"d{index}", {"ts": index})

    counters = RequestCounters()
    token = request_counters.set(counters)
    try:
        docs = repo.list_docs(order_field="ts", limit=2, descending=True)
    finally:
        request_counters.reset(token)

    assert [doc["ts"] for doc in docs] == [3, 2]
    assert counters.reads == 2


def test_metrics_endpoint_is_admin_only_and_returns_profiler_schema(client) -> None:
    assert client.get("/metrics").status_code == 401

    response = client.get(
        "/metrics", headers={"Authorization": "Bearer token-admin"}
    )

    assert response.status_code == 200
    metrics = response.json()
    assert {
        "total_reads",
        "total_writes",
        "cache_hits",
        "cache_misses",
        "cache_hit_rate",
        "top_expensive_endpoints",
        "slowest_endpoints",
    } <= metrics.keys()


def test_concurrent_cache_misses_share_one_loader(fake_db) -> None:
    load_count = 0
    lock = threading.Lock()

    def load() -> dict[str, str]:
        nonlocal load_count
        with lock:
            load_count += 1
        time.sleep(0.02)
        return {"value": "cached"}

    def get_value() -> dict[str, str]:
        return firestore_cached_get(
            fake_db, "dedupe_test", "one", 60, load
        )

    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            values = list(pool.map(lambda _: get_value(), range(8)))
    finally:
        invalidate_collection(fake_db, "dedupe_test")

    assert values == [{"value": "cached"}] * 8
    assert load_count == 1


def test_update_returns_merged_document_without_second_read(fake_db) -> None:
    repo = JualRepo(fake_db)
    created = repo.create_jual({"total": 100})
    jual_id = created["id"]
    counters = RequestCounters()
    token = request_counters.set(counters)
    try:
        updated = repo.update_jual(jual_id, {"total": 120})
    finally:
        request_counters.reset(token)

    assert updated == {"total": 120, "id": jual_id}
    assert counters.reads == 1
    assert counters.writes == 1
