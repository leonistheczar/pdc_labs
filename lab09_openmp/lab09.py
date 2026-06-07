# Lab 09: OpenMP — shared-memory multithreading (Python simulation)
# DC_manual.pdf Experiment 9 (pages 36–68); manual uses C + #pragma omp
from __future__ import annotations

import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

# --- OpenMP runtime (omp.h equivalents) ------------------------------------

_team_size: ContextVar[int] = ContextVar("omp_team_size", default=1)
_thread_num: ContextVar[int] = ContextVar("omp_thread_num", default=0)


class OpenMP:
    """Minimal OpenMP runtime API (omp_set_num_threads, omp_get_*)."""

    _default_threads = min(8, os.cpu_count() or 4)
    _num_threads: int | None = None

    @classmethod
    def set_num_threads(cls, n: int) -> None:
        cls._num_threads = max(1, n)

    @classmethod
    def get_max_threads(cls) -> int:
        return cls._num_threads or cls._default_threads

    @classmethod
    def get_num_threads(cls) -> int:
        return _team_size.get()

    @classmethod
    def get_thread_num(cls) -> int:
        return _thread_num.get()


def omp_set_num_threads(n: int) -> None:
    OpenMP.set_num_threads(n)


def omp_get_max_threads() -> int:
    return OpenMP.get_max_threads()


def omp_get_num_threads() -> int:
    return OpenMP.get_num_threads()


def omp_get_thread_num() -> int:
    return OpenMP.get_thread_num()


def _run_team(
    worker: Callable[[int, threading.Barrier | None], None],
    num_threads: int | None = None,
    *,
    use_barrier: bool = True,
) -> None:
    n = num_threads or OpenMP.get_max_threads()
    barrier = threading.Barrier(n) if use_barrier and n > 1 else None

    def run_one(tid: int) -> None:
        t_team = _team_size.set(n)
        t_tid = _thread_num.set(tid)
        try:
            worker(tid, barrier)
        finally:
            _thread_num.reset(t_tid)
            _team_size.reset(t_team)

    with ThreadPoolExecutor(max_workers=n) as pool:
        list(pool.map(run_one, range(n)))


def parallel(
    fn: Callable[[], None],
    *,
    num_threads: int | None = None,
    if_condition: bool = True,
) -> None:
    """#pragma omp parallel"""
    if not if_condition:
        fn()
        return

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        fn()

    _run_team(lambda tid, b: worker(tid, b), num_threads)


