# # Lab 01: PDC Lab - Lamport's Logical Clock Implementation - Global Monotonic Clock
# import random
# import sys

# def press_any_key(prompt):
#     print(prompt, end='', flush=True)
#     try:
#         if sys.platform == 'win32':
#             import msvcrt
#             msvcrt.getch()
#         else:
#             import tty, termios
#             fd = sys.stdin.fileno()
#             old = termios.tcgetattr(fd)
#             try:
#                 tty.setraw(fd)
#                 sys.stdin.read(1)
#             finally:
#                 termios.tcsetattr(fd, termios.TCSADRAIN, old)
#     except Exception:
#         input()
#     print()


# def main():
#     num_clocks = int(input("Enter the no. of physical clocks: "))

#     clocks = []

#     for i in range(num_clocks):
#         num_nodes = int(input(f"\nNo. of nodes for physical clock {i + 1}: "))
#         processes = []
#         for _ in range(num_nodes):
#             name = input("Enter the name of process: ").strip()
#             pt   = random.randint(1, 10)
#             processes.append((name, pt))
#         clocks.append(processes)

#     #  Physical timestamps 
#     press_any_key("\nPress a key for watching timestamp of physical clocks\n")

#     print("Physical Clock")
#     for idx, processes in enumerate(clocks):
#         print(f"\nPhysical Clock {idx + 1}")
#         for name, pt in processes:
#             print(f"Process {name} has P.T.: {pt}")

#     # Logical timestamps 
#     # Rule: logical_ts accumulates — each process's logical clock
#     #       = previous logical clock + its own physical timestamp
#     press_any_key("\nPress a key for watching timestamp of logical clocks\n")

#     all_procs = [p for clock in clocks for p in clock]   # flatten all clocks

#     print("Logical Clock")
#     logical_ts = 0
#     for name, pt in all_procs:
#         logical_ts += pt
#         print(f"Logical Clock Timestamp for process {name}: {logical_ts}")


# if __name__ == "__main__":
#     main()


# # Lab 01: PDC Lab - Lamport's Logical Clock Implementation - Lamport's Logical Clock
import sys

def press_any_key(prompt):
    print(prompt, end='', flush=True)
    try:
        input() # Simplified for cross-platform lab use
    except Exception:
        pass

class Process:
    def __init__(self, name, initial_time):
        self.name = name
        self.clock = initial_time
        self.d = 1 # Increment value (d1, d2)

    def local_event(self):
        self.clock += self.d
        print(f"Process {self.name} performed local event. New Clock: {self.clock}")

    def send_message(self, receiver_name):
        self.clock += self.d
        timestamp = self.clock
        print(f"\n[SEND] Process {self.name} sends message at T={timestamp}")
        return timestamp

    def receive_message(self, sender_name, sent_timestamp):
        # Rule: Cj = max(Cj, Tm + d2) or max(Cj, Tm) + d
        print(f"[RECV] Process {self.name} received message from {sender_name} (TS: {sent_timestamp})")
        old_clock = self.clock
        self.clock = max(self.clock, sent_timestamp) + self.d
        print(f"       Clock Update: max({old_clock}, {sent_timestamp}) + {self.d} = {self.clock}\n")

def main():
    print("--- Simulation of Lamport's Logical Clock ---")
    
    # Setup two processes as per requirements
    p1_name = input("Enter name for Process 1: ").strip()
    p1_start = int(input(f"Enter initial clock for {p1_name}: "))
    p1 = Process(p1_name, p1_start)

    p2_name = input("Enter name for Process 2: ").strip()
    p2_start = int(input(f"Enter initial clock for {p2_name}: "))
    p2 = Process(p2_name, p2_start)

    press_any_key("\nPress Enter to simulate Local Events...")
    p1.local_event()
    p2.local_event()

    press_any_key("\nPress Enter to simulate Message Passing (P1 -> P2)...")
    # P1 sends a message to P2
    ts = p1.send_message(p2.name)
    p2.receive_message(p1.name, ts)

    press_any_key("Press Enter to see Final Timestamps...")
    print(f"\nFinal Logical Clock of {p1.name}: {p1.clock}")
    print(f"Final Logical Clock of {p2.name}: {p2.clock}")

if __name__ == "__main__":
    main()