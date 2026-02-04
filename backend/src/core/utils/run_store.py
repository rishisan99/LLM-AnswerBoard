# src/core/utils/run_store.py

import os, json
from typing import Optional, Dict, Any, List

class RunStore:
    def __init__(self, path: str = "data/runs.jsonl"):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.exists(self.path):
            open(self.path, "w", encoding="utf-8").close()

    def append(self, record: Dict[str, Any]) -> None:
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def list_last(self, n: int) -> List[Dict[str, Any]]:
        rows = []
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
        return rows[-n:][::-1]

    def get_by_id(self, run_id: str) -> Optional[Dict[str, Any]]:
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("run_id") == run_id:
                    return r
        return None
