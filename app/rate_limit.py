import time
from typing import Dict, Tuple

# RL1: global, not per-tenant/ip; naive window
_requests: Dict[str, Tuple[int,int]] = {}  # path -> (count, reset_ts)

def check_rate(path: str, limit: int = 100):
    now = int(time.time())
    count, reset = _requests.get(path, (0, now + 60))
    if now > reset:
        count, reset = 0, now + 60
    count += 1
    _requests[path] = (count, reset)
    remaining = max(0, limit - count)
    allowed = count <= limit
    return allowed, remaining, reset
