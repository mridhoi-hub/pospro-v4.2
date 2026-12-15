from __future__ import annotations

import threading
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any


@dataclass
class RequestCounters:
    reads: int = 0
    writes: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    estimated_reads_saved: int = 0


request_counters: ContextVar[RequestCounters | None] = ContextVar(
    "firestore_request_counters", default=None
)


class FirestoreMetrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.total_reads = 0
        self.total_writes = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.estimated_reads_saved = 0
        self._endpoints: dict[str, dict[str, float | int]] = {}

    def add(self, field: str, amount: int = 1) -> None:
        counters = request_counters.get()
        if counters is not None:
            setattr(counters, field, getattr(counters, field) + amount)
        total_field = f"total_{field}" if field in ("reads", "writes") else field
        with self._lock:
            setattr(self, total_field, getattr(self, total_field) + amount)

    def record_request(
        self, endpoint: str, method: str, status_code: int,
        duration_ms: float, counters: RequestCounters,
    ) -> None:
        key = f"{method} {endpoint}"
        with self._lock:
            stats = self._endpoints.setdefault(
                key,
                {
                    "requests": 0,
                    "reads": 0,
                    "writes": 0,
                    "duration_ms": 0.0,
                    "max_duration_ms": 0.0,
                    "errors": 0,
                },
            )
            stats["requests"] += 1
            stats["reads"] += counters.reads
            stats["writes"] += counters.writes
            stats["duration_ms"] += duration_ms
            stats["max_duration_ms"] = max(stats["max_duration_ms"], duration_ms)
            stats["errors"] += int(status_code >= 500)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            endpoints = {
                name: dict(stats) for name, stats in self._endpoints.items()
            }
            totals = {
                "total_reads": self.total_reads,
                "total_writes": self.total_writes,
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "estimated_reads_saved": self.estimated_reads_saved,
            }

        requests = totals["cache_hits"] + totals["cache_misses"]
        hit_rate = totals["cache_hits"] / requests if requests else 0.0
        read_opportunities = totals["estimated_reads_saved"] + totals["total_reads"]
        read_reduction = (
            totals["estimated_reads_saved"] / read_opportunities
            if read_opportunities
            else 0.0
        )

        def endpoint_row(name: str, stats: dict[str, float | int]) -> dict[str, Any]:
            count = int(stats["requests"])
            return {
                "endpoint": name,
                "total_reads": int(stats["reads"]),
                "average_reads_per_request": round(int(stats["reads"]) / count, 2),
                "total_writes": int(stats["writes"]),
                "average_response_time_ms": round(float(stats["duration_ms"]) / count, 2),
                "max_response_time_ms": round(float(stats["max_duration_ms"]), 2),
                "requests": count,
                "errors": int(stats["errors"]),
            }

        rows = [endpoint_row(name, stats) for name, stats in endpoints.items()]
        top_expensive = sorted(
            rows, key=lambda row: (row["total_reads"] + row["total_writes"]), reverse=True
        )[:10]
        slowest = sorted(
            rows, key=lambda row: row["average_response_time_ms"], reverse=True
        )[:10]

        return {
            **totals,
            "cache_hit_rate": f"{hit_rate:.0%}",
            "cache_miss_rate": f"{1 - hit_rate:.0%}",
            "estimated_firestore_read_reduction": f"{read_reduction:.0%}",
            "top_expensive_endpoints": top_expensive,
            "slowest_endpoints": slowest,
        }


firestore_metrics = FirestoreMetrics()


def increment_read(count: int = 1) -> None:
    firestore_metrics.add("reads", count)


def increment_write(count: int = 1) -> None:
    firestore_metrics.add("writes", count)


def increment_cache_hit(reads_saved: int = 1) -> None:
    firestore_metrics.add("cache_hits")
    firestore_metrics.add("estimated_reads_saved", reads_saved)


def increment_cache_miss() -> None:
    firestore_metrics.add("cache_misses")
