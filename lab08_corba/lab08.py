# Lab 08: CORBA — IDL, naming service, ORB, servant, client/server (Python)
from __future__ import annotations

import json
import re
import socket
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

IDL_PATH = Path(__file__).resolve().parent / "example.idl"
SERVER_NAME = "MyServerName"
INTERFACE_NAME = "ExampleInterface"
OPERATION_SEND_MESSAGE = "send_message"
DEFAULT_HOST = "127.0.0.1"
NAMING_PORT = 2809
DEFAULT_OBJECT_PORT = 8811


@dataclass(frozen=True)
class IdlInterface:
    name: str
    operations: tuple[str, ...]


def load_idl(path: Path = IDL_PATH) -> IdlInterface:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"interface\s+(\w+)\s*\{([^}]*)\}", text, re.DOTALL | re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not parse IDL in {path}")
    ops = tuple(m.group(1) for m in re.finditer(r"(\w+)\s*\([^)]*\)\s*;", match.group(2)))
    if OPERATION_SEND_MESSAGE not in ops:
        raise ValueError(f"IDL must define {OPERATION_SEND_MESSAGE}")
    return IdlInterface(name=match.group(1), operations=ops)


def _ok(result: Any) -> dict[str, Any]:
    return {"status": "OK", "result": result}


def _err(message: str) -> dict[str, Any]:
    return {"status": "ERROR", "message": message}


def _send(conn: socket.socket, payload: dict[str, Any]) -> None:
    conn.sendall((json.dumps(payload) + "\n").encode())


def _recv(conn: socket.socket) -> dict[str, Any]:
    buf = b""
    while b"\n" not in buf:
        chunk = conn.recv(4096)
        if not chunk:
            break
        buf += chunk
    return json.loads(buf.split(b"\n", 1)[0])


def _naming_request(payload: dict[str, Any], port: int = NAMING_PORT) -> dict[str, Any]:
    with socket.create_connection((DEFAULT_HOST, port), timeout=5) as conn:
        _send(conn, payload)
        return _recv(conn)


def _accept_loop(host: str, port: int, handler: Callable[[socket.socket], None]) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))
    sock.listen(8)
    try:
        while True:
            conn, _ = sock.accept()
            threading.Thread(target=handler, args=(conn,), daemon=True).start()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        sock.close()


# --- Naming service (omniNames) ----------------------------------------------

class NamingService:
    def __init__(self, host: str = DEFAULT_HOST, port: int = NAMING_PORT) -> None:
        self.host = host
        self.port = port
        self._registry: dict[str, dict[str, Any]] = {}

    def rebind(self, name: str, host: str, port: int, interface: str) -> dict[str, Any]:
        self._registry[name] = {"host": host, "port": port, "interface": interface}
        print(f"[omniNames] rebind: {name} -> {host}:{port}")
        return _ok({"name": name})

    def resolve(self, name: str) -> dict[str, Any]:
        entry = self._registry.get(name)
        if not entry:
            return _err(f"NotFound: {name}")
        print(f"[omniNames] resolve: {name} -> {entry['host']}:{entry['port']}")
        return _ok(entry)

    def _handle(self, conn: socket.socket) -> None:
        try:
            req = _recv(conn)
            if req.get("op") == "rebind":
                resp = self.rebind(req["name"], req["host"], int(req["port"]), req.get("interface", INTERFACE_NAME))
            elif req.get("op") == "resolve":
                resp = self.resolve(req["name"])
            else:
                resp = _err(f"Unknown op: {req.get('op')}")
            _send(conn, resp)
        except Exception as exc:
            _send(conn, _err(str(exc)))
        finally:
            conn.close()

    def serve(self) -> None:
        print(f"Naming service on {self.host}:{self.port} (NameService=corbaname::{self.host}:{self.port})")
        _accept_loop(self.host, self.port, self._handle)


def naming_rebind(
    name: str, host: str, port: int, interface: str, naming_port: int = NAMING_PORT
) -> None:
    resp = _naming_request(
        {"op": "rebind", "name": name, "host": host, "port": port, "interface": interface},
        naming_port,
    )
    if resp.get("status") != "OK":
        raise RuntimeError(resp.get("message", "rebind failed"))


