import threading
import queue
import time
from message import Message, MessageType
from utils import logger
from simulator import Simulator

class RicartAgrawalaProcess(threading.Thread):
    def __init__(self, process_id: int, total_processes: int, message_queue: queue.Queue, simulator: Simulator):
        super().__init__()
        self.process_id = process_id
        self.total_processes = total_processes
        self.message_queue = message_queue
        self.simulator = simulator
        
        self.clock = 0
        self.running = True
        
        # RA state
        self.state = 'RELEASED' # 'RELEASED', 'WANTED', 'HELD'
        self.simulator.record_state(self.process_id, self.state)
        self.my_request_ts = 0
        self.deferred_replies = []
        self.ok_count = 0
        
        self.lock = threading.Lock()
        self.cs_event = threading.Event()

    def run(self):
        while self.running:
            msg = self.message_queue.get()
            if msg is None:
                break
                
            str_type = msg.msg_type.value
            logger.debug(f"[VOL{self.process_id}] [REÇU RADIO] {str_type} de VOL{msg.sender_id} (ts={msg.timestamp})", extra={'process_id': self.process_id})
                
            if msg.msg_type == MessageType.REQUEST:
                self.receive_request(msg.timestamp, msg.sender_id)
            elif msg.msg_type == MessageType.OK:
                self.receive_ok(msg.sender_id)

    def stop(self):
        self.running = False
        self.message_queue.put(None)

    def request_access(self):
        start_time = time.time()
        
        with self.lock:
            self.state = 'WANTED'
            self.simulator.record_state(self.process_id, self.state)
            self.clock += 1
            self.my_request_ts = self.clock
            self.ok_count = 0
            self.cs_event.clear()
            
        logger.info(f"[VOL{self.process_id}] Demande l'autorisation d'atterrir avec ts={self.my_request_ts}", extra={'process_id': self.process_id})
        
        # Broadcast request
        req_msg = Message(MessageType.REQUEST, self.process_id, 0, self.my_request_ts)
        self.simulator.broadcast(self.process_id, req_msg)
        
        # Wait for all OKs
        self.cs_event.wait()
        
        wait_time = time.time() - start_time
        self.simulator.stats.add_waiting_time(wait_time)
        
        with self.lock:
            self.state = 'HELD'
            self.simulator.record_state(self.process_id, self.state)
            
        # Enter CS
        self.simulator.simulate_critical_section(self.process_id)
        
        with self.lock:
            self.state = 'RELEASED'
            self.simulator.record_state(self.process_id, self.state)
            # Send deferred OKs
            for dest_id in self.deferred_replies:
                ok_msg = Message(MessageType.OK, self.process_id, dest_id, self.clock)
                self.simulator.send_message(self.process_id, dest_id, ok_msg)
            self.deferred_replies.clear()

    def receive_request(self, ts: int, sender_id: int):
        with self.lock:
            self.clock = max(self.clock, ts) + 1
            
            # Condition to defer:
            defer = False
            if self.state == 'HELD':
                defer = True
            elif self.state == 'WANTED':
                # Compare timestamps
                if (self.my_request_ts < ts) or (self.my_request_ts == ts and self.process_id < sender_id):
                    defer = True
                    
            if defer:
                logger.info(f"[VOL{self.process_id}] Met en attente l'autorisation pour VOL{sender_id} (Priorité insuffisante ou piste occupée)", extra={'process_id': self.process_id})
                self.deferred_replies.append(sender_id)
            else:
                ok_msg = Message(MessageType.OK, self.process_id, sender_id, self.clock)
                self.simulator.send_message(self.process_id, sender_id, ok_msg)

    def receive_ok(self, sender_id: int):
        with self.lock:
            self.ok_count += 1
            if self.ok_count == self.total_processes - 1:
                self.cs_event.set()
