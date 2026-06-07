# Lab RMI — Remote Method Invocation (Java + Python)

**Manual:** `DC_manual.pdf` — Experiment 7 (Java RMI)  
**AIM:** Implement a remote `multiply(double, double)` service using Java RMI. This folder keeps the **original Java** code and adds an equivalent **Python** version.

## Java (original — unchanged)

| File | Role |
|------|------|
| `MultiplyIntf.java` | Remote interface |
| `MultiplyServer.java` | Registry on **1099**, bind `MultiplyServer`, serve `multiply` |
| `MultiplyClient.java` | `Naming.lookup`, remote call |

```powershell
compile.bat
run_server.bat          REM terminal 1
run_client.bat 7 8      REM terminal 2
```

Or guided demo: `demo.bat` → start Java server → `run_demo_tests.bat`

## Python (same experiment)

| Manual concept | Python |
|----------------|--------|
| `Remote` interface | `MultiplyIntf` (ABC) |
| `MultiplyServer` | `MultiplyServer` + `MultiplyImpl` |
| `Naming.rebind` / `lookup` | `RMIRegistry` on port **1099** |
| Remote stub call | `MultiplyStub.multiply` over TCP + JSON |
| `MultiplyClient` | `MultiplyClient` |

### Requirements

- **Python 3.10+**
- Stdlib only (`socket`, `json`, `threading`)

### Run Python (2 terminals — mirrors Java)

```powershell
cd lab_rmi

py lab_rmi.py server       REM terminal 1 — registry + server
py lab_rmi.py client 7 8   REM terminal 2
```

Same four checks as `run_demo_tests.bat`:

```powershell
py lab_rmi.py test-client
```

One-shot (registry + server + all tests):

```powershell
py lab_rmi.py demo
```

Unit tests (no manual server):

```powershell
py lab_rmi.py test
```

### Windows batch helpers (Python)

| Script | Action |
|--------|--------|
| `run_python_server.bat` | `py lab_rmi.py server` |
| `run_python_client.bat` | `py lab_rmi.py client` (+ optional args) |
| `run_python_demo_tests.bat` | `py lab_rmi.py test-client` |
| `demo_python.bat` | Instructions + demo tests |

## Expected client output

```
7.0 x 8.0 = 56.0
12.5 x 4.0 = 50.0
```

## Notes

- Java and Python both use registry port **1099**; run **only one** stack at a time on the same machine.
- Python RMI uses JSON line protocol instead of Java serialization; behaviour matches the lab (lookup → remote multiply).
