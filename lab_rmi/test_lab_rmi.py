# Lab RMI — automated tests (Python; Java sources unchanged)
"""Run: py test_lab_rmi.py   or   py lab_rmi.py test"""
from __future__ import annotations

import importlib.util
import socket
import sys
import threading
import time
import unittest
from pathlib import Path

_LAB_PATH = Path(__file__).resolve().parent / "lab_rmi.py"
_spec = importlib.util.spec_from_file_location("lab_rmi", _LAB_PATH)
assert _spec and _spec.loader
lab_rmi = importlib.util.module_from_spec(_spec)
sys.modules["lab_rmi"] = lab_rmi
_spec.loader.exec_module(lab_rmi)


class TestMultiplyImpl(unittest.TestCase):
    def test_multiply(self) -> None:
        impl = lab_rmi.MultiplyImpl()
        self.assertEqual(impl.multiply(7, 8), 56)
        self.assertEqual(impl.multiply(12.5, 4), 50)
        self.assertEqual(impl.multiply(-6, 9), -54)
        self.assertEqual(impl.multiply(99, 0), 0)


class TestRegistryAndRemote(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._port = 11999
        cls._obj_port = 19100
        while cls._port < 12050:
            try:
                s = socket.socket()
                s.bind((lab_rmi.DEFAULT_HOST, cls._port))
                s.close()
                break
            except OSError:
                cls._port += 1
        cls._registry = lab_rmi.RMIRegistry(port=cls._port)
        cls._t_reg = threading.Thread(target=cls._registry.serve, daemon=True)
        cls._t_reg.start()
        time.sleep(0.15)
        cls._server = lab_rmi.MultiplyServer(
            port=cls._obj_port,
            registry_port=cls._port,
        )
        cls._t_srv = threading.Thread(
            target=cls._server.serve,
            kwargs={"embed_registry": False},
            daemon=True,
        )
        cls._t_srv.start()
        time.sleep(0.25)
        lab_rmi.registry_bind(
            lab_rmi.SERVICE_NAME,
            lab_rmi.DEFAULT_HOST,
            cls._obj_port,
            cls._port,
        )

    def test_demo_cases(self) -> None:
        client = lab_rmi.MultiplyClient(registry_port=self._port)
        for _title, a, b, expected in lab_rmi.DEMO_TESTS:
            with self.subTest(a=a, b=b):
                self.assertEqual(client.run(a, b), expected)


if __name__ == "__main__":
    unittest.main()
