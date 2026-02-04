from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api.routes_health import router as health
from src.api.routes_rag import router as rag
from src.api.routes_ask import router as ask
from src.api.routes_runs import router as runs
from src.deps import container


app = FastAPI(title="AnswerBoard API", version="0.1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://127.0.2.2:3000",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=86400,
)

app.include_router(health)
app.include_router(rag, prefix="/rag", tags=["rag"])
app.include_router(ask, prefix="/ask", tags=["ask"])
app.include_router(runs, prefix="/runs", tags=["runs"])

@app.on_event("startup")
def _startup_auto_ingest():
    try:
        changed = container.ensure_index_up_to_date()
        if changed:
            print("✅ Auto-ingest: docs changed/missing index → rebuilt index")
        else:
            print("✅ Auto-ingest: index already up-to-date")
    except Exception as e:
        print(f"⚠️ Auto-ingest failed: {e}")
