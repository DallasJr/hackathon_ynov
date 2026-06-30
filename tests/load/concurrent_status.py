#!/usr/bin/env python3
"""
Test de charge léger — requêtes concurrentes sur GET /status.

Usage:
  python tests/load/concurrent_status.py
  API_URL=http://localhost:8080 python tests/load/concurrent_status.py --workers 20 --requests 100

Ne nécessite pas locust ni pytest-benchmark.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import statistics
import time

import httpx

DEFAULT_URL = os.getenv("API_URL", "http://localhost:8080").rstrip("/")


async def _fetch(client: httpx.AsyncClient, url: str) -> tuple[int, float]:
    start = time.perf_counter()
    try:
        resp = await client.get(url, timeout=10)
        elapsed = time.perf_counter() - start
        return resp.status_code, elapsed
    except Exception:
        elapsed = time.perf_counter() - start
        return 0, elapsed


async def run_load(base_url: str, workers: int, total_requests: int) -> dict:
    url = f"{base_url}/status"
    sem = asyncio.Semaphore(workers)
    latencies: list[float] = []
    codes: list[int] = []

    async def worker():
        async with sem:
            async with httpx.AsyncClient() as client:
                code, lat = await _fetch(client, url)
                codes.append(code)
                latencies.append(lat)

    start = time.perf_counter()
    await asyncio.gather(*[worker() for _ in range(total_requests)])
    duration = time.perf_counter() - start

    ok = sum(1 for c in codes if c == 200)
    return {
        "total": total_requests,
        "ok": ok,
        "errors": total_requests - ok,
        "duration_s": round(duration, 3),
        "rps": round(total_requests / duration, 2) if duration else 0,
        "latency_p50_ms": round(statistics.median(latencies) * 1000, 2),
        "latency_p95_ms": round(
            sorted(latencies)[int(len(latencies) * 0.95)] * 1000, 2
        )
        if latencies
        else 0,
    }


def main():
    parser = argparse.ArgumentParser(description="Load test léger GET /status")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--requests", type=int, default=50)
    args = parser.parse_args()

    stats = asyncio.run(run_load(args.url, args.workers, args.requests))
    print(f"URL: {args.url}/status")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    if stats["errors"] > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
