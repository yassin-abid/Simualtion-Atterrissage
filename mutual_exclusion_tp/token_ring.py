import threading
import queue
import time
from message import Message, MessageType
from utils import logger
from simulator import Simulator

class TokenRingProcess(threading.Thread):
    def __init__(self, process_id: int, total_processes: int, message_queue: queue.Queue, simulator: Simulator, has_token: bool = False):
        super().__init__()
        self.process_id = process_id
        self.total_processes = total_processes
        self.message_queue = message_queue
        self.simulator = simulator
        
        self.running = True
        self.has_token = has_token
        if has_token:
            self.simulator.record_token(self.process_id, True)
        self.wants_cs = False
        self.simulator.record_state(self.process_id, "RELEASED")
        self.next_process = (self.process_id % self.total_processes) + 1
        
        self.lock = threading.Lock()
        self.cs_event = threading.Event()

    def run(self):
        while self.running:
            msg = self.message_queue.get()
            if msg is None:
                break
                
            str_type = msg.msg_type.value
            logger.debug(f"[VOL{self.process_id}] [REÇU RADIO] {str_type} de VOL{msg.sender_id}", extra={'process_id': self.process_id})
                
            if msg.msg_type == MessageType.TOKEN:
                with self.lock:
                    self.has_token = True
                    self.simulator.record_token(self.process_id, True)
                    if self.wants_cs:
                        # Allow request_access to proceed
                        self.cs_event.set()
                    else:
                        # Pass token immediately
                        self.has_token = False
                        self.pass_token_unsafe()

    def pass_token_unsafe(self):
        self.simulator.record_token(self.process_id, False)
        token_msg = Message(MessageType.TOKEN, self.process_id, self.next_process, 0)
        self.simulator.send_message(self.process_id, self.next_process, token_msg)

    def stop(self):
        self.running = False
        # Send a dummy message to unblock the queue.get()
        self.message_queue.put(None)

    def request_access(self):
        start_time = time.time()
        logger.info(f"[VOL{self.process_id}] Demande l'autorisation d'atterrir (Attend le Jeton Contrôle)", extra={'process_id': self.process_id})
        
        with self.lock:
            self.wants_cs = True
            self.simulator.record_state(self.process_id, "WANTED")
            self.cs_event.clear()
            if self.has_token:
                self.cs_event.set()
                
        self.cs_event.wait()
        
        wait_time = time.time() - start_time
        self.simulator.stats.add_waiting_time(wait_time)
        
        self.simulator.record_state(self.process_id, "HELD")
        # Enter CS
        self.simulator.simulate_critical_section(self.process_id)
        self.simulator.record_state(self.process_id, "RELEASED")
        
        with self.lock:
            self.wants_cs = False
            self.has_token = False
            self.pass_token_unsafe()

