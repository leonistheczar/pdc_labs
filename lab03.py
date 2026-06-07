# Lab 03: Simulation of Distributed Mutual Exclusion
# Message passing via a coordinator (no shared memory / semaphores).

import sys


def get_key():
    """Read a single keypress without requiring Enter."""
    try:
        if sys.platform == "win32":
            import msvcrt
            ch = msvcrt.getch()
            try:
                return ch.decode("utf-8")
            except UnicodeDecodeError:
                return ch.decode("latin-1", errors="replace")
        else:
            import tty
            import termios

            fd = sys.stdin.fileno()
            old = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                return sys.stdin.read(1)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old)
    except Exception:
        return input("Key: ").strip()[:1] or ""


class Coordinator:
    """Central coordinator: grants CS using request/release messages only."""

    def __init__(self):
        self.cs_holder = None

    def on_request(self, pid):
        if self.cs_holder is None:
            self.cs_holder = pid
            print(f"Process {pid} entered critical section.")
            return "granted"
        if self.cs_holder == pid:
            return "in_cs"
        print(
            "Error: Another process is currently executing critical section. "
            "Please wait till its execution is over."
        )
        return "denied"

    def on_release(self, pid):
        if self.cs_holder == pid:
            self.cs_holder = None
            print(f"Process {pid} exits critical section.")
            return True
        return False


def main():
    print(
        "Press a key (except q) to enter a process into critical section. "
        "Press q at any time to exit."
    )
    print("Use keys 0, 1, 2 for processes 0, 1, 2.")
    print("Press the same process key again to leave the critical section.\n")

    coordinator = Coordinator()

    while True:
        key = get_key()
        if not key:
            continue
        if key in ("q", "Q"):
            break
        if key not in ("0", "1", "2"):
            continue

        pid = int(key)
        if coordinator.cs_holder == pid:
            coordinator.on_release(pid)
        else:
            coordinator.on_request(pid)


if __name__ == "__main__":
    main()