def naming_resolve(name: str, naming_port: int = NAMING_PORT) -> dict[str, Any]:
    resp = _naming_request({"op": "resolve", "name": name}, naming_port)
    if resp.get("status") != "OK":
        raise RuntimeError(resp.get("message", f"resolve failed for {name}"))
    return resp["result"]


# --- Servant -----------------------------------------------------------------

class ExampleInterface_impl:
    def send_message(self, message: str) -> str:
        print(f"Python CORBA server: {message}")
        return "Message from Python CORBA server"


# --- ORB ---------------------------------------------------------------------

class ORB:
    def __init__(self) -> None:
        self.idl = load_idl()
        print(f"[ORB] {self.idl.name}: {', '.join(self.idl.operations)}")

    def resolve_initial_references(self, name: str) -> str:
        if name == "RootPOA":
            return "RootPOA"
        if name == "NameService":
            return f"corbaname::{DEFAULT_HOST}:{NAMING_PORT}"
        raise KeyError(name)


# --- Server ------------------------------------------------------------------

class CorbaObjectServer:
    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_OBJECT_PORT,
        naming_port: int = NAMING_PORT,
    ) -> None:
        self.host = host
        self.port = port
        self.naming_port = naming_port
        self.servant = ExampleInterface_impl()

    def _dispatch(self, req: dict[str, Any]) -> dict[str, Any]:
        if req.get("interface") != INTERFACE_NAME or req.get("operation") != OPERATION_SEND_MESSAGE:
            return _err("Unknown CORBA operation")
        args = req.get("args", [])
        if len(args) != 1:
            return _err("send_message expects one string argument")
        return _ok(self.servant.send_message(str(args[0])))

    def _handle(self, conn: socket.socket) -> None:
        try:
            _send(conn, self._dispatch(_recv(conn)))
        except Exception as exc:
            _send(conn, _err(str(exc)))
        finally:
            conn.close()

    def serve(self) -> None:
        ORB().resolve_initial_references("RootPOA")
        naming_rebind(SERVER_NAME, self.host, self.port, INTERFACE_NAME, self.naming_port)
        print(f"CORBA server '{SERVER_NAME}' on {self.host}:{self.port}")
        _accept_loop(self.host, self.port, self._handle)


# --- Client ------------------------------------------------------------------

class CorbaClient:
    def __init__(self, naming_port: int = NAMING_PORT) -> None:
        self.naming_port = naming_port

    def run(self, message: str = "Message from Python CORBA client") -> str:
        ORB().resolve_initial_references("NameService")
        entry = naming_resolve(SERVER_NAME, self.naming_port)
        with socket.create_connection((entry["host"], int(entry["port"])), timeout=5) as conn:
            _send(
                conn,
                {"interface": INTERFACE_NAME, "operation": OPERATION_SEND_MESSAGE, "args": [message]},
            )
            resp = _recv(conn)
        if resp.get("status") != "OK":
            raise RuntimeError(resp.get("message", "CORBA call failed"))
        reply = str(resp["result"])
        print(f"> Response from Server: {reply}")
        return reply


# --- CLI ---------------------------------------------------------------------

def run_demo() -> None:
    threading.Thread(target=NamingService().serve, daemon=True).start()
    time.sleep(0.25)
    threading.Thread(target=CorbaObjectServer().serve, daemon=True).start()
    time.sleep(0.25)
    print("=== CORBA Demo ===\n")
    CorbaClient().run()
    print("\nDemo complete.")


def main() -> None:
    load_idl()

    if len(sys.argv) < 2:
        run_demo()
        return

    mode = sys.argv[1].lower()
    if mode == "naming":
        NamingService().serve()
    elif mode == "server":
        CorbaObjectServer().serve()
    elif mode == "client":
        msg = input("Message (Enter = default): ").strip() or "Message from Python CORBA client"
        try:
            CorbaClient().run(msg)
        except (ConnectionRefusedError, RuntimeError) as exc:
            print(f"Error: {exc}\nStart: py lab08.py naming  then  py lab08.py server")
            raise SystemExit(1) from exc
    elif mode == "demo":
        run_demo()
    else:
        print("Usage: py lab08.py [naming | server | client | demo]")


if __name__ == "__main__":
    main()
