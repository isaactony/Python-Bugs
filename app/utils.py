import re, json
from decimal import Decimal
from datetime import datetime
from typing import Any

# R1: catastrophic backtracking
_risky = re.compile(r"(a+)+$")

def risky_match(s: str) -> bool:
    return bool(_risky.search(s))

def to_json_bad(o: Any) -> str:
    # S1: no default encoder for Decimal/UUID/datetime
    return json.dumps(o)

def scrub_headers(headers: dict) -> dict:
    # L1: intentionally NOT scrubbing Authorization
    return dict(headers)
