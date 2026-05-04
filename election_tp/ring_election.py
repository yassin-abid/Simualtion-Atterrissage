"""
Algorithme d'élection en anneau (Chang & Roberts, 1979)

Topologie : les processus sont organisés en anneau logique.
Chaque processus connaît son successeur (pid + 1) % N.

Démarrage d'une élection :
  Un processus initiateur envoie RING_ELECTION(self.pid) à son successeur.

Réception de RING_ELECTION(id) par le processus de pid p :
  - Si id > p   : forwarder tel quel (id reste le candidat).
  - Si id < p   : remplacer par RING_ELECTION(p) (je deviens candidat),
                  et forwarder. Marquer 'participant'.
  - Si id == p  : ce processus a "fait le tour" -> il est élu leader.
                  Il envoie RING_COORDINATOR(p) sur l'anneau.

Réception de RING_COORDINATOR(leader) :
  - Mémoriser le leader. Si je ne suis pas le leader, forwarder. Stop.

Si le successeur est en panne, on saute au suivant (failover anneau).
"""

import time

from message import Message, MessageType
from simulator import BaseProcess, Simulator
from utils import log


HEARTBEAT_INTERVAL = 0.5
HEARTBEAT_TIMEOUT = 1.5


class RingElectionProcess(BaseProcess):
    def __init__(self, pid: int, sim: Simulator, is_leader: bool = False):
        super().__init__(pid, sim)
        self.leader_id = pid if is_leader else None
        self.participant = False
        self.last_heartbeat = time.time()
        self.election_start: float = 0.0
        if is_leader:
            self.set_state("LEADER")

    def successor(self) -> int:
        """Trouve le prochain processus vivant dans l'anneau (saute les pannes)."""
        n = self.sim.num_processes
        nxt = (self.pid + 1) % n
        for _ in range(n):
            if self.sim.alive.get(nxt, False) and nxt != self.pid:
                return nxt
            nxt = (nxt + 1) % n
        return self.pid  # je suis seul

    # ============== boucle principale ==============
    def run(self) -> None:
        last_hb = 0.0
        while self.running:
            if self.crashed:
                time.sleep(0.1)
                continue

            # heartbeat du leader
            if self.leader_id == self.pid and (time.time() - last_hb) > HEARTBEAT_INTERVAL:
                self.sim.broadcast(self.pid, MessageType.HEARTBEAT)
                last_hb = time.time()

            # détection de panne
            if (self.leader_id is not None and self.leader_id != self.pid
                    and (time.time() - self.last_heartbeat) > HEARTBEAT_TIMEOUT
                    and not self.participant):
                log(self.sim.logger, f"P{self.pid}",
                    f"P{self.pid} : timeout leader P{self.leader_id} -> lance élection en anneau")
                self.start_election()

            try:
                msg = self.inbox.get(timeout=0.1)
            except Exception:
                continue
            if msg is None:
                break
            self.handle(msg)

    # ============== élection ==============
    def start_election(self) -> None:
        self.participant = True
        self.election_start = time.time()
        self.set_state("CANDIDATE")
        succ = self.successor()
        log(self.sim.logger, f"P{self.pid}",
            f"P{self.pid} initie l'élection : envoie RING_ELECTION({self.pid}) -> P{succ}")
        self.sim.send(Message(MessageType.RING_ELECTION, self.pid, succ, payload=self.pid))

    # ============== réception ==============
    def handle(self, msg: Message) -> None:
        if msg.msg_type == MessageType.HEARTBEAT:
            self.last_heartbeat = time.time()
            if self.leader_id is None:
                self.leader_id = msg.sender_id
            return

        if msg.msg_type == MessageType.RING_ELECTION:
            cand = msg.payload
            succ = self.successor()

            if cand == self.pid:
                # le message a fait le tour : je suis élu
                duration = time.time() - self.election_start if self.election_start else 0.0
                self.leader_id = self.pid
                self.set_state("LEADER")
                self.participant = False
                self.sim.stats.elected_leader = self.pid
                self.sim.stats.add_duration(duration)
                log(self.sim.logger, "LEADER",
                    f"*** P{self.pid} reçoit son propre ID : élu LEADER (en {duration:.2f}s) ***")
                self.sim.send(Message(MessageType.RING_COORDINATOR, self.pid, succ, payload=self.pid))

            elif cand > self.pid:
                # forwarder le candidat plus fort
                self.participant = True
                log(self.sim.logger, f"P{self.pid}",
                    f"P{self.pid} : RING_ELECTION({cand}) > {self.pid} -> forward à P{succ}")
                self.sim.send(Message(MessageType.RING_ELECTION, self.pid, succ, payload=cand))

            else:  # cand < self.pid
                if not self.participant:
                    self.participant = True
                    self.set_state("CANDIDATE")
                    log(self.sim.logger, f"P{self.pid}",
                        f"P{self.pid} : RING_ELECTION({cand}) < {self.pid} -> remplace par {self.pid} -> P{succ}")
                    self.sim.send(Message(MessageType.RING_ELECTION, self.pid, succ, payload=self.pid))
                else:
                    # déjà participant et on a vu mieux : on ignore
                    log(self.sim.logger, f"P{self.pid}",
                        f"P{self.pid} ignore RING_ELECTION({cand}) (déjà participant avec mieux)")

        elif msg.msg_type == MessageType.RING_COORDINATOR:
            new_leader = msg.payload
            self.leader_id = new_leader
            self.last_heartbeat = time.time()
            self.participant = False
            self.sim.stats.elected_leader = new_leader

            if new_leader == self.pid:
                # l'annonce a fait le tour, on s'arrête
                log(self.sim.logger, "LEADER",
                    f"P{self.pid} : l'annonce COORDINATOR a fait le tour, élection terminée")
            else:
                self.set_state("ACTIVE")
                succ = self.successor()
                log(self.sim.logger, f"P{self.pid}",
                    f"P{self.pid} reconnaît P{new_leader} comme leader -> forward COORDINATOR à P{succ}")
                self.sim.send(Message(MessageType.RING_COORDINATOR, self.pid, succ, payload=new_leader))
