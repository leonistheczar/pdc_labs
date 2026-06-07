# Lab 05: Distributed Deadlock Detection - Edge Chasing
# Probe messages follow wait-for edges among blocked processes.

from __future__ import annotations


class Network:
    """FIFO delivery of probe messages between processes."""

    def __init__(self, processes: list[Process]) -> None:
        self.processes = processes
        self._mailbox: list[tuple[int, int, tuple]] = []

    def send(self, src: int, dst: int, message: tuple) -> None:
        self._mailbox.append((src, dst, message))

    def deliver_all(self) -> None:
        while self._mailbox:
            src, dst, message = self._mailbox.pop(0)
            self.processes[dst].on_probe(src, message)


class DeadlockDetector:
    def __init__(self) -> None:
        self.deadlocked = False
        self.cycle: list[int] = []

    def report(self, initiator: int, path: list[int]) -> None:
        self.deadlocked = True
        self.cycle = path
        print(
            f"\n*** DEADLOCK DETECTED at Process {initiator} ***\n"
            f"Cycle in wait-for graph: {' -> '.join(map(str, path))}"
        )


class Process:
    def __init__(self, pid: int, network: Network, detector: DeadlockDetector) -> None:
        self.id = pid
        self.network = network
        self.detector = detector
        self.blocked = False
        self.wait_for: set[int] = set()

    def set_blocked(self, waiting_on: list[int]) -> None:
        self.blocked = True
        self.wait_for = set(waiting_on)
        print(
            f"Process {self.id}: BLOCKED, waiting for "
            f"{sorted(self.wait_for) if self.wait_for else 'none'}"
        )

    def set_running(self) -> None:
        self.blocked = False
        self.wait_for.clear()
        print(f"Process {self.id}: RUNNING (not blocked)")

    def initiate_probe(self) -> None:
        if not self.blocked:
            print(f"Process {self.id}: not blocked - cannot initiate probe.")
            return
        if not self.wait_for:
            print(f"Process {self.id}: blocked but no dependencies - no probe sent.")
            return

        path = [self.id]
        print(
            f"\nProcess {self.id}: sending probe (initiator={self.id}, path={path})"
        )
        for dep in sorted(self.wait_for):
            self.network.send(self.id, dep, ("PROBE", self.id, path))

        self.network.deliver_all()

    def on_probe(self, sender: int, message: tuple) -> None:
        _, initiator, path = message

        if not self.blocked:
            print(
                f"Process {self.id}: not blocked - discarding probe "
                f"(initiator={initiator}, path={path}) from Process {sender}"
            )
            return

        if self.id == initiator and len(path) > 0:
            full_path = path + [self.id]
            self.detector.report(initiator, full_path)
            return

        if self.id in path:
            print(
                f"Process {self.id}: probe already visited this node - "
                f"stopping (path={path})"
            )
            return

        new_path = path + [self.id]
        print(
            f"Process {self.id}: blocked - updating path to {new_path}, "
            f"forwarding probe (initiator={initiator})"
        )
        for dep in sorted(self.wait_for):
            self.network.send(self.id, dep, ("PROBE", initiator, new_path))

        self.network.deliver_all()


class EdgeChasingSimulator:
    def __init__(self, num_processes: int) -> None:
        self.detector = DeadlockDetector()
        self.processes: list[Process] = []
        self.network = Network(self.processes)
        self.processes = [
            Process(i, self.network, self.detector) for i in range(num_processes)
        ]
        self.network.processes = self.processes

    def process(self, pid: int) -> Process:
        return self.processes[pid]

    def print_status(self) -> None:
        if self.detector.deadlocked:
            print("System Status: DEADLOCKED")
            print(f"Involved cycle: {' -> '.join(map(str, self.detector.cycle))}")
        else:
            print("System Status: NOT DEADLOCKED")


def run_deadlock_demo() -> None:
    print("Demo 1: Circular wait (deadlock expected)\n")
    sim = EdgeChasingSimulator(3)

    sim.process(0).set_blocked([1])
    sim.process(1).set_blocked([2])
    sim.process(2).set_blocked([0])

    print("\nWait-for graph: 0 -> 1 -> 2 -> 0")
    sim.process(0).initiate_probe()
    sim.print_status()


