# Minimal OpenMP simulation — shared-memory multithreading (Python stdlib only)
# Maps C OpenMP (#pragma omp ...) to threading + ThreadPoolExecutor.
from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from typing import Callable

# --- Runtime (omp.h) ---------------------------------------------------------

_team_size: ContextVar[int] = ContextVar("omp_team_size", default=1)
_thread_num: ContextVar[int] = ContextVar("omp_thread_num", default=0)
_default_threads = min(8, os.cpu_count() or 4)
_num_threads: int | None = None


def omp_set_num_threads(n: int) -> None:
    global _num_threads
    _num_threads = max(1, n)


def omp_get_max_threads() -> int:
    return _num_threads or _default_threads


def omp_get_num_threads() -> int:
    return _team_size.get()


def omp_get_thread_num() -> int:
    return _thread_num.get()


def _run_team(worker: Callable[[int, threading.Barrier | None], None], n: int | None = None) -> None:
    """Launch a thread team; each worker receives (tid, barrier)."""
    size = n or omp_get_max_threads()
    barrier = threading.Barrier(size) if size > 1 else None

    def run_one(tid: int) -> None:
        tok_team = _team_size.set(size)
        tok_tid = _thread_num.set(tid)
        try:
            worker(tid, barrier)
        finally:
            _thread_num.reset(tok_tid)
            _team_size.reset(tok_team)

    with ThreadPoolExecutor(max_workers=size) as pool:
        list(pool.map(run_one, range(size)))


# --- Directives --------------------------------------------------------------

def parallel(fn: Callable[[], None], *, num_threads: int | None = None) -> None:
    """#pragma omp parallel"""
    _run_team(lambda _tid, _b: fn(), num_threads)


def parallel_for(count: int, body: Callable[[int], None], *, num_threads: int | None = None) -> None:
    """#pragma omp parallel for — static chunk scheduling."""
    if count <= 0:
        return
    n = num_threads or omp_get_max_threads()
    chunk = max(1, (count + n - 1) // n)

    def worker(tid: int, _barrier: threading.Barrier | None) -> None:
        start = tid * chunk
        for i in range(start, min(count, start + chunk)):
            body(i)

    _run_team(worker, n)


def parallel_for_reduction(
    count: int,
    init: int,
    op: str,
    body: Callable[[int, int], int],
    *,
    num_threads: int | None = None,
) -> int:
    """#pragma omp parallel for reduction(+:var)"""
    n = num_threads or omp_get_max_threads()
    lock = threading.Lock()
    partials: list[int] = []

    def worker(tid: int, _barrier: threading.Barrier | None) -> None:
        chunk = max(1, (count + n - 1) // n)
        start = tid * chunk
        local = init
        for i in range(start, min(count, start + chunk)):
            local = body(i, local)
        with lock:
            partials.append(local)

    _run_team(worker, n)
    total = init
    for p in partials:
        total = total + p if op == "+" else total * p
    return total


# --- Demo --------------------------------------------------------------------

def main() -> None:
    print("=== Minimal OpenMP (Python) ===\n")

    # 1. #pragma omp parallel
    print("1. Parallel hello:")
    parts: list[str] = []

    def hello() -> None:
        tid = omp_get_thread_num()
        parts.append(f"hello({tid}) world({tid})")

    parallel(hello, num_threads=4)
    print("   ", " ".join(sorted(parts)))

    # 2. #pragma omp parallel for + reduction(+:sum)
    print("\n2. Reduction sum 0..999:")
    n = 1000
    total = parallel_for_reduction(
        n, 0, "+", lambda i, acc: acc + i, num_threads=4
    )
    expected = (n - 1) * n // 2
    print(f"   sum={total}  (expected {expected})")

    # 3. Shared vs private (race on shared variable)
    print("\n3. Shared variable (last writer wins):")
    b = 0
    lock = threading.Lock()

    def write_b(i: int) -> None:
        nonlocal b
        with lock:
            b = 50 + i

    parallel_for(1000, write_b, num_threads=4)
    print(f"   b={b}  (expected 1049 — last iteration i=999)")

    # 4. Barrier — all threads finish phase 1 before any starts phase 2
    print("\n4. Barrier (call1 then call2):")
    log: list[str] = []
    log_lock = threading.Lock()

    def phased(tid: int, barrier: threading.Barrier | None) -> None:
        with log_lock:
            log.append(f"call1({tid})")
        if barrier:
            barrier.wait()
        with log_lock:
            log.append(f"call2({tid})")

    _run_team(phased, 4)
    call1_end = max(i for i, s in enumerate(log) if "call1" in s)
    call2_start = min(i for i, s in enumerate(log) if "call2" in s)
    print(f"   all call1 before call2: {call1_end < call2_start}")
    print("   ", " -> ".join(log))


if __name__ == "__main__":
    main()
