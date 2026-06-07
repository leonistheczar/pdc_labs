# Lab 04: Lamport's Non-Token Based Distributed Mutual Exclusion
# Requests ordered by logical timestamps; FIFO message delivery.

from __future__ import annotations

def ring_next(site_id: int, num_sites: int) -> int:
    return (site_id + 1) % num_sites


def print_table(title: str, headers: list[str], rows: list[list[str]]) -> None:
    """Print a compact aligned table."""
    if not rows:
        print(f"\n{title}\n  (no events)\n")
        return

    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))

    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    header_line = "|" + "|".join(f" {h:<{w}} " for h, w in zip(headers, widths)) + "|"
    body = [
        "|" + "|".join(f" {str(c):<{w}} " for c, w in zip(row, widths)) + "|"
        for row in rows
    ]

    print(f"\n{title}")
    print(sep)
    print(header_line)
    print(sep)
    for line in body:
        print(line)
    print(sep)


class EventLog:
    def __init__(self) -> None:
        self._rows: list[list[str]] = []

    def add(self, *cells: str) -> None:
        self._rows.append([str(c) for c in cells])

    def flush(self, title: str, headers: list[str]) -> None:
        print_table(title, headers, self._rows)
        self._rows.clear()

    def rows(self) -> list[list[str]]:
        return list(self._rows)

    def clear(self) -> None:
        self._rows.clear()


# Shared log 
_log = EventLog()
_current_task = ""


def _start_task(name: str) -> None:
    global _current_task
    _current_task = name
    _log.clear()


def _end_task(headers: list[str]) -> None:
    if _current_task:
        print_table(_current_task, headers, _log.rows())
        _log.clear()


class Network:
    """FIFO delivery of messages between sites."""

    def __init__(self, sites: list[Site]) -> None:
        self.sites = sites
        self._mailbox: list[tuple[int, int, tuple]] = []

    def send(self, src: int, dst: int, message: tuple) -> None:
        self._mailbox.append((src, dst, message))

    def deliver_all(self) -> None:
        while self._mailbox:
            src, dst, message = self._mailbox.pop(0)
            self.sites[dst].on_message(src, message)

    def try_enter_all(self) -> None:
        for site in self.sites:
            site._try_enter_cs()


class Site:
    def __init__(self, site_id: int, num_sites: int, network: Network) -> None:
        self.id = site_id
        self.n = num_sites
        self.network = network
        self.clock = 0
        self.queue: list[tuple[int, int]] = []
        self.requesting = False
        self.in_cs = False
        self.my_request: tuple[int, int] | None = None
        self.replied: set[int] = set()
        self.last_msg: dict[int, tuple[int, int]] = {}

    def _tick(self) -> int:
        self.clock += 1
        return self.clock

    def _update_clock(self, ts: int) -> None:
        self.clock = max(self.clock, ts) + 1

    def _queue_str(self) -> str:
        return str(self.queue) if self.queue else "[]"

    def _enqueue(self, ts: int, owner: int) -> None:
        entry = (ts, owner)
        if entry not in self.queue:
            self.queue.append(entry)
            self.queue.sort()

    def _dequeue(self, ts: int, owner: int) -> None:
        entry = (ts, owner)
        if entry in self.queue:
            self.queue.remove(entry)

    def _record_message(self, sender: int, ts: int, owner: int) -> None:
        pair = (ts, owner)
        prev = self.last_msg.get(sender)
        if prev is None or pair > prev:
            self.last_msg[sender] = pair

    def request_cs(self) -> None:
        if self.requesting or self.in_cs:
            return

        _start_task(f"Task: Site {self.id} - Request Critical Section")

        ts = self._tick()
        self.my_request = (ts, self.id)
        self.requesting = True
        self.replied = set()

        _log.add("1", f"S{self.id}", "Broadcast", f"REQUEST({ts},{self.id})", self._queue_str())
        self._enqueue(ts, self.id)

        for j in range(self.n):
            if j != self.id:
                self.network.send(self.id, j, ("REQUEST", ts, self.id))

        self.network.deliver_all()
        _end_task(["Step", "Site", "Action", "Message / Detail", "request_queue"])
        self.network.try_enter_all()

    def release_cs(self) -> None:
        if not self.in_cs or self.my_request is None:
            return

        ts, owner = self.my_request
        self.in_cs = False
        self.requesting = False
        self.my_request = None
        self.replied.clear()

        _start_task(f"Task: Site {self.id} - Release Critical Section")

        _log.add("1", f"S{self.id}", "Broadcast", f"RELEASE({ts},{owner})", self._queue_str())
        self._dequeue(ts, owner)

        for j in range(self.n):
            if j != self.id:
                self.network.send(self.id, j, ("RELEASE", ts, owner))

        self.network.deliver_all()
        _end_task(["Step", "Site", "Action", "Message / Detail", "request_queue"])
        self.network.try_enter_all()

    def on_message(self, sender: int, message: tuple) -> None:
        kind = message[0]

        if kind == "REQUEST":
            _, ts, requester = message
            self._update_clock(ts)
            self._record_message(requester, ts, requester)
            self._enqueue(ts, requester)
            reply_ts = self.clock
            _log.add(
                "-",
                f"S{self.id}",
                f"Recv REQUEST from S{sender}",
                f"REQUEST({ts},{requester}); queue updated",
                self._queue_str(),
            )
            _log.add(
                "-",
                f"S{self.id}",
                f"Send REPLY to S{requester}",
                f"REPLY({reply_ts},{self.id})",
                f"clock={self.clock}",
            )
            self.network.send(self.id, requester, ("REPLY", reply_ts, self.id))

        elif kind == "REPLY":
            _, ts, replier = message
            self._update_clock(ts)
            self._record_message(replier, ts, replier)
            self.replied.add(replier)
            _log.add(
                "-",
                f"S{self.id}",
                f"Recv REPLY from S{sender}",
                f"REPLY({ts},{replier}); replied={sorted(self.replied)}",
                "-",
            )

        elif kind == "RELEASE":
            _, ts, owner = message
            self._update_clock(ts)
            self._record_message(owner, ts, owner)
            self._dequeue(ts, owner)
            _log.add(
                "-",
                f"S{self.id}",
                f"Recv RELEASE from S{sender}",
                f"RELEASE({ts},{owner})",
                self._queue_str(),
            )

    def _l1_satisfied(self) -> bool:
        if self.my_request is None:
            return False
        for j in range(self.n):
            if j == self.id:
                continue
            if j not in self.last_msg:
                return False
            if not (self.last_msg[j] > self.my_request):
                return False
        return True

    def _l2_satisfied(self) -> bool:
        if self.my_request is None or not self.queue:
            return False
        return self.queue[0] == self.my_request

    def _all_replies_received(self) -> bool:
        return len(self.replied) == self.n - 1

    def _l1_detail(self) -> str:
        if self.my_request is None:
            return "no request"
        parts = []
        for j in range(self.n):
            if j == self.id:
                continue
            msg = self.last_msg.get(j)
            ok = msg is not None and msg > self.my_request
            mark = "OK" if ok else "NO"
            parts.append(f"S{j}:{msg if msg else '-'}/{mark}")
        return " ".join(parts)

    def _try_enter_cs(self) -> None:
        if self.in_cs or not self.requesting:
            return
        if not (self._all_replies_received() and self._l1_satisfied() and self._l2_satisfied()):
            return

        self.in_cs = True
        nxt = ring_next(self.id, self.n)

        rows = [
            [
                f"S{self.id}",
                str(self.my_request),
                "Yes" if self._all_replies_received() else "No",
                "Yes" if self._l1_satisfied() else "No",
                self._l1_detail(),
                "Yes" if self._l2_satisfied() else "No",
                str(self.queue[0]) if self.queue else "—",
                "ENTER CS",
                f"S{nxt} (ring next)",
            ]
        ]
        print_table(
            f"Task: Site {self.id} - Execute Critical Section (L1 & L2)",
            [
                "Site",
                "Request (ts,i)",
                "All REPLY?",
                "L1",
                "L1: last_msg > request",
                "L2",
                "Top of queue",
                "Result",
                "Next on ring",
            ],
            rows,
        )