def run_no_deadlock_demo() -> None:
    print("\nDemo 2: No cycle (not deadlocked)\n")
    sim = EdgeChasingSimulator(3)

    sim.process(0).set_blocked([1])
    sim.process(1).set_running()
    sim.process(2).set_running()

    print("\nWait-for graph: 0 -> 1 (Process 1 is running)")
    sim.process(0).initiate_probe()
    sim.print_status()


def run_chain_no_deadlock_demo() -> None:
    print("\nDemo 3: Chain without cycle (not deadlocked)\n")
    sim = EdgeChasingSimulator(3)

    sim.process(0).set_blocked([1])
    sim.process(1).set_blocked([2])
    sim.process(2).set_running()

    print("\nWait-for graph: 0 -> 1 -> 2 (Process 2 is running)")
    sim.process(0).initiate_probe()
    sim.print_status()


def _parse_process_id(token: str, n: int, label: str = "Process id") -> int | None:
    try:
        pid = int(token)
    except ValueError:
        print(f"Invalid {label.lower()}.")
        return None
    if pid < 0 or pid >= n:
        print(f"{label} must be 0..{n - 1}")
        return None
    return pid


def run_interactive() -> None:
    while True:
        raw = input("Number of processes (default 3): ").strip() or "3"
        try:
            n = int(raw)
        except ValueError:
            print("Enter a positive integer.")
            continue
        if n < 1:
            print("Need at least one process.")
            continue
        break

    sim = EdgeChasingSimulator(n)

    print(f"\nProcesses: 0..{n - 1}")
    print("Commands:")
    print("  block <id> <dep1> <dep2> ...  - mark process blocked (waits for deps)")
    print("  run <id>                       - mark process running")
    print("  probe <id>                     - blocked process starts edge-chasing probe")
    print("  status                         - show deadlocked / not deadlocked")
    print("  q                              - quit")

    while True:
        parts = input("\n> ").strip().lower().split()
        if not parts:
            continue

        verb = parts[0]
        if verb in ("q", "quit"):
            break
        if verb == "status":
            sim.print_status()
            continue
        if verb == "block":
            if len(parts) < 2:
                print("Use: block <id> [dep1 dep2 ...]")
                continue
            pid = _parse_process_id(parts[1], n)
            if pid is None:
                continue
            deps: list[int] = []
            for token in parts[2:]:
                dep = _parse_process_id(token, n, "Dependency id")
                if dep is None:
                    deps = []
                    break
                deps.append(dep)
            if len(parts) > 2 and not deps:
                continue
            sim.process(pid).set_blocked(deps)
            continue
        if verb == "run":
            if len(parts) != 2:
                print("Use: run <id>")
                continue
            pid = _parse_process_id(parts[1], n)
            if pid is None:
                continue
            sim.process(pid).set_running()
            continue
        if verb == "probe":
            if len(parts) != 2:
                print("Use: probe <id>")
                continue
            pid = _parse_process_id(parts[1], n)
            if pid is None:
                continue
            sim.detector.deadlocked = False
            sim.detector.cycle = []
            sim.process(pid).initiate_probe()
            sim.print_status()
            continue
        print("Unknown command. Try: block 0 1 | run 1 | probe 0 | status | q")


def main() -> None:
    print("Distributed Deadlock Detection (Edge Chasing)\n")
    print("1 = Deadlock demo (cycle 0->1->2->0)")
    print("2 = No-deadlock demo (blocked process depends on running process)")
    print("3 = Chain no-deadlock demo (0->1->2, P2 running)")
    print("4 = Interactive mode")
    choice = input("Choice (default 1): ").strip() or "1"

    if choice == "2":
        run_no_deadlock_demo()
    elif choice == "3":
        run_chain_no_deadlock_demo()
    elif choice == "4":
        run_interactive()
    else:
        run_deadlock_demo()
        run_no_deadlock_demo()
        run_chain_no_deadlock_demo()


if __name__ == "__main__":
    main()
