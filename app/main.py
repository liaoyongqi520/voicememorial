# -*- coding: utf-8 -*-
"""VoiceMemorial API + Web 服务。

启动:
  uvicorn app.main:app --host 127.0.0.1 --port 8765
或双击 scripts/start_server.bat

接口:
  GET  /health
  GET  /api/voices
  POST /api/chat     {"voice_id": "...", "message": "...", "history": [...]}
  POST /api/tts      {"voice_id": "...", "text": "..."}
  GET  /api/audio/{name}
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import config, consent as consent_mod, llm, persona, tts as tts_mod, voices as voices_mod

AI_DISCLOSURE = {
    "ai_generated": True,
    "label": "AI 合成声音",
    "text": "本回复内容与语音均由 AI 合成，并非真人。",
}

app = FastAPI(title="VoiceMemorial", version="0.1.0", description="有授权的 AI 声音纪念与陪伴")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

WEB_DIR = config.ROOT / "web"
OUT_DIR = config.OUT_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)


class ChatReq(BaseModel):
    voice_id: str
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[dict[str, str]] = Field(default_factory=list)


class TtsReq(BaseModel):
    voice_id: str
    text: str = Field(..., min_length=1, max_length=2000)


def _voice_or_400(vid: str):
    try:
        return voices_mod.get_voice(vid)
    except consent_mod.ConsentError as e:
        raise HTTPException(status_code=403, detail=f"授权校验未通过：{e}")
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


def _save_wav(data: bytes) -> str:
    name = uuid.uuid4().hex + ".wav"
    (OUT_DIR / name).write_bytes(data)
    return name


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "llm_mode": "llm" if config.LLM_API_KEY else "demo",
        "llm_model": config.LLM_MODEL if config.LLM_API_KEY else None,
        "tts_base": config.TTS_BASE,
        "spoken_disclosure": config.SPOKEN_DISCLOSURE,
        "ai_disclosure": AI_DISCLOSURE,
    }


@app.get("/api/voices")
def api_voices() -> dict[str, Any]:
    return {"voices": voices_mod.list_voices(), "ai_disclosure": AI_DISCLOSURE}


@app.post("/api/chat")
def api_chat(req: ChatReq) -> JSONResponse:
    voice = _voice_or_400(req.voice_id)
    history = [
        {"role": str(h.get("role")), "content": str(h.get("content"))}
        for h in req.history[-12:]
        if h.get("role") in ("user", "assistant") and h.get("content")
    ]
    messages = [{"role": "system", "content": persona.build_system_prompt(voice)}]
    messages += history
    messages.append({"role": "user", "content": req.message})

    try:
        reply, provider = llm.chat(messages)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    first_turn = not any(m["role"] == "assistant" for m in history)
    spoken = reply
    if config.SPOKEN_DISCLOSURE and first_turn:
        spoken = "这是一段AI合成的纪念声音。" + reply
    try:
        wav = tts_mod.synth(voice, spoken)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    name = _save_wav(wav)
    return JSONResponse({
        "reply": reply,
        "audio_url": f"/api/audio/{name}",
        "provider": provider,
        "voice_id": voice.id,
        "ai_disclosure": AI_DISCLOSURE,
    })


@app.post("/api/tts")
def api_tts(req: TtsReq) -> JSONResponse:
    voice = _voice_or_400(req.voice_id)
    try:
        wav = tts_mod.synth(voice, req.text)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    name = _save_wav(wav)
    return JSONResponse({"audio_url": f"/api/audio/{name}", "ai_disclosure": AI_DISCLOSURE})


@app.get("/api/audio/{name}")
def api_audio(name: str):
    if "/" in name or "\\" in name or ".." in name or not name.endswith(".wav"):
        raise HTTPException(status_code=400, detail="invalid name")
    p = OUT_DIR / name
    if not p.exists():
        raise HTTPException(status_code=404, detail="not found")
    return FileResponse(str(p), media_type="audio/wav")


if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
