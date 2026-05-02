from enum import Enum
from dataclasses import dataclass
from typing import Any, Optional

class MessageType(Enum):
    # Ricart-Agrawala
    REQUEST = "REQUEST"
    OK = "OK"
    # Token Ring
    TOKEN = "TOKEN"

@dataclass
class Message:
    msg_type: MessageType
    sender_id: int
    receiver_id: int
    timestamp: int = 0
    payload: Optional[Any] = None
