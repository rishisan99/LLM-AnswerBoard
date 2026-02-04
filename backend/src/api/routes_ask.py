from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from src.deps import container
from src.services.sse import sse
from src.core.components.ui.ask_runner import ask
from typing import Optional

router = APIRouter()


class AskIn(BaseModel):
    question: str
    rag_enabled: bool = False
    top_k: int = 5
    temperature: float = 0.2
    max_tokens: int = 700
    manual_context: Optional[str] = None


@router.post("/stream")
def stream(inp: AskIn):
    def gen():
        r = container.get_retriever()

        last = {"a": "", "b": "", "c": "", "judge_progress": "", "citations": "", "debug": "", "run_id": None}
        final_sent = False

        for a,b,c,v,cites,dbg,run_id in ask(
            container.cfg, container.api, container.store, r,
            inp.question, inp.rag_enabled, inp.top_k,
            inp.temperature, inp.max_tokens,
            inp.manual_context,  
        ):

            payload = {}

            # stream model outputs
            if a is not None and a != last["a"]:
                last["a"] = a
                payload["a"] = a
            if b is not None and b != last["b"]:
                last["b"] = b
                payload["b"] = b
            if c is not None and c != last["c"]:
                last["c"] = c
                payload["c"] = c

            # stream judge progress always (may change)
            if v is not None and v != last["judge_progress"]:
                last["judge_progress"] = v
                payload["judge_progress"] = v

            # stream citations/debug as they change (optional)
            if cites is not None and cites != last["citations"]:
                last["citations"] = cites
                payload["citations"] = cites
            if dbg is not None and dbg != last["debug"]:
                last["debug"] = dbg
                payload["debug"] = dbg

            if run_id and run_id != last["run_id"]:
                last["run_id"] = run_id
                payload["run_id"] = run_id

            # detect and lock final verdict once
            if (not final_sent) and isinstance(v, str):
                v_str = v.strip()
                # choose ONE rule for "final" detection:
                if v_str.lower().startswith("chosen:") or "the best answer is" in v_str.lower():
                    payload["verdict_final"] = v_str
                    final_sent = True

            if payload:
                yield sse("update", payload)

        yield sse("done", {"ok": True})

    return StreamingResponse(gen(), media_type="text/event-stream")
