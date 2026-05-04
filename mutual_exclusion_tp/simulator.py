import threading
import queue
import time
from utils import logger, Statistics

class Simulator:
    def __init__(self, num_processes: int = 3):
        self.num_processes = num_processes
        self.queues = {i: queue.Queue() for i in range(1, num_processes + 1)}
        self.processes = {}
        self.stats = Statistics()
        self.lock = threading.Lock()
        self.viz_events = queue.Queue()
        self.start_time = time.time()

    def record_state(self, process_id: int, state: str):
        self.viz_events.put({
            "t": time.time() - self.start_time,
            "kind": "state",
            "pid": process_id,
            "state": state
        })

    def record_token(self, process_id: int, has_token: bool):
        self.viz_events.put({
            "t": time.time() - self.start_time,
            "kind": "token",
            "pid": process_id,
            "has_token": has_token
        })

    def register_process(self, process):
        self.processes[process.process_id] = process

    def start(self):
        logger.info(f"[SIMULATOR] Starting {self.num_processes} processes...", extra={'is_sim': True})
        for p in self.processes.values():
            p.start()

    def stop(self):
        logger.info("[SIMULATOR] Stopping all processes...", extra={'is_sim': True})
        for p in self.processes.values():
            p.stop()
        for p in self.processes.values():
            p.join()

    def send_message(self, sender_id: int, receiver_id: int, msg):
        with self.lock:
            self.stats.total_messages += 1
        str_type = msg.msg_type.value
        logger.debug(f"[P{sender_id}] [SEND] {str_type} to P{receiver_id} (ts={msg.timestamp})", extra={'process_id': sender_id})
        
        self.viz_events.put({
            "t": time.time() - self.start_time,
            "kind": "msg",
            "sender": sender_id,
            "receiver": receiver_id,
            "type": str_type,
        })
        self.queues[receiver_id].put(msg)

    def broadcast(self, sender_id: int, msg):
        import copy
        for pid in self.processes:
            if pid != sender_id:
                # Copy message for each receiver (or create a new one to have correct receiver_id)
                new_msg = copy.copy(msg)
                new_msg.receiver_id = pid
                self.send_message(sender_id, pid, new_msg)

    def simulate_critical_section(self, process_id: int):

        # Simulate accessing the shared resource
        logger.info(f"[P{process_id}] [CS] ENTERING CRITICAL SECTION", extra={'process_id': process_id, 'is_cs': True})
        time.sleep(1) # Simulation time
        logger.info(f"[P{process_id}] [CS] EXITING CRITICAL SECTION", extra={'process_id': process_id, 'is_cs': True})

