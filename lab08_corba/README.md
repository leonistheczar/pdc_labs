# Lab 08 — CORBA (Python)

**Manual:** `DC_manual.pdf` — Experiment 8 (pages 17–35)  
**AIM:** Implement the CORBA mechanism (IDL, ORB, naming, remote `send_message`) in **Python**.

Original manual used C++ + Java + omniORB. This folder implements the **same objectives** in pure Python (stdlib only), similar to `lab06.py` RPC style.

## Lab objectives mapped to Python

| Manual concept | Python module / class |
|----------------|------------------------|
| **IDL** `example.idl` | `load_idl()` — contract for interface & operations |
| **omniNames** | `NamingService` on port **2809** |
| **ORB** | `ORB` — `ORB_init`, resolve `NameService` / `RootPOA` |
| **Servant** `MyExampleInterface_impl` | `ExampleInterface_impl.send_message()` |
| **Server** `server.cpp` | `CorbaObjectServer` — bind `MyServerName`, accept calls |
| **Client stub** | `ExampleInterface_stub` — resolve name, invoke remote op |
| **Client** `client.cpp` | `CorbaClient` |

## IDL (unchanged contract)

```idl
interface ExampleInterface
{
    string send_message(in string message);
};
```

## Requirements

- **Python 3.10+** (Windows: https://www.python.org/downloads/ )
- No pip packages required

## Run (3 terminals — like manual)

```powershell
cd lab08_corba

py lab08.py naming
py lab08.py server
py lab08.py client
```

Or one-shot demo:

```powershell
py lab08.py demo
```

Windows batch helpers: `demo.bat`, `run_naming.bat`, `run_server.bat`, `run_client.bat`

## Expected output

**Server terminal:**

```
[omniNames] rebind: MyServerName -> 127.0.0.1:8811 (ExampleInterface)
Python CORBA server: Message from Python CORBA client
```

**Client terminal:**

```
Python CORBA client is running ...
> Response from Server: Message from Python CORBA server
```

## Architecture

```mermaid
sequenceDiagram
    participant C as client.py
    participant N as naming :2809
    participant S as server :8811
    C->>N: resolve MyServerName
    N-->>C: host:port
    C->>S: send_message(...)
    S-->>C: reply string
```

## Project layout

```
lab08_corba/
  example.idl    # IDL contract (source of truth)
  lab08.py       # naming, ORB, servant, server, client, demo
  README.md
  *.bat          # Windows launchers
```

## Viva / report

1. **IDL** is language-neutral; Python servant implements the IDL operations.
2. **Stub** on the client marshals the request; **servant** on the server executes it.
3. **Naming** decouples object location from the client (logical name `MyServerName`).
4. **ORB** coordinates bind/resolve and object endpoint communication.
5. Python version teaches the same distributed object model without installing omniORB/g++/JDK.

## Relation to other labs

| Lab | Mechanism |
|-----|-----------|
| Lab 06 | RPC (Python) |
| Lab 07 | Java RMI (`lab_rmi/`) |
| Lab 08 | CORBA concepts (Python) |

Optional: For **real** omniORBpy on Linux/WSL, use `omniidl -bpython example.idl` and replace stubs with generated code; this Python lab mirrors that flow for coursework on Windows.