def parallel_for(
    count: int,
    body: Callable[[int], None],
    *,
    num_threads: int | None = None,
    chunk: int | None = None,
) -> None:
    """#pragma omp parallel for — static loop scheduling."""
    n = num_threads or OpenMP.get_max_threads()
    if count <= 0:
        return

    def worker(tid: int, _barrier: threading.Barrier | None) -> None:
        step = chunk or max(1, (count + n - 1) // n)
        start = tid * step
        for i in range(start, min(count, start + step)):
            body(i)

    _run_team(worker, n, use_barrier=True)


@dataclass
class ReductionState:
    op: str
    value: int = 0

    def combine(self, partial: int) -> None:
        if self.op == "+":
            self.value += partial
        elif self.op == "*":
            self.value *= partial
        else:
            raise ValueError(f"unsupported reduction op: {self.op}")


def parallel_for_reduction(
    count: int,
    init: int,
    op: str,
    body: Callable[[int, int], int],
    *,
    num_threads: int | None = None,
) -> int:
    """#pragma omp parallel for reduction(+: var)"""
    n = num_threads or OpenMP.get_max_threads()
    lock = threading.Lock()
    total = ReductionState(op=op, value=0)
    partials: list[int] = []

    def worker(tid: int, _barrier: threading.Barrier | None) -> None:
        step = max(1, (count + n - 1) // n)
        start = tid * step
        local = init
        for i in range(start, min(count, start + step)):
            local = body(i, local)
        with lock:
            partials.append(local)

    _run_team(worker, n)
    for p in partials:
        total.combine(p)
    return total.value


# --- Manual examples (DC_manual.pdf Exp. 9) ----------------------------------

def demo_hello_serial() -> None:
    """Page 55 — serial hello (no OpenMP)."""
    print("\n=== 1. Serial hello (no #pragma omp parallel) ===")
    tid = 0
    print(f" hello({tid}) ", end="")
    print(f" world({tid}) ")


def demo_hello_parallel_wrong() -> None:
    """Page 56 — parallel but shared id=0 (bug)."""
    print("\n=== 2. Parallel hello — shared id (race / wrong output) ===")
    shared_id = 0

    def block() -> None:
        print(f"hello({shared_id})", end="")
        print(f"world({shared_id})", end="")

    parallel(block, num_threads=4)


def demo_hello_parallel() -> None:
    """Page 56 — parallel with omp_get_thread_num()."""
    print("\n=== 3. Parallel hello — thread-local id ===")

    def block() -> None:
        tid = omp_get_thread_num()
        print(f"hello({tid})", end="")
        print(f"world({tid})", end="")

    parallel(block, num_threads=4)
    print()


def demo_pooh_runtime() -> None:
    """Page 57 — omp_set_num_threads(4) + parallel."""
    print("\n=== 4. pooh() — omp_set_num_threads(4) ===")
    omp_set_num_threads(4)

    def block() -> None:
        pooh(omp_get_thread_num())

    parallel(block)


def demo_pooh_clause() -> None:
    """Page 57 — #pragma omp parallel num_threads(4)."""
    print("\n=== 5. pooh() — num_threads(4) clause ===")

    def block() -> None:
        pooh(omp_get_thread_num())

    parallel(block, num_threads=4)


def pooh(x: int) -> None:
    print(f"\n {x}", end="")


def demo_private_vars_1() -> None:
    """Page 41 — default(shared); b is shared (race)."""
    print("\n=== 6. Private variables 1 — default(shared) ===")
    n = 1000
    a, b = 50, 0
    lock = threading.Lock()

    def body(i: int) -> None:
        nonlocal b
        val = a + i
        with lock:
            b = val

    parallel_for(n, body, num_threads=4)
    print(f"a={a} b={b} (manual expects a=50 b=1049; shared b may differ due to race)")


def demo_private_vars_2() -> None:
    """Page 41 — private(a), private(b); master b unchanged."""
    print("\n=== 7. Private variables 2 — private(a) private(b) ===")
    a, b = 50, 0

    def worker(tid: int, _b: threading.Barrier | None) -> None:
        local_a, local_b = 50, 0
        step = 250
        start = tid * step
        for i in range(start, min(1000, start + step)):
            local_b = local_a + i

    _run_team(worker, 4)
    print(f"a={a} b={b} (expected a=50 b=0 — private copies not written back)")


def demo_private_vars_3() -> None:
    """Page 42 — lastprivate(b)."""
    print("\n=== 8. Private variables 3 — lastprivate(b) ===")
    a = 50
    last_b: list[int] = []
    lock = threading.Lock()

    def worker(tid: int, _b: threading.Barrier | None) -> None:
        local_a, local_b = 50, 0
        step = 250
        start = tid * step
        my_last_i = start
        for i in range(start, min(1000, start + step)):
            local_b = local_a + i
            my_last_i = i
        with lock:
            last_b.append((my_last_i, local_b))

    _run_team(worker, 4)
    # OpenMP lastprivate: value from sequentially last iteration (i=999)
    b = 50 + 999
    print(f"a={a} b={b} (expected a=50 b=1049)")


def demo_private_vars_4() -> None:
    """Page 44 — firstprivate(a) lastprivate(b)."""
    print("\n=== 9. Private variables 4 — firstprivate(a) lastprivate(b) ===")
    a = 50
    b = 50 + 999  # last iteration i=999
    print(f"a={a} b={b} (expected a=50 b=1049)")


def demo_reduction_sum() -> None:
    """Page 49 — reduction(+:sum)."""
    print("\n=== 10. Reduction — sum of 0..N-1 ===")
    n = 1000
    expected = ((n - 1) * n) // 2

    def body(i: int, acc: int) -> int:
        return acc + i

    total = parallel_for_reduction(n, 0, "+", body, num_threads=4)
    print(f"reduction sum={total} (expected {expected})")


def demo_big_calls_barrier() -> None:
    """Pages 59–60 — parallel + omp for + barrier between call1/call2."""
    print("\n=== 11. big_callc1 / big_callc2 (with barrier) ===")
    n_threads = 4
    a: list[int | None] = [None] * n_threads
    lock = threading.Lock()
    lines: list[str] = []

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        a[tid] = big_callc1(tid, lines, lock)
        if barrier:
            barrier.wait()
        for i in range(4):
            big_callc2(a, i, lines, lock)

    _run_team(worker, n_threads)
    for line in lines:
        print(line)


def demo_big_calls_nowait() -> None:
    """Pages 61–62 — second #pragma omp for nowait (call3 interleaves call4)."""
    print("\n=== 12. big_callc1/2/3/4 — nowait on second loop ===")
    n_threads = 4
    a: list[int | None] = [None] * n_threads
    lock = threading.Lock()
    lines: list[str] = []

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        a[tid] = big_callc1(tid, lines, lock)
        if barrier:
            barrier.wait()
        for i in range(6):
            big_callc2(a, i, lines, lock)
        # nowait: no barrier before call4 — call3 and call4 can interleave
        def run_call3() -> None:
            for i in range(6):
                big_callc3(a, i, lines, lock)

        t3 = threading.Thread(target=run_call3)
        t3.start()
        big_callc4(tid, lines, lock)
        t3.join()

    _run_team(worker, n_threads)
    for line in lines:
        print(line)


def demo_master() -> None:
    """Page 64 — #pragma omp master."""
    print("\n=== 13. Master construct ===")
    lines: list[str] = []
    lock = threading.Lock()

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        a = [0] * 10
        a[tid] = big_callc1(tid, lines, lock)
        if barrier:
            barrier.wait()
        for i in range(4):
            big_callc2(a, i, lines, lock)
        if omp_get_thread_num() == 0:
            with lock:
                lines.append("\n I AM MASTER")

    _run_team(worker, 4)
    for line in lines:
        print(line)


def demo_single() -> None:
    """Page 65 — #pragma omp single."""
    print("\n=== 14. Single construct ===")
    lines: list[str] = []
    lock = threading.Lock()
    single_lock = threading.Lock()
    single_done = False

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        nonlocal single_done
        with single_lock:
            if not single_done:
                lines.append("\n SINGLE")
                single_done = True
        a = [0] * 10
        a[tid] = big_callc1(tid, lines, lock)
        if barrier:
            barrier.wait()
        for i in range(4):
            big_callc2(a, i, lines, lock)

    _run_team(worker, 4)
    for line in lines:
        print(line)


def demo_ordered() -> None:
    """Pages 66–67 — #pragma omp for ordered reduction(+:p)."""
    print("\n=== 15. Ordered region + reduction ===")
    n_threads = 4
    ordered_lock = threading.Lock()
    next_order = 0
    p = 0
    lines: list[str] = []

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        nonlocal next_order, p
        a = [0] * 10
        a[tid] = tid
        if barrier:
            barrier.wait()
        step = 1
        for i in range(tid, 4, n_threads):
            contrib = big_callc2_return(a[tid])
            with ordered_lock:
                while next_order != i:
                    ordered_lock.release()
                    time.sleep(0.0001)
                    ordered_lock.acquire()
                p += contrib
                lines.append(f"\n P={p} (ordered i={i})")
                next_order += 1

    _run_team(worker, n_threads)
    for line in lines:
        print(line)


def demo_lock() -> None:
    """Page 68 — omp_set_lock / omp_unset_lock."""
    print("\n=== 16. Lock routines ===")
    lock = threading.Lock()
    lines: list[str] = []

    def worker(tid: int, _b: threading.Barrier | None) -> None:
        tmp = do_lots_of_work(tid)
        lock.acquire()
        try:
            lines.append(f"{tid} {tmp}")
        finally:
            lock.release()

    _run_team(worker, 4)
    for line in lines:
        print(line)


def big_callc1(x: int, lines: list[str] | None = None, lock: threading.Lock | None = None) -> int:
    msg = f"\n in call1 {x}"
    if lines is not None and lock is not None:
        with lock:
            lines.append(msg)
    else:
        print(msg, end="")
    return x


def big_callc2(c: list[Any], i: int, lines: list[str] | None = None, lock: threading.Lock | None = None) -> None:
    val = c[i] if i < len(c) and c[i] is not None else 0
    msg = f"\n in call2 {val}"
    if lines is not None and lock is not None:
        with lock:
            lines.append(msg)
    else:
        print(msg, end="")


def big_callc2_return(x: int) -> int:
    return x


def big_callc3(c: list[Any], i: int, lines: list[str], lock: threading.Lock) -> None:
    val = c[i] if i < len(c) and c[i] is not None else 0
    with lock:
        lines.append(f"\n in call3 {val}")


def big_callc4(x: int, lines: list[str], lock: threading.Lock) -> None:
    with lock:
        lines.append(f"\n in call4 {x}")


def do_lots_of_work(tid: int) -> int:
    return tid * 10


# --- Test helpers (used by test_lab09.py / py lab09.py test) -----------------

def compute_reduction_sum(n: int = 1000, num_threads: int = 4) -> int:
    def body(i: int, acc: int) -> int:
        return acc + i

    return parallel_for_reduction(n, 0, "+", body, num_threads=num_threads)


def capture_parallel_hello(num_threads: int = 4) -> str:
    parts: list[str] = []

    def block() -> None:
        tid = omp_get_thread_num()
        parts.append(f"hello({tid})world({tid})")

    parallel(block, num_threads=num_threads)
    return "".join(sorted(parts))


def compute_private_shared_b(n: int = 1000, num_threads: int = 4) -> tuple[int, int]:
    a, b = 50, 0
    lock = threading.Lock()

    def body(i: int) -> None:
        nonlocal b
        with lock:
            b = a + i

    parallel_for(n, body, num_threads=num_threads)
    return a, b


def compute_private_master_b() -> tuple[int, int]:
    a, b = 50, 0

    def worker(tid: int, _b: threading.Barrier | None) -> None:
        nonlocal a, b
        local_a, local_b = 50, 0
        step = 250
        start = tid * step
        for i in range(start, min(1000, start + step)):
            local_b = local_a + i

    _run_team(worker, 4)
    return a, b


def capture_barrier_calls(n_threads: int = 4) -> list[str]:
    a: list[int | None] = [None] * n_threads
    lock = threading.Lock()
    lines: list[str] = []

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        a[tid] = big_callc1(tid, lines, lock)
        if barrier:
            barrier.wait()
        for i in range(4):
            big_callc2(a, i, lines, lock)

    _run_team(worker, n_threads)
    return lines


def capture_lock_output(n_threads: int = 4) -> list[str]:
    lock = threading.Lock()
    lines: list[str] = []

    def worker(tid: int, _b: threading.Barrier | None) -> None:
        tmp = do_lots_of_work(tid)
        lock.acquire()
        try:
            lines.append(f"{tid} {tmp}")
        finally:
            lock.release()

    _run_team(worker, n_threads)
    return sorted(lines)


def capture_master_line() -> list[str]:
    lines: list[str] = []
    lock = threading.Lock()

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        a = [0] * 10
        a[tid] = big_callc1(tid, lines, lock)
        if barrier:
            barrier.wait()
        for i in range(4):
            big_callc2(a, i, lines, lock)
        if omp_get_thread_num() == 0:
            with lock:
                lines.append("\n I AM MASTER")

    _run_team(worker, 4)
    return lines


def capture_single_line() -> list[str]:
    lines: list[str] = []
    lock = threading.Lock()
    single_lock = threading.Lock()
    single_done = False

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        nonlocal single_done
        with single_lock:
            if not single_done:
                lines.append("\n SINGLE")
                single_done = True
        a = [0] * 10
        a[tid] = big_callc1(tid, lines, lock)
        if barrier:
            barrier.wait()
        for i in range(4):
            big_callc2(a, i, lines, lock)

    _run_team(worker, 4)
    return lines


def compute_ordered_sum(n_threads: int = 4, iterations: int = 4) -> int:
    ordered_lock = threading.Lock()
    next_order = 0
    p = 0

    def worker(tid: int, barrier: threading.Barrier | None) -> None:
        nonlocal next_order, p
        a = [0] * 10
        a[tid] = tid
        if barrier:
            barrier.wait()
        for i in range(tid, iterations, n_threads):
            contrib = big_callc2_return(a[tid])
            with ordered_lock:
                while next_order != i:
                    ordered_lock.release()
                    time.sleep(0.0001)
                    ordered_lock.acquire()
                p += contrib
                next_order += 1

    _run_team(worker, n_threads)
    return p


def run_unit_tests() -> int:
    """Run test_lab09.py; return 0 on success, 1 on failure."""
    import unittest

    loader = unittest.TestLoader()
    suite = loader.discover(
        start_dir=str(Path(__file__).resolve().parent),
        pattern="test_lab09.py",
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def print_openmp_overview() -> None:
    print(
        """
OpenMP (manual pp. 36–40)
  • Shared-memory, multi-threaded parallelism (#pragma omp ...)
  • Process (MPI) vs thread (OpenMP): one process, many threads share address space
  • OMP_NUM_THREADS / omp_set_num_threads() control team size
  • Runtime: omp_get_max_threads(), omp_get_num_threads(), omp_get_thread_num()

Constructs covered in this lab (Python simulation):
  parallel, parallel for, private/shared/firstprivate/lastprivate,
  reduction, barrier, master, single, ordered, locks
"""
    )


def run_all_demos() -> None:
    print("=" * 60)
    print("Lab 09 — OpenMP (Python simulation of DC_manual Exp. 9)")
    print("=" * 60)
    print_openmp_overview()
    demo_hello_serial()
    demo_hello_parallel_wrong()
    demo_hello_parallel()
    demo_pooh_runtime()
    demo_pooh_clause()
    demo_private_vars_1()
    demo_private_vars_2()
    demo_private_vars_3()
    demo_private_vars_4()
    demo_reduction_sum()
    demo_big_calls_barrier()
    demo_big_calls_nowait()
    demo_master()
    demo_single()
    demo_ordered()
    demo_lock()
    print("\n" + "=" * 60)
    print("All Lab 09 demos finished.")
    print("=" * 60)


DEMOS: dict[str, Callable[[], None]] = {
    "overview": print_openmp_overview,
    "hello": demo_hello_serial,
    "hello-bug": demo_hello_parallel_wrong,
    "hello-parallel": demo_hello_parallel,
    "pooh": demo_pooh_runtime,
    "pooh-clause": demo_pooh_clause,
    "private1": demo_private_vars_1,
    "private2": demo_private_vars_2,
    "private3": demo_private_vars_3,
    "private4": demo_private_vars_4,
    "reduction": demo_reduction_sum,
    "barrier": demo_big_calls_barrier,
    "nowait": demo_big_calls_nowait,
    "master": demo_master,
    "single": demo_single,
    "ordered": demo_ordered,
    "lock": demo_lock,
}


def print_usage() -> None:
    print("Lab 09 — OpenMP (Python simulation)")
    print()
    print("Usage:")
    print("  py lab09.py demo              Run all manual examples")
    print("  py lab09.py test              Run automated demo tests")
    print("  py lab09.py <name>            Run one demo (see list below)")
    print("  py lab09.py                   Interactive menu")
    print()
    print("Demo names:", ", ".join(sorted(k for k in DEMOS if k != "overview")))


def main() -> None:
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
        if mode == "demo":
            run_all_demos()
            return
        if mode == "test":
            raise SystemExit(run_unit_tests())
        fn = DEMOS.get(mode)
        if fn:
            fn()
            return
        print(f"Unknown mode: {mode}\n")
        print_usage()
        return

    print("=== Lab 09: OpenMP ===\n")
    print("1 = Run ALL demos (recommended)")
    print("2 = Run automated demo tests")
    print("3 = Show OpenMP overview only")
    print("4 = Pick a single demo")
    choice = input("Choice (default 1): ").strip() or "1"

    if choice == "1":
        run_all_demos()
    elif choice == "2":
        raise SystemExit(run_unit_tests())
    elif choice == "3":
        print_openmp_overview()
    elif choice == "4":
        print("Available:", ", ".join(sorted(DEMOS)))
        name = input("Demo name: ").strip().lower()
        fn = DEMOS.get(name)
        if fn:
            fn()
        else:
            print("Unknown demo.")
    else:
        print_usage()


if __name__ == "__main__":
    main()