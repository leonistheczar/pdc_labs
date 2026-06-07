# Lab RMI: Python equivalent of Java MultiplyIntf / MultiplyServer / MultiplyClient
from __future__ import annotations

import json
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

DEFAULT_HOST = "127.0.0.1"
REGISTRY_PORT = 1099
OBJECT_PORT = 9100
SERVICE_NAME = "MultiplyServer"
REMOTE_INTERFACE = "MultiplyIntf"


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


def _registry_request(payload: dict[str, Any], port: int = REGISTRY_PORT) -> dict[str, Any]:
    with socket.create_connection((DEFAULT_HOST, port), timeout=3) as conn:
        _send(conn, payload)
        return _recv(conn)


def _accept_loop(host: str, port: int, handler: Callable[[socket.socket], None]) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind((host, port))
    except OSError as exc:
        print(f"Port {port} in use ({exc}).")
        return
    sock.listen(8)
    try:
        while True:
            conn, _ = sock.accept()
            threading.Thread(target=handler, args=(conn,), daemon=True).start()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        sock.close()


# --- Remote object (MultiplyIntf / MultiplyServer) ---------------------------

class MultiplyImpl:
    def multiply(self, a: float, b: float) -> float:
        return a * b


# --- Registry (java.rmi.registry on port 1099) -------------------------------

class RMIRegistry:
    def __init__(self, host: str = DEFAULT_HOST, port: int = REGISTRY_PORT) -> None:
        self.host = host
        self.port = port
        self._bindings: dict[str, dict[str, Any]] = {}

    def bind(self, name: str, host: str, port: int, interface: str = REMOTE_INTERFACE) -> dict:
        self._bindings[name] = {"host": host, "port": port, "interface": interface}
        print(f"[registry] rebind //{self.host}/{name} -> {host}:{port}")
        return _ok({"name": name})

    def lookup(self, name: str) -> dict:
        entry = self._bindings.get(name)
        if not entry:
            return _err(f"NotBound: //{self.host}/{name}")
        print(f"[registry] lookup //{self.host}/{name} -> {entry['host']}:{entry['port']}")
        return _ok(entry)

    def _handle(self, conn: socket.socket) -> None:
        try:
            req = _recv(conn)
            if req.get("op") == "bind":
                resp = self.bind(req["name"], req["host"], int(req["port"]), req.get("interface", REMOTE_INTERFACE))
            elif req.get("op") == "lookup":
                resp = self.lookup(req["name"])
            else:
                resp = _err(f"Unknown op: {req.get('op')}")
            _send(conn, resp)
        except Exception as exc:
            _send(conn, _err(str(exc)))
        finally:
            conn.close()

    def serve(self) -> None:
        print(f"RMI registry on {self.host}:{self.port}")
        _accept_loop(self.host, self.port, self._handle)


def registry_bind(name: str, host: str, port: int, registry_port: int = REGISTRY_PORT) -> None:
    resp = _registry_request(
        {"op": "bind", "name": name, "host": host, "port": port, "interface": REMOTE_INTERFACE},
        registry_port,
    )
    if resp.get("status") != "OK":
        raise RuntimeError(resp.get("message", "bind failed"))


def registry_lookup(name: str, registry_port: int = REGISTRY_PORT) -> dict[str, Any]:
    resp = _registry_request({"op": "lookup", "name": name}, registry_port)
    if resp.get("status") != "OK":
        raise RuntimeError(resp.get("message", "lookup failed"))
    return resp["result"]


# --- Server ------------------------------------------------------------------

