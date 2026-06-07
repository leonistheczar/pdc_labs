# Lab 10: MPI — message-passing parallelism (Python multiprocessing)
from __future__ import annotations
import multiprocessing as mp
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MPI_ANY_SOURCE = -1
MPI_SUM = "sum"
@dataclass
class MPIStatus:
    source: int
    tag: int = 0
class MPIComm:
    def __init__(self, rank: int, shared: dict[str, Any]) -> None:
        self.rank = rank
        self._s = shared

    def Get_rank(self) -> int:
        return self.rank

    def Get_size(self) -> int:
        return self._s["size"]

    def Barrier(self) -> None:
        self._s["barrier"].wait()

    def Send(self, buf: Any, dest: int, tag: int = 0) -> None:
        self._s["inboxes"][dest].put((self.rank, tag, buf))

    def Recv(self, buf: list[Any], source: int = MPI_ANY_SOURCE, tag: int = 0) -> MPIStatus:
        inbox = self._s["inboxes"][self.rank]
        while True:
            src, t, value = inbox.get()
            if t != tag or (source != MPI_ANY_SOURCE and src != source):
                inbox.put((src, t, value))
                continue
            buf[0] = value
            return MPIStatus(source=src, tag=t)

    def Scatter(self, sendbuf: list[Any] | None, sendcount: int, recvbuf: list[Any], root: int = 0) -> None:
        rank, size = self.rank, self.Get_size()
        if rank == root:
            assert sendbuf is not None
            for r in range(size):
                chunk = sendbuf[r * sendcount : (r + 1) * sendcount]
                if r == rank:
                    recvbuf[:] = chunk
                else:
                    self._s["inboxes"][r].put((root, 0, chunk))
        else:
            while True:
                src, t, chunk = self._s["inboxes"][rank].get()
                if src == root and t == 0:
                    recvbuf[:] = chunk
                    break
                self._s["inboxes"][rank].put((src, t, chunk))
        self.Barrier()

    def Reduce(self, sendbuf: Any, recvbuf: list[Any] | None, op: str = MPI_SUM, root: int = 0) -> None:
        self._s["reduce_slot"][self.rank] = sendbuf
        self.Barrier()
        if self.rank == root and recvbuf is not None:
            recvbuf[0] = sum(self._s["reduce_slot"])
        self.Barrier()


def _make_shared(program: str, size: int, **kwargs: Any) -> dict[str, Any]:
    mgr = mp.Manager()
    return {
        "program": program,
        "size": size,
        "kwargs": kwargs,
        "inboxes": [mgr.Queue() for _ in range(size)],
        "barrier": mgr.Barrier(size),
        "reduce_slot": mgr.list([0] * size),
        "result": mgr.list(),
    }


def _mpi_process_main(rank: int, shared: dict[str, Any]) -> None:
    comm = MPIComm(rank, shared)
    prog = shared["program"]
    if prog == "hello":
        print(f"[pid {mp.current_process().pid}] Hello from rank {comm.Get_rank()} of {comm.Get_size()}", flush=True)
    elif prog == "hello-order":
        for r in range(comm.Get_size()):
            comm.Barrier()
            if comm.Get_rank() == r:
                print(f"[pid {mp.current_process().pid}] Hello from rank {r} of {comm.Get_size()}", flush=True)
    elif prog == "sumarray":
        _proc_sumarray(comm)
    elif prog == "primes":
        _proc_primes(comm, int(shared["kwargs"]["maximum"]))
    elif prog == "token":
        _proc_token(comm)
    else:
        raise ValueError(f"unknown program: {prog}")


