"""ClaimMate FastAPI server.

Exposes:
  GET  /              -> static frontend
  GET  /api/health    -> {model_loaded, model_id}
  POST /api/analyze   -> multipart image -> structured letter analysis
  POST /api/draft     -> analysis + user_situation -> response letter
  POST /api/translate -> text + target_language -> translation
  POST /api/legal_aid -> {zip_code, doc_type} -> list of legal aid orgs
  POST /api/calendar  -> {deadlines} -> .ics file
  POST /api/chat      -> {user_message, analysis_context} -> reply (may emit tool calls)

The model is loaded once at startup. All inference is local; no network calls
after the model is downloaded.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import io
import json
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel

from . import prompts, tools
from .gemma_client import GemmaClient, extract_json
from .schemas import (
    Action,
    AnalyzeResponse,
    Deadline,
    DraftRequest,
    DraftResponse,
    LetterAnalysis,
    TranslateRequest,
    TranslateResponse,
)


ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"

MODEL_ID = os.environ.get("CLAIMMATE_MODEL", "mlx-community/gemma-4-e4b-it-4bit")

# Single shared client. MLX operations are thread-affine — every model call
# must run on the same thread that loaded the model, or `mx.async_eval`
# raises "There is no Stream(gpu, 1) in current thread." We pin all MLX work
# to a single-worker ThreadPoolExecutor.
client = GemmaClient(MODEL_ID)
mlx_executor = concurrent.futures.ThreadPoolExecutor(
    max_workers=1, thread_name_prefix="mlx"
)
_load_state = {"status": "pending", "info": {}}


def _load_blocking() -> None:
    try:
        _load_state["status"] = "loading"
        info = client.warmup()
        _load_state["status"] = "ready"
        _load_state["info"] = info
    except Exception as e:
        _load_state["status"] = "error"
        _load_state["info"] = {"error": str(e)}


async def _run_in_mlx(fn):
    """Schedule a callable on the dedicated MLX thread and await its result."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(mlx_executor, fn)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Kick off the load in the MLX thread, but don't await it — /health
    # surfaces progress and the server stays responsive.
    mlx_executor.submit(_load_blocking)
    yield
    mlx_executor.shutdown(wait=False)


app = FastAPI(title="ClaimMate", lifespan=lifespan)


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": _load_state["status"],
        "info": _load_state["info"],
        "model_id": MODEL_ID,
    }


def _require_ready() -> None:
    if _load_state["status"] != "ready":
        raise HTTPException(
            status_code=503,
            detail=f"Model not ready yet (status={_load_state['status']}). "
            "Wait for download/warmup to finish, then retry.",
        )


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(file: UploadFile = File(...)) -> AnalyzeResponse:
    _require_ready()
    raw = await file.read()
    if not raw:
        raise HTTPException(400, "Empty upload")

    try:
        img = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception as e:
        raise HTTPException(400, f"Could not decode image: {e}")

    # Downscale if huge — Gemma 4's vision encoder benefits from reasonable sizes.
    max_side = 1600
    if max(img.size) > max_side:
        scale = max_side / max(img.size)
        new_size = (int(img.size[0] * scale), int(img.size[1] * scale))
        img = img.resize(new_size, Image.LANCZOS)

    result = await _run_in_mlx(
        lambda: client.generate_from_image(
            img, prompts.ANALYZE_LETTER_PROMPT, max_tokens=1500, temperature=0.2
        )
    )

    raw_text = result["text"]
    try:
        parsed = extract_json(raw_text)
        analysis = LetterAnalysis.model_validate(parsed)
    except Exception as e:
        # Fall back: surface raw text so the UI can still render something useful.
        analysis = LetterAnalysis(
            doc_type="other",
            summary=f"Could not parse structured output. Raw model output preserved.",
            one_line="The model returned unstructured text — see raw output.",
            confidence=0.0,
        )

    return AnalyzeResponse(
        analysis=analysis,
        perf={
            "wall_s": result["wall_s"],
            "generation_tokens": result["generation_tokens"],
            "prompt_tokens": result["prompt_tokens"],
            "generation_tps": result["generation_tps"],
        },
        raw_model_output=raw_text,
    )


@app.post("/api/draft", response_model=DraftResponse)
async def draft(req: DraftRequest) -> DraftResponse:
    _require_ready()
    analysis_json = req.analysis.model_dump_json(indent=2)
    user_prompt = (
        f"{prompts.DRAFT_RESPONSE_PROMPT}\n\n"
        f"LETTER ANALYSIS (JSON):\n{analysis_json}\n\n"
        f"USER'S SITUATION (their own words):\n{req.user_situation}\n\n"
        "Draft the response letter now."
    )
    result = await _run_in_mlx(
        lambda: client.generate_text(user_prompt, max_tokens=400, temperature=0.4)
    )
    return DraftResponse(
        letter=result["text"].strip(),
        perf={
            "wall_s": result["wall_s"],
            "generation_tokens": result["generation_tokens"],
            "generation_tps": result["generation_tps"],
        },
    )


@app.post("/api/translate", response_model=TranslateResponse)
async def translate(req: TranslateRequest) -> TranslateResponse:
    _require_ready()
    user_prompt = prompts.TRANSLATE_PROMPT_TEMPLATE.format(
        target_language=req.target_language, text=req.text
    )
    result = await _run_in_mlx(
        lambda: client.generate_text(user_prompt, max_tokens=600, temperature=0.2)
    )
    return TranslateResponse(
        translation=result["text"].strip(),
        perf={
            "wall_s": result["wall_s"],
            "generation_tokens": result["generation_tokens"],
            "generation_tps": result["generation_tps"],
        },
    )


class LegalAidRequest(BaseModel):
    zip_code: str
    doc_type: str = "other"


@app.post("/api/legal_aid")
async def legal_aid(req: LegalAidRequest) -> dict:
    orgs = tools.find_legal_aid(req.zip_code, req.doc_type, limit=5)
    state = tools.zip_to_state(req.zip_code)
    return {"state": state, "orgs": orgs}


class CalendarRequest(BaseModel):
    deadlines: list[Deadline]
    doc_type: str = "letter"


@app.post("/api/calendar")
async def calendar(req: CalendarRequest):
    ics = tools.export_calendar(
        [d.model_dump() for d in req.deadlines], doc_type=req.doc_type
    )
    return Response(
        content=ics,
        media_type="text/calendar",
        headers={"Content-Disposition": 'attachment; filename="claimmate.ics"'},
    )


# ---------- static frontend ----------

@app.get("/")
async def index() -> FileResponse:
    return FileResponse(FRONTEND / "index.html")


if FRONTEND.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND)), name="static")
