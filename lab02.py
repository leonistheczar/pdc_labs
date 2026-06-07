import sys

class VectorProcess:
    def __init__(self, pid, num_processes, name):
        self.pid = pid
        self.name = name
        self.vector = [0] * num_processes

    def local_event(self):
        self.vector[self.pid] += 1
        print(f"Process {self.name} local event. Vector: {self.vector}")

    def send_message(self, receiver, msg):
        self.vector[self.pid] += 1
        print(f"\n[SEND] {self.name} sends '{msg}'. Vector: {self.vector}")
        receiver.receive_message(self.name, list(self.vector))

    def receive_message(self, sender_name, sender_vector):
        self.vector[self.pid] += 1
        # Update vector: Max of local and incoming for all elements
        for i in range(len(self.vector)):
            self.vector[i] = max(self.vector[i], sender_vector[i])
        print(f"[RECV] {self.name} received from {sender_name}. New Vector: {self.vector}\n")

def main():
    print("--- Simulation of Vector Clocks ---")
    n = 3  # Number of processes
    
    # Initialize 3 processes
    p1 = VectorProcess(0, n, "P1")
    p2 = VectorProcess(1, n, "P2")
    p3 = VectorProcess(2, n, "P3")

    # 1. Local events
    p1.local_event()
    p2.local_event()

    # 2. P1 sends to P2
    p1.send_message(p2, "Message 1")

    # 3. P2 sends to P3
    p2.send_message(p3, "Message 2")

    # 4. Final state
    print("-" * 30)
    print("Final Vectors:")
    print(f"{p1.name}: {p1.vector}")
    print(f"{p2.name}: {p2.vector}")
    print(f"{p3.name}: {p3.vector}")

if __name__ == "__main__":
    main()