class MultiplyServer:
    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = OBJECT_PORT,
        registry_port: int = REGISTRY_PORT,
        servant: MultiplyImpl | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.registry_port = registry_port
        self.servant = servant or MultiplyImpl()

    def _dispatch(self, req: dict[str, Any]) -> dict[str, Any]:
        if req.get("interface") != REMOTE_INTERFACE or req.get("method") != "multiply":
            return _err("Unknown remote method")
        args = req.get("args", [])
        if len(args) != 2:
            return _err("multiply expects two numbers")
        try:
            result = self.servant.multiply(float(args[0]), float(args[1]))
        except (TypeError, ValueError):
            return _err("multiply arguments must be numeric")
        return _ok(result)

    def _handle(self, conn: socket.socket) -> None:
        try:
            _send(conn, self._dispatch(_recv(conn)))
        except Exception as exc:
            _send(conn, _err(str(exc)))
        finally:
            conn.close()

    def serve(self, *, embed_registry: bool = True) -> None:
        print("RMI server started")
        if embed_registry:
            threading.Thread(target=RMIRegistry(port=self.registry_port).serve, daemon=True).start()
            time.sleep(0.2)
        registry_bind(SERVICE_NAME, self.host, self.port, self.registry_port)
        print(f"Bound as //localhost/{SERVICE_NAME} — waiting for calls...")
        _accept_loop(self.host, self.port, self._handle)


# --- Client (lookup + remote multiply) ---------------------------------------

class MultiplyClient:
    def __init__(self, registry_port: int = REGISTRY_PORT) -> None:
        self.registry_port = registry_port

    def run(self, a: float, b: float) -> float:
        entry = registry_lookup(SERVICE_NAME, self.registry_port)
        with socket.create_connection((entry["host"], int(entry["port"])), timeout=5) as conn:
            _send(conn, {"interface": REMOTE_INTERFACE, "method": "multiply", "args": [a, b]})
            resp = _recv(conn)
        if resp.get("status") != "OK":
            raise RuntimeError(resp.get("message", "remote call failed"))
        return float(resp["result"])


# --- Demos / CLI -------------------------------------------------------------

DEMO_TESTS: list[tuple[str, float, float, float]] = [
    ("Test 1 - integers", 7, 8, 56),
    ("Test 2 - decimals", 12.5, 4, 50),
    ("Test 3 - negative", -6, 9, -54),
    ("Test 4 - zero", 99, 0, 0),
]


def run_remote_demo_tests() -> int:
    client = MultiplyClient()
    failed = 0
    print("Python RMI demo tests\n")
    for title, a, b, expected in DEMO_TESTS:
        try:
            result = client.run(a, b)
            ok = result == expected
            print(f"{'OK' if ok else 'FAIL'}  {title}: {a} x {b} = {result} (expected {expected})")
            failed += not ok
        except Exception as exc:
            print(f"FAIL  {title}: {exc}")
            failed += 1
    return 1 if failed else 0


def run_demo() -> None:
    threading.Thread(target=MultiplyServer().serve, daemon=True).start()
    time.sleep(0.4)
    raise SystemExit(run_remote_demo_tests())


def run_unit_tests() -> int:
    import unittest

    suite = unittest.TestLoader().discover(str(Path(__file__).resolve().parent), "test_lab_rmi.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def main() -> None:
    if len(sys.argv) < 2:
        run_demo()
        return

    mode = sys.argv[1].lower()
    if mode == "server":
        MultiplyServer().serve()
    elif mode == "client":
        a, b = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) >= 4 else (12.5, 4.0)
        if len(sys.argv) < 4:
            print("Usage: py lab_rmi.py client <num1> <num2>")
        try:
            print(f"{a} x {b} = {MultiplyClient().run(a, b)}")
        except (ConnectionRefusedError, RuntimeError) as exc:
            print(f"Error: {exc}\nStart server: py lab_rmi.py server")
            raise SystemExit(1) from exc
    elif mode == "test-client":
        raise SystemExit(run_remote_demo_tests())
    elif mode == "demo":
        run_demo()
    elif mode == "test":
        raise SystemExit(run_unit_tests())
    else:
        print("Usage: py lab_rmi.py [server | client A B | test-client | demo | test]")


if __name__ == "__main__":
    main()
