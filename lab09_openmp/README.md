# Lab 09 — OpenMP (Python)

**Manual:** `DC_manual.pdf` — Experiment 9 (pages 36–68)  
**AIM:** Experiment with the OpenMP API for multi-platform shared-memory and multiprocessing programming (manual uses C; this folder simulates the same concepts in Python).

## Manual → Python mapping

| OpenMP concept (manual) | Python equivalent |
|-------------------------|-------------------|
| `#include <omp.h>` | `OpenMP` class + `omp_*` functions |
| `omp_set_num_threads(n)` | `omp_set_num_threads(n)` |
| `omp_get_thread_num()` | `omp_get_thread_num()` |
| `#pragma omp parallel` | `parallel(...)` |
| `#pragma omp parallel for` | `parallel_for(...)` |
| `private` / `shared` / `firstprivate` / `lastprivate` | Demos `private1` … `private4` |
| `reduction(+:sum)` | `parallel_for_reduction(...)` |
| `#pragma omp barrier` | `threading.Barrier` |
| `#pragma omp master` | Demo `master` (thread 0 only) |
| `#pragma omp single` | Demo `single` |
| `#pragma omp ordered` | Demo `ordered` |
| `omp_set_lock` / `omp_unset_lock` | `threading.Lock` in demo `lock` |

## Requirements

- **Python 3.10+**
- Stdlib only (`threading`, `concurrent.futures`)

## Run

```powershell
cd lab09_openmp
py lab09.py demo
```

Or from `labs/`:

```powershell
py lab09.py demo
```

Single demos:

```powershell
py lab09.py hello-parallel
py lab09.py reduction
py lab09.py private3
```

Windows: double-click `demo.bat` (runs **tests first**, then all demos).

## Automated demo tests

```powershell
py lab09.py test
# or
py test_lab09.py
# or
run_demo_tests.bat
```

| Test | What it checks |
|------|----------------|
| Runtime | `omp_set_num_threads`, team size, unique thread IDs |
| Hello parallel | All thread ids 0..3 in output |
| Private vars | Shared `b=1049`, private `b=0`, lastprivate formula |
| Reduction | Sum 0..999 = 499500 |
| Barrier | All `call1` finish before any `call2` |
| Master / Single | Exactly one master / single line |
| Ordered | Reduction p = 0+1+2+3 = 6 |
| Locks | Output `0 0`, `1 10`, `2 20`, `3 30` |

## Sections covered (manual order)

1. Serial / parallel hello world (pp. 55–56)  
2. `pooh` + thread count (p. 57)  
3. Private variable examples 1–4 (pp. 41–44)  
4. Reduction sum (p. 49)  
5. Work-sharing + barrier + `nowait` (pp. 59–62)  
6. `master`, `single`, `ordered` (pp. 64–67)  
7. Locks (p. 68)

## Note for lab report

The college manual targets **C + gcc -fopenmp**. This Python lab teaches the **same scheduling, scoping, and synchronization ideas** using threads. For the actual compiler lab on Linux, compile the C listings from the PDF with `-fopenmp`.
