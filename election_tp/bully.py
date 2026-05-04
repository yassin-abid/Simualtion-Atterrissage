"""
Algorithme du Bully (Garcia-Molina, 1982)

Idée :
  Quand un processus P remarque que le coordinateur est tombé,
  il déclenche une élection :

   1. P envoie ELECTION à tous les processus d'ID strictement supérieur.
   2. Si aucun ne répond -> P se proclame leader, broadcast COORDINATOR.
   3. Si au moins un répond OK -> P abandonne, attend qu'un autre annonce.
   4. Tout processus recevant ELECTION d'un ID inférieur :
        - répond OK à l'expéditeur,
        - démarre lui-même une élection (s'il n'en mène pas déjà une).

Détection de panne : on utilise des HEARTBEAT envoyés périodiquement par
le leader. Si un suiveur n'en reçoit pas pendant HEARTBEAT_TIMEOUT, il
considère le leader comme mort.
"""

import threading
import time

from message import Message, MessageType
from simulator import BaseProcess, Simulator
from utils import log


HEARTBEAT_INTERVAL = 0.4   # le leader envoie un heartbeat toutes les 0.4s
HEARTBEAT_TIMEOUT = 1.2    # un suiveur attend max 1.2s avant de douter
ELECTION_TIMEOUT = 1.0     # délai pour recevoir des OK après ELECTION


class BullyProcess(BaseProcess):
    def __init__(self, pid: int, sim: Simulator, is_leader: bool = False):
        super().__init__(pid, sim)
        self.leader_id = pid if is_leader else None
        self.in_election = False
        self.got_ok = False
        self.last_heartbeat = time.time()
        self.election_start: float = 0.0

        if is_leader:
            self.set_state("LEADER")

    # ============== boucle principale ==============
    def run(self) -> None:
        last_hb_sent = 0.0
        while self.running:
            if self.crashed:
                # Le processus est en panne : on ne fait plus rien.
                time.sleep(0.1)
                continue

            # 1. Si je suis leader, j'envoie des heartbeats périodiques.
            if self.leader_id == self.pid and (time.time() - last_hb_sent) > HEARTBEAT_INTERVAL:
                self.sim.broadcast(self.pid, MessageType.HEARTBEAT)
                last_hb_sent = time.time()

            # 2. Détection de panne du leader.
            if (self.leader_id is not None and self.leader_id != self.pid
                    and (time.time() - self.last_heartbeat) > HEARTBEAT_TIMEOUT
                    and not self.in_election):
                log(self.sim.logger, f"P{self.pid}",
                    f"P{self.pid} : timeout ! plus de heartbeat du leader P{self.leader_id} -> élection")
                self.start_election()

            # 3. Traiter les messages reçus (non bloquant).
            try:
                msg = self.inbox.get(timeout=0.1)
            except Exception:
                continue
            if msg is None:
                break
            self.handle(msg)

    # ============== logique d'élection ==============
    def start_election(self) -> None:
        self.in_election = True
        self.got_ok = False
        self.election_start = time.time()
        self.set_state("CANDIDATE")
        log(self.sim.logger, f"P{self.pid}",
            f"P{self.pid} démarre une élection (envoie ELECTION aux IDs > {self.pid})")

        n = self.sim.broadcast(self.pid, MessageType.ELECTION, only_higher=True)

        # Si je suis déjà l'ID le plus haut, je gagne immédiatement.
        if n == 0:
            self.win_election()
            return

        # Sinon, j'attends ELECTION_TIMEOUT pour voir si un OK arrive.
        threading.Timer(ELECTION_TIMEOUT, self._election_timeout).start()

    def _election_timeout(self) -> None:
        if self.crashed or not self.in_election:
            return
        if not self.got_ok:
            # Personne de plus haut n'a répondu -> je gagne.
            self.win_election()
        # Sinon, on attend simplement le COORDINATOR d'un plus haut.

    def win_election(self) -> None:
        self.in_election = False
        self.leader_id = self.pid
        self.set_state("LEADER")
        duration = time.time() - self.election_start if self.election_start else 0.0
        self.sim.stats.add_duration(duration)
        self.sim.stats.elected_leader = self.pid
        log(self.sim.logger, "LEADER",
            f"*** P{self.pid} se proclame LEADER (en {duration:.2f}s) ***")
        self.sim.broadcast(self.pid, MessageType.COORDINATOR, payload=self.pid)

    # ============== réception ==============
    def handle(self, msg: Message) -> None:
        if msg.msg_type == MessageType.HEARTBEAT:
            self.last_heartbeat = time.time()
            # un suiveur apprend l'ID du leader via les heartbeats
            if self.leader_id is None:
                self.leader_id = msg.sender_id

        elif msg.msg_type == MessageType.ELECTION:
            # Quelqu'un de plus petit me défie : je réponds OK et lance la mienne.
            log(self.sim.logger, f"P{self.pid}",
                f"P{self.pid} reçoit ELECTION de P{msg.sender_id} -> répond OK")
            self.sim.send(Message(MessageType.OK, self.pid, msg.sender_id))
            if not self.in_election:
                self.start_election()

        elif msg.msg_type == MessageType.OK:
            # Un plus grand est vivant : j'abandonne ma candidature.
            self.got_ok = True
            log(self.sim.logger, f"P{self.pid}",
                f"P{self.pid} reçoit OK de P{msg.sender_id} -> abandonne sa candidature")
            self.set_state("ACTIVE")

        elif msg.msg_type == MessageType.COORDINATOR:
            self.in_election = False
            self.leader_id = msg.payload
            self.last_heartbeat = time.time()
            self.set_state("LEADER" if self.leader_id == self.pid else "ACTIVE")
            self.sim.stats.elected_leader = self.leader_id
            log(self.sim.logger, f"P{self.pid}",
                f"P{self.pid} reconnaît P{self.leader_id} comme nouveau leader")
