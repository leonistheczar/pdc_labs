# Lab 06: Remote Procedure Call (RPC) - Multiply two numbers
from __future__ import annotations

import json
import socket
import sys
import threading
from typing import Any

# RPC program constants (from .x definition)
PROGRAM_NAME = "MULTPROG"
PROGRAM_NUMBER = 0x3012225
VERSION_NUMBER = 1
PROC_MULTIPLY = 1

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9000


def rpc_request(proc: int, *args: Any) -> dict:
    return {
        "program": PROGRAM_NUMBER,
        "version": VERSION_NUMBER,
        "procedure": proc,
        "args": list(args),
    }


def rpc_success(result: Any) -> dict:
    return {"status": "OK", "result": result}


def rpc_error(message: str) -> dict:
    return {"status": "ERROR", "message": message}


class MultiplyServer:
    """test_server.c equivalent - registers and serves MULTIPLY."""

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
        self.host = host
        self.port = port
        self._running = False

    def multiply(self, a: int, b: int) -> int:
        return a * b

    def dispatch(self, request: dict) -> dict:
        if request.get("program") != PROGRAM_NUMBER:
            return rpc_error(f"Unknown program (expected {PROGRAM_NUMBER:#x})")
        if request.get("version") != VERSION_NUMBER:
            return rpc_error(f"Unknown version (expected {VERSION_NUMBER})")

        proc = request.get("procedure")
        args = request.get("args", [])

        if proc == PROC_MULTIPLY:
            if len(args) != 2:
                return rpc_error("MULTIPLY expects exactly 2 integer arguments")
            try:
                a, b = int(args[0]), int(args[1])
            except (TypeError, ValueError):
                return rpc_error("MULTIPLY arguments must be integers")
            result = self.multiply(a, b)
            print(f"[SERVER] MULTIPLY({a}, {b}) = {result}")
            return rpc_success(result)

        return rpc_error(f"Unknown procedure number: {proc}")

    def handle_client(self, conn: socket.socket, addr: tuple) -> None:
        try:
            data = conn.recv(4096).decode("utf-8")
            request = json.loads(data)
            print(f"[SERVER] RPC call from {addr}: {request}")
            response = self.dispatch(request)
            conn.sendall(json.dumps(response).encode("utf-8"))
        except json.JSONDecodeError:
            conn.sendall(json.dumps(rpc_error("Invalid JSON request")).encode("utf-8"))
        except Exception as exc:
            conn.sendall(json.dumps(rpc_error(str(exc))).encode("utf-8"))
        finally:
            conn.close()

    def serve(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.host, self.port))
        sock.listen(5)
        self._running = True

        print(f"=== RPC Server ({PROGRAM_NAME}) ===")
        print(f"Program number : {PROGRAM_NUMBER} ({PROGRAM_NUMBER:#x})")
        print(f"Version        : {VERSION_NUMBER}")
        print(f"Procedure {PROC_MULTIPLY}: MULTIPLY(int, int) -> int")
        print(f"Listening on {self.host}:{self.port}")
        print("Press Ctrl+C to stop.\n")

        try:
            while self._running:
                conn, addr = sock.accept()
                thread = threading.Thread(
                    target=self.handle_client, args=(conn, addr), daemon=True
                )
                thread.start()
        except KeyboardInterrupt:
            print("\n[SERVER] Shutting down.")
        finally:
            self._running = False
            sock.close()


class MultiplyClient:
    """test_client.c equivalent - calls remote MULTIPLY."""

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
        self.host = host
        self.port = port

    def call(self, proc: int, *args: Any) -> Any:
        request = rpc_request(proc, *args)
        payload = json.dumps(request).encode("utf-8")

        print(f"[CLIENT] Connecting to {self.host}:{self.port}")
        print(f"[CLIENT] Sending RPC: {request}")

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.connect((self.host, self.port))
            sock.sendall(payload)
            data = sock.recv(4096).decode("utf-8")

        response = json.loads(data)
        print(f"[CLIENT] Response: {response}")

        if response.get("status") != "OK":
            raise RuntimeError(response.get("message", "RPC failed"))
        return response["result"]

    def multiply(self, a: int, b: int) -> int:
        return int(self.call(PROC_MULTIPLY, a, b))


def run_server() -> None:
    MultiplyServer().serve()


def run_client() -> None:
    print("=== RPC Client - Remote Multiplication ===\n")
    try:
        a = int(input("Enter first number: "))
        b = int(input("Enter second number: "))
    except ValueError:
        print("Invalid input. Please enter integers.")
        return

    client = MultiplyClient()
    try:
        result = client.multiply(a, b)
    except (ConnectionRefusedError, RuntimeError) as exc:
        print(f"\n[CLIENT] Error: {exc}")
        print("Start the server first:  py lab06.py server")
        return

    print(f"\nResult (via RPC): {a} x {b} = {result}")


def run_demo() -> None:
    """Run server and client in one process (for quick lab demonstration)."""
    server = MultiplyServer()
    thread = threading.Thread(target=server.serve, daemon=True)
    thread.start()

    import time

    time.sleep(0.3)

    print("=== RPC Demo (server + client) ===\n")
    client = MultiplyClient()
    pairs = [(12, 8), (25, 4), (-3, 7)]

    for a, b in pairs:
        result = client.multiply(a, b)
        print(f"Remote call: MULTIPLY({a}, {b}) = {result}\n")

    print("Demo complete. Server thread remains in background until program exits.")


def print_usage() -> None:
    print("Usage:")
    print("  py lab06.py server   - start RPC server (like test_server)")
    print("  py lab06.py client   - call remote MULTIPLY (like test_client)")
    print("  py lab06.py demo     - run server + sample client calls")
    print("  py lab06.py          - menu")


def main() -> None:
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
        if mode == "server":
            run_server()
        elif mode == "client":
            run_client()
        elif mode == "demo":
            run_demo()
        else:
            print_usage()
        return

    print("=== Remote Procedure Call - Multiplication ===\n")
    print("1 = Start RPC server")
    print("2 = Run RPC client (enter two numbers)")
    print("3 = Demo (server + client in one run)")
    choice = input("Choice (default 3): ").strip() or "3"

    if choice == "1":
        run_server()
    elif choice == "2":
        run_client()
    else:
        run_demo()


if __name__ == "__main__":
    main()