def _launch(program: str, num_procs: int, **kwargs: Any) -> dict[str, Any]:
    size = max(1, num_procs)
    shared = _make_shared(program, size, **kwargs)
    procs = [mp.Process(target=_mpi_process_main, args=(r, shared), name=f"rank-{r}") for r in range(size)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
        if p.exitcode != 0:
            raise RuntimeError(f"{p.name} exited with code {p.exitcode}")
    return shared


def run_mpi_program(program: str, num_procs: int = 4, **kwargs: Any) -> None:
    _launch(program, num_procs, **kwargs)


# --- Exercises ---------------------------------------------------------------

def _proc_sumarray(comm: MPIComm) -> None:
    rank, size = comm.Get_rank(), comm.Get_size()
    n, local_n = 40, 40 // comm.Get_size()
    full: list[float] | None = None
    if rank == 0:
        full = [float(i + 1) for i in range(n)]
        print(f"[rank 0] array sum={sum(full):g}")
    local = [0.0] * local_n
    comm.Scatter(full, local_n, local, root=0)
    local_sum = sum(local)
    print(f"[rank {rank}] chunk={local} sum={local_sum:g}")
    gsum = [0.0]
    comm.Reduce(local_sum, gsum, MPI_SUM, root=0)
    if rank == 0:
        print(f"MPI_Reduce global={gsum[0]:g}  expected={n * (n + 1) / 2:g}")


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def _proc_primes(comm: MPIComm, maximum: int) -> None:
    rank, tag = comm.Get_rank(), 0
    if rank == 0:
        primes: list[int] = []
        next_num = 2
        terminated: set[int] = set()
        while len(terminated) < comm.Get_size() - 1:
            buf = [0]
            st = comm.Recv(buf, MPI_ANY_SOURCE, tag)
            msg, src = int(buf[0]), st.source
            if msg > 0:
                primes.append(msg)
            if next_num <= maximum:
                comm.Send(next_num, src, tag)
                next_num += 1
            elif src not in terminated:
                comm.Send(0, src, tag)
                terminated.add(src)
        comm._s["result"].extend(sorted(primes))
    else:
        comm.Send(0, 0, tag)
        while True:
            buf = [0]
            comm.Recv(buf, 0, tag)
            n = int(buf[0])
            if n == 0:
                break
            comm.Send(n if is_prime(n) else -n, 0, tag)


def find_primes_mpi(maximum: int, num_procs: int = 4) -> list[int]:
    shared = _launch("primes", max(2, num_procs), maximum=maximum)
    return list(shared["result"])


def _proc_token(comm: MPIComm) -> None:
    rank, size, tag = comm.Get_rank(), comm.Get_size(), 0
    token = [0]
    if rank == 0:
        comm.Send(0, 1, tag)
        comm.Recv(token, size - 1, tag)
        print(f"Rank 0: token returned = {token[0]}")
        comm._s["result"].append(int(token[0]))
    else:
        comm.Recv(token, rank - 1, tag)
        token[0] += 1
        print(f"Rank {rank}: token = {token[0]}")
        comm.Send(token[0], (rank + 1) % size, tag)


def compute_sumarray(n: int, num_procs: int) -> tuple[float, float]:
    if n % num_procs != 0:
        raise ValueError("n must be divisible by num_procs")
    chunk = n // num_procs
    total = sum(sum(range(r * chunk + 1, (r + 1) * chunk + 1)) for r in range(num_procs))
    return float(total), float(n * (n + 1) / 2)


def capture_token_value(num_procs: int = 4) -> int:
    shared = _launch("token", max(1, num_procs))
    return int(shared["result"][0]) if shared["result"] else -1


# --- Demos / CLI -------------------------------------------------------------

def demo_hello_unordered(num_procs: int = 4) -> None:
    print("\n--- Hello (unordered) ---")
    run_mpi_program("hello", num_procs)


def demo_hello_rank_order(num_procs: int = 4) -> None:
    print("\n--- Hello (rank order) ---")
    run_mpi_program("hello-order", num_procs)


def demo_sumarray_scatter_reduce(num_procs: int = 4) -> None:
    print("\n--- sumarray: Scatter + Reduce ---")
    run_mpi_program("sumarray", num_procs)


def demo_primes_master_slave(maximum: int = 50, num_procs: int = 4) -> None:
    print(f"\n--- Primes up to {maximum} ---")
    primes = find_primes_mpi(maximum, num_procs)
    print(f"Primes: {primes}  (count={len(primes)})")


def demo_token_ring(num_procs: int = 4) -> None:
    print(f"\n--- Token ring ({num_procs} processes) ---")
    run_mpi_program("token", num_procs)


def run_all_demos() -> None:
    print("Lab 10 — MPI (one Process per rank)\n")
    demo_hello_unordered()
    demo_hello_rank_order()
    demo_sumarray_scatter_reduce()
    demo_primes_master_slave()
    demo_token_ring()
    print("\nAll demos finished.")


DEMOS = {
    "overview": lambda: print("MPI: Send/Recv, Scatter, Reduce, Barrier — one OS process per rank."),
    "hello": demo_hello_unordered,
    "hello-order": demo_hello_rank_order,
    "sumarray": demo_sumarray_scatter_reduce,
    "primes": lambda: demo_primes_master_slave(50, 4),
    "token": demo_token_ring,
}


def run_unit_tests() -> int:
    import unittest

    suite = unittest.TestLoader().discover(str(Path(__file__).resolve().parent), "test_lab10.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def main() -> None:
    if len(sys.argv) < 2:
        run_all_demos()
        return

    mode = sys.argv[1].lower()
    if mode == "demo":
        run_all_demos()
    elif mode == "test":
        raise SystemExit(run_unit_tests())
    elif mode in DEMOS:
        DEMOS[mode]()
    else:
        print("Usage: py lab10.py [demo | test | hello | hello-order | sumarray | primes | token]")


if __name__ == "__main__":
    mp.freeze_support()
    main()
