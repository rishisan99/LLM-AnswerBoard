# src/core/utils/time.py

import time, datetime as dt

def now_iso_utc() -> str:
    return dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"

def ms(t0: float) -> int:
    return int((time.time() - t0) * 1000)
