# Lab 10 — MPI (Python)

**Manual:** `DC_manual.pdf` — Experiment 10  
**AIM:** Experiment with the Message Passing Interface (MPI). The manual uses C + `mpicc` / `mpiexec`; this folder implements the same exercises in **Python**.

**Lab 09 vs Lab 10:** Lab 09 (OpenMP) uses **threads** in one process (`threading` / `ThreadPoolExecutor`). Lab 10 (MPI) uses **`multiprocessing.Process`** — one OS process per rank, with message queues between processes (like real MPI distributed memory).

## Manual exercises → Python demos

| Exercise | MPI functions | Demo command |
|----------|---------------|--------------|
| Hello in rank order | `MPI_Barrier`, ordered print | `py lab10.py hello-order` |
| `sumarray_mpi` with collectives | `MPI_Scatter`, `MPI_Reduce` | `py lab10.py sumarray` |
| Primes (master / slaves) | `MPI_Send`, `MPI_Recv`, `MPI_ANY_SOURCE` | `py lab10.py primes` |
| Token ring | `MPI_Send`, `MPI_Recv` | `py lab10.py token` |

### Prime protocol (manual)

**Master (rank 0)** loops while assigning integers `2 .. maximum`:

1. `MPI_Recv` from `MPI_ANY_SOURCE`
2. Message `0` → worker starting; `+n` → prime; `-n` → not prime
3. `MPI_Send` next integer to test (or `0` to stop that worker)

**Worker:** send `0` to request work → receive `n` → if `n == 0` exit → else send `+n` or `-n`

## Requirements

- **Python 3.10+**
- Stdlib only (`multiprocessing.Process`, `multiprocessing.Manager`)

## Run

```powershell
cd lab10_mpi
py lab10.py demo
```

Single demo:

```powershell
py lab10.py hello-order
py lab10.py sumarray
py lab10.py primes
py lab10.py token
```

Tests:

```powershell
py lab10.py test
```

Windows: double-click `demo.bat` (tests, then all demos).

## C / real MPI (manual on Linux)

On a cluster or WSL with Open MPI installed, use the listings in `DC_manual.pdf` with:

```bash
mpicc -o hello hello.c
mpiexec -n 4 ./hello
```

This Python lab teaches the **same algorithms** without installing MPI on Windows.
