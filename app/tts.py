# -*- coding: utf-8 -*-
"""GPT-SoVITS API 客户端：把一句话用登记过的声音念出来。"""
from __future__ import annotations

import json
import urllib.request

from . import config


def synth(voice, text: str, timeout: int = 300) -> bytes:
    """调用 GPT-SoVITS /tts，返回 wav 字节。"""
    body = json.dumps({
        "text": text,
        "text_lang": voice.prompt_lang or "zh",
        "ref_audio_path": str(voice.ref_audio).replace("\\", "/"),
        "prompt_text": voice.prompt_text,
        "prompt_lang": voice.prompt_lang or "zh",
        "text_split_method": "cut5",
        "batch_size": 1,
        "media_type": "wav",
        "speed_factor": voice.speed_factor,
        "top_k": 15,
        "top_p": 1.0,
        "temperature": 1.0,
        "seed": 42,
        "streaming_mode": False,
        "parallel_infer": True,
        "repetition_penalty": 1.35,
    }).encode("utf-8")
    req = urllib.request.Request(
        config.TTS_BASE.rstrip("/") + "/tts",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
    except Exception as e:
        raise RuntimeError(
            f"TTS 推理失败（请先启动 GPT-SoVITS 推理 API：api_v2.py -a 127.0.0.1 -p 9880）：{e}"
        ) from e
    if not data[:4] == b"RIFF":
        raise RuntimeError("TTS 返回的不是 wav：" + data[:120].decode("utf-8", "ignore"))
    return data
