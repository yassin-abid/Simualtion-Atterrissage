"""
Définition des messages échangés entre les processus (avions) pendant
les algorithmes d'élection.

Thème : une formation d'avions vole en groupe. Le leader (avion-pilote)
peut tomber en panne ; les autres doivent élire un nouveau leader.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class MessageType(Enum):
    # Surveillance du leader
    HEARTBEAT = "HEARTBEAT"          # le leader signale qu'il est vivant

    # Bully algorithm
    ELECTION = "ELECTION"            # je lance / participe à une élection
    OK = "OK"                        # un processus de plus haut ID répond "je suis vivant"
    COORDINATOR = "COORDINATOR"      # annonce du nouveau leader

    # Ring election (Chang-Roberts)
    RING_ELECTION = "RING_ELECTION"  # message qui circule avec le plus grand ID vu
    RING_COORDINATOR = "RING_COORDINATOR"  # annonce finale qui fait le tour


@dataclass
class Message:
    msg_type: MessageType
    sender_id: int
    receiver_id: int
    payload: Any = None              # ex. ID candidat, ID leader élu
    timestamp: float = 0.0           # date d'envoi (pour la visualisation)
    extra: Optional[dict] = field(default_factory=dict)

    def short(self) -> str:
        """Représentation compacte pour les logs."""
        p = f" payload={self.payload}" if self.payload is not None else ""
        return f"[{self.msg_type.value}] P{self.sender_id} -> P{self.receiver_id}{p}"
