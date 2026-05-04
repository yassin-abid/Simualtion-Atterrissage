"""
Logger coloré + collecte des statistiques (nb messages, temps d'élection).
"""

import logging
from dataclasses import dataclass, field
from typing import List


# ----- Couleurs ANSI -----
RESET = "\033[0m"
COLORS = {
    "P0": "\033[94m",   # bleu
    "P1": "\033[92m",   # vert
    "P2": "\033[93m",   # jaune
    "P3": "\033[95m",   # magenta
    "P4": "\033[96m",   # cyan
    "P5": "\033[91m",   # rouge clair
    "SIM": "\033[1;37m",  # blanc gras
    "LEADER": "\033[1;33m",  # jaune gras (couronne)
    "FAIL": "\033[1;31m",    # rouge gras
}


class ColoredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        tag = getattr(record, "tag", None)
        if tag and tag in COLORS:
            return f"{COLORS[tag]}{msg}{RESET}"
        return msg


def setup_logger(name: str = "Election") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    h = logging.StreamHandler()
    h.setFormatter(ColoredFormatter("%(asctime)s | %(message)s", "%H:%M:%S"))
    logger.addHandler(h)
    logger.propagate = False
    return logger


def log(logger: logging.Logger, tag: str, msg: str) -> None:
    """Helper qui pose le tag pour la couleur."""
    logger.info(msg, extra={"tag": tag})


# ----- Statistiques -----
@dataclass
class Statistics:
    total_messages: int = 0
    election_durations: List[float] = field(default_factory=list)
    elected_leader: int = -1
    messages_per_type: dict = field(default_factory=dict)

    def count_message(self, msg_type: str) -> None:
        self.total_messages += 1
        self.messages_per_type[msg_type] = self.messages_per_type.get(msg_type, 0) + 1

    def add_duration(self, d: float) -> None:
        self.election_durations.append(d)

    def summary(self) -> str:
        avg = sum(self.election_durations) / len(self.election_durations) if self.election_durations else 0.0
        lines = [
            "============== RÉSULTATS ==============",
            f"Leader élu          : P{self.elected_leader}",
            f"Messages échangés   : {self.total_messages}",
            f"  par type          : {self.messages_per_type}",
            f"Durée d'élection    : {avg:.3f} s",
            "=======================================",
        ]
        return "\n".join(lines)
