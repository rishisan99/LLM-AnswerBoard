# src/core/utils/streaming.py

from __future__ import annotations
from dataclasses import dataclass
from queue import Queue
import threading
import time

@dataclass
class StreamEvent:
    model_name: str
    type: str          # "delta" | "done" | "error"
    text: str = ""

def start_stream_thread(model_name: str, stream_iter_fn, out_q: Queue, timeout_s: int = 60):
    def _run():
        t0 = time.perf_counter()
        try:
            it = stream_iter_fn()
            for tok in it:
                if time.perf_counter() - t0 > timeout_s:
                    out_q.put(StreamEvent(model_name, "error", "timeout"))
                    break
                if tok:
                    out_q.put(StreamEvent(model_name, "delta", tok))
        except Exception as e:
            out_q.put(StreamEvent(model_name, "error", str(e)))
        finally:
            out_q.put(StreamEvent(model_name, "done", ""))
    th = threading.Thread(target=_run, daemon=True)
    th.start()
    return th