class LamportSimulator:
    def __init__(self, num_sites: int) -> None:
        self.n = num_sites
        self.sites: list[Site] = []
        self.network = Network(self.sites)
        self.sites = [Site(i, num_sites, self.network) for i in range(num_sites)]
        self.network.sites = self.sites

    def site(self, i: int) -> Site:
        return self.sites[i]

    def summary_table(self) -> None:
        rows = []
        for s in self.sites:
            rows.append(
                [
                    f"S{s.id}",
                    str(s.clock),
                    s._queue_str(),
                    "Yes" if s.in_cs else "No",
                    "Yes" if s.requesting else "No",
                ]
            )
        print_table(
            "Summary - All Sites",
            ["Site", "Logical clock", "request_queue", "In CS?", "Requesting?"],
            rows,
        )


def run_ring_demo() -> None:
    n = 3
    sim = LamportSimulator(n)

    print("=" * 60)
    print("Lamport's Non-Token Based Mutual Exclusion")
    print("=" * 60)
    print("Ring topology:", " -> ".join(f"S{i}" for i in range(n)), "-> S0")
    print("FIFO channels; CS order = increasing (timestamp, site_id).\n")

    print("--- Phase 1: Concurrent requests (S0, then S1, S2) ---\n")
    sim.site(0).request_cs()
    sim.site(1).request_cs()
    sim.site(2).request_cs()
    sim.summary_table()

    print("\n--- Phase 2: Releases in ring order ---\n")
    sim.site(0).release_cs()
    sim.site(1).release_cs()
    sim.site(2).release_cs()
    sim.summary_table()

    print("\n" + "=" * 60)
    print("Simulation complete.")
    print("Expected: ring successor accesses resource after current holder releases.")
    print("=" * 60)


def run_interactive() -> None:
    n = int(input("Enter number of sites (default 3): ").strip() or "3")
    sim = LamportSimulator(n)

    print("\nRing:", " -> ".join(f"S{i}" for i in range(n)), "-> S0")
    print("Commands: r <id> = request CS, x <id> = release CS, s = summary, d = demo, q = quit")

    while True:
        cmd = input("\n> ").strip().lower()
        if cmd in ("q", "quit"):
            break
        if cmd == "d":
            run_ring_demo()
            continue
        if cmd == "s":
            sim.summary_table()
            continue
        parts = cmd.split()
        if len(parts) != 2 or parts[0] not in ("r", "x"):
            print("Use: r 0  |  x 0  |  s  |  d  |  q")
            continue
        try:
            pid = int(parts[1])
        except ValueError:
            print("Invalid site id.")
            continue
        if pid < 0 or pid >= n:
            print(f"Site id must be 0..{n - 1}")
            continue
        if parts[0] == "r":
            sim.site(pid).request_cs()
        else:
            sim.site(pid).release_cs()


def main() -> None:
    print("1 = Run ring demo (expected lab flow)")
    print("2 = Interactive mode")
    choice = input("Choice (default 1): ").strip() or "1"
    if choice == "2":
        run_interactive()
    else:
        run_ring_demo()


if __name__ == "__main__":
    main()
