"""
Moteur de simulation : un Simulator par scénario.
- Hébère les files de messages (une par processus).
- Route les messages (send / broadcast).
- Permet d'injecter une panne (kill_process).
- Pousse chaque message envoyé dans une queue de visualisation.
"""

import queue
import threading
import time
from typing import Dict, List, Optional

from message import Message, MessageType
from utils import Statistics, log


class Simulator:
    def __init__(self, num_processes: int, logger):
        self.num_processes = num_processes
        self.queues: Dict[int, queue.Queue] = {i: queue.Queue() for i in range(num_processes)}
        self.processes: Dict[int, "BaseProcess"] = {}
        self.alive: Dict[int, bool] = {i: True for i in range(num_processes)}
        self.stats = Statistics()
        self.logger = logger
        self._lock = threading.Lock()

        # Queue de visualisation : (timestamp, sender, receiver, msg_type, payload)
        self.viz_events: "queue.Queue" = queue.Queue()
        self.start_time = time.time()

    # --- gestion des processus ---
    def register(self, process: "BaseProcess") -> None:
        self.processes[process.pid] = process

    def start_all(self) -> None:
        for p in self.processes.values():
            p.start()

    def stop_all(self) -> None:
        for p in self.processes.values():
            p.stop()
        for p in self.processes.values():
            p.join(timeout=2)

    # --- communication ---
    def send(self, msg: Message) -> None:
        # Si l'expéditeur ou le destinataire est en panne, le message est perdu.
        if not self.alive.get(msg.sender_id, False):
            return
        if not self.alive.get(msg.receiver_id, False):
            msg.timestamp = time.time() - self.start_time
            if msg.msg_type != MessageType.HEARTBEAT:
                log(self.logger, "FAIL",
                    f"   x message perdu (P{msg.receiver_id} en panne) : {msg.short()}")
            self._record_viz(msg, lost=True)
            return

        with self._lock:
            self.stats.count_message(msg.msg_type.value)
        msg.timestamp = time.time() - self.start_time
        if msg.msg_type != MessageType.HEARTBEAT:
            log(self.logger, f"P{msg.sender_id}", f"   -> {msg.short()}")
        self._record_viz(msg, lost=False)
        self.queues[msg.receiver_id].put(msg)

    def broadcast(self, sender_id: int, msg_type: MessageType,
                  payload=None, only_higher: bool = False) -> int:
        """Envoie msg_type à tous les autres processus (vivants).
        Si only_higher : uniquement aux IDs strictement supérieurs.
        Retourne le nombre de destinataires."""
        count = 0
        for pid in range(self.num_processes):
            if pid == sender_id:
                continue
            if only_higher and pid <= sender_id:
                continue
            self.send(Message(msg_type, sender_id, pid, payload=payload))
            count += 1
        return count

    # --- panne ---
    def kill_process(self, pid: int) -> None:
        log(self.logger, "FAIL", f"!!! PANNE de P{pid} (crash simulé) !!!")
        self.alive[pid] = False
        if pid in self.processes:
            self.processes[pid].crashed = True
        # On note un événement spécial pour la visualisation
        self.viz_events.put({
            "t": time.time() - self.start_time,
            "kind": "crash",
            "pid": pid,
        })

    # --- visualisation ---
    def _record_viz(self, msg: Message, lost: bool) -> None:
        self.viz_events.put({
            "t": msg.timestamp,
            "kind": "msg",
            "sender": msg.sender_id,
            "receiver": msg.receiver_id,
            "type": msg.msg_type.value,
            "payload": msg.payload,
            "lost": lost,
        })

    def record_state(self, pid: int, state: str) -> None:
        """Le processus pid annonce un changement d'état (ex. 'CANDIDATE', 'LEADER')."""
        self.viz_events.put({
            "t": time.time() - self.start_time,
            "kind": "state",
            "pid": pid,
            "state": state,
        })


# ---- classe de base pour un processus (avion) ----
class BaseProcess(threading.Thread):
    def __init__(self, pid: int, sim: Simulator):
        super().__init__(daemon=True)
        self.pid = pid
        self.sim = sim
        self.inbox: queue.Queue = sim.queues[pid]
        self.running = True
        self.crashed = False
        self.state = "ACTIVE"
        self.leader_id: Optional[int] = None

    def stop(self) -> None:
        self.running = False
        self.inbox.put(None)  # sentinelle pour débloquer get()

    def set_state(self, s: str) -> None:
        self.state = s
        self.sim.record_state(self.pid, s)
