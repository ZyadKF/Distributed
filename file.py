import threading
import time
import random

class Process(threading.Thread):
    def __init__(self, process_id, processes):
        super().__init__()
        self.process_id = process_id
        self.active = True
        self.message_queue = []
        self.processes = processes
        self.lock = threading.Lock()
        self.coordinator = self
        self.clock = 0  # Lamport logical clock

    def send_message(self, recipient, message):
        with self.lock:
            self.clock += 1  # Increment before send
        with recipient.lock:
            if recipient.active:
                print(f"Process {self.process_id} sends '{message}' (clock={self.clock}) to Process {recipient.process_id}")
                recipient.message_queue.append((self, message, self.clock))
                return True
            else:
                print(f"Process {self.process_id} failed to reach Process {recipient.process_id}")
                return False

    def process_messages(self):
        while self.active:
            with self.lock:
                if self.message_queue:
                    sender, message, sender_clock = self.message_queue.pop(0)
                    self.clock = max(self.clock, sender_clock) + 1  # Lamport sync
                    print(f"Process {self.process_id} (clock={self.clock}) processes '{message}' from {sender.process_id} (clock={sender_clock})")
                    
                    if message == "XXX":
                        active_processes = [p for p in self.processes if p.active]
                        if active_processes:
                            new_coordinator = min(active_processes, key=lambda p: p.process_id)
                            self.coordinator = new_coordinator
                            print(f"Process {self.process_id} elects coordinator Process {new_coordinator.process_id}")
            time.sleep(0.1)

    def action(self):
        print(f"Process {self.process_id} (clock={self.clock}) triggers action")
        for p in self.processes:
            if p != self and p.active:
                self.send_message(p, "XXX")

    def run(self):
        self.process_messages()

def simulate():
    num_processes = 5
    processes = []
    for i in range(1, num_processes + 1):
        p = Process(i, processes)
        processes.append(p)
    
    for p in processes:
        p.start()
    
    time.sleep(1)
    
    failed_process = random.choice(processes)
    failed_process.active = False
    print(f"Process {failed_process.process_id} has failed.")
    
    active_processes = [p for p in processes if p.active]
    if active_processes:
        starter = random.choice(active_processes)
        starter.action()
    
    time.sleep(5)
    
    # SHOW CLOCKS AT END
    print("\n" + "="*50)
    print("FINAL CLOCKS & COORDINATORS:")
    print("="*50)
    for p in processes:
        status = "ACTIVE" if p.active else "FAILED"
        coord_id = p.coordinator.process_id if p.coordinator else "NONE"
        print(f"Process {p.process_id}: clock={p.clock}, coordinator={coord_id}, status={status}")
    
    for p in processes:
        p.active = False
    for p in processes:
        p.join()
    print("Simulation complete.")

if __name__ == "__main__":
    simulate()
