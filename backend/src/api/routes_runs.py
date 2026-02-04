from fastapi import APIRouter
from src.deps.container import store

router = APIRouter()

@router.get("")
def list_runs(limit: int = 20):
    runs = store.list_last(limit)
    return [{"run_id": r["run_id"], "created_at": r["created_at"], "question": r["question"]} for r in runs]

@router.get("/{run_id}")
def get_run(run_id: str):
    return store.get_by_id(run_id) or {}
