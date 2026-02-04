from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health():
    return {"ok": True}

@router.get("/")
def root():
    return {"name": "AnswerBoard API", "health": "/health"}
