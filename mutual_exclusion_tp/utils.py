import logging
from dataclasses import dataclass

class ColoredFormatter(logging.Formatter):
    COLORS = {
        'VOL1': '\033[94m', # BLUE
        'VOL2': '\033[92m', # GREEN
        'VOL3': '\033[93m', # YELLOW
        'SIM': '\033[95m', # MAGENTA
        'CS': '\033[91m', # RED
        'ENDC': '\033[0m'
    }

    def format(self, record):
        log_message = super().format(record)
        pid = getattr(record, 'process_id', None)
        if pid is not None:
            pid_str = f"VOL{pid}"
            color = self.COLORS.get(pid_str, self.COLORS['ENDC'])
            return f"{color}{log_message}{self.COLORS['ENDC']}"

        elif getattr(record, 'is_sim', False):
            return f"{self.COLORS['SIM']}{log_message}{self.COLORS['ENDC']}"
        elif getattr(record, 'is_cs', False):
            return f"{self.COLORS['CS']}{log_message}{self.COLORS['ENDC']}"
        return log_message

def setup_logger():
    logger = logging.getLogger('MutualExclusion')
    logger.setLevel(logging.DEBUG)
    if not logger.handlers:
        ch = logging.StreamHandler()
        ch.setLevel(logging.DEBUG)
        formatter = ColoredFormatter('%(asctime)s - %(message)s', datefmt='%H:%M:%S')
        ch.setFormatter(formatter)
        logger.addHandler(ch)
    return logger

logger = setup_logger()

@dataclass
class Statistics:
    total_messages: int = 0
    waiting_times: list[float] = None
    
    def __post_init__(self):
        if self.waiting_times is None:
            self.waiting_times = []
        
    def add_waiting_time(self, wait_time: float):
        self.waiting_times.append(wait_time)
        
    def get_average_wait(self) -> float:
        if not self.waiting_times: return 0.0
        return sum(self.waiting_times) / len(self.waiting_times)
        
    def get_max_wait(self) -> float:
        if not self.waiting_times: return 0.0
        return max(self.waiting_times)
