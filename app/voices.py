# -*- coding: utf-8 -*-
"""声音登记表：data/voices/<id>/ 下放 voice.json + consent.json + ref.wav。"""
from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import config, consent as consent_mod


@dataclass
class Voice:
    id: str
    display_name: str
    subject_status: str
    ref_audio: Path
    prompt_text: str
    prompt_lang: str = "zh"
    speed_factor: float = 1.0
    persona: str = ""


def voice_dir(vid: str) -> Path:
    return config.VOICES_DIR / vid


def _load(vid: str) -> Voice:
    d = voice_dir(vid)
    vf = d / "voice.json"
    if not vf.exists():
        raise FileNotFoundError(f"voice not found: {vid}")
    meta = json.loads(vf.read_text(encoding="utf-8"))
    consent = consent_mod.load_consent(d)  # 不合法直接抛 ConsentError
    ref = d / str(meta.get("ref_audio", "ref.wav"))
    if not ref.exists():
        raise FileNotFoundError(f"参考音频不存在：{ref}")
    if not str(meta.get("prompt_text", "")).strip():
        raise ValueError("voice.json 缺少 prompt_text（参考音频对应原话）")
    return Voice(
        id=vid,
        display_name=str(meta.get("display_name") or consent["subject_name"]),
        subject_status=str(consent["subject_status"]),
        ref_audio=ref,
        prompt_text=str(meta["prompt_text"]),
        prompt_lang=str(meta.get("prompt_lang", "zh")),
        speed_factor=float(meta.get("speed_factor", 1.0)),
        persona=str(meta.get("persona", "")),
    )


def get_voice(vid: str) -> Voice:
    if not vid or "/" in vid or "\\" in vid or ".." in vid:
        raise FileNotFoundError("invalid voice id")
    return _load(vid)


def list_voices() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not config.VOICES_DIR.exists():
        return out
    for d in sorted(config.VOICES_DIR.iterdir()):
        if not d.is_dir() or not (d / "voice.json").exists():
            continue
        try:
            v = _load(d.name)
        except Exception as e:  # 未通过授权校验的声音不出现在列表里
            out.append({"id": d.name, "available": False, "reason": str(e)})
            continue
        out.append({
            "id": v.id,
            "display_name": v.display_name,
            "subject_status": v.subject_status,
            "available": True,
            "ai_generated": True,
        })
    return out


def register_voice(
    vid: str,
    display_name: str,
    ref_audio: str | Path,
    prompt_text: str,
    consent_path: str | Path,
    *,
    persona: str = "",
    prompt_lang: str = "zh",
    speed_factor: float = 1.0,
) -> Path:
    """登记一个声音：复制参考音频与授权文件，校验通过才落盘。"""
    src_ref = Path(ref_audio)
    src_consent = Path(consent_path)
    if not src_ref.exists():
        raise FileNotFoundError(f"参考音频不存在：{src_ref}")
    if not src_consent.exists():
        raise FileNotFoundError(f"授权文件不存在：{src_consent}")
    if src_ref.stat().st_size < 5_000:
        raise ValueError("参考音频太短（至少 5~10 秒清晰人声）")

    consent = json.loads(src_consent.read_text(encoding="utf-8"))

    # 先在临时目录里做完整校验（不通过就不落盘、不留脏目录）
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        shutil.copy2(src_consent, tdir / "consent.json")
        doc = str(consent.get("consent_doc", "")).strip()
        if doc:
            dp = Path(doc)
            cand = tdir / Path(doc).name
            if dp.exists():
                shutil.copy2(dp, cand)
            elif not dp.is_absolute() and (src_consent.parent / doc).exists():
                shutil.copy2(src_consent.parent / doc, cand)
                consent["consent_doc"] = Path(doc).name
            else:
                raise FileNotFoundError(f"授权说明文件不存在：{doc}")
        consent_mod.validate_consent(consent, tdir)

    d = voice_dir(vid)
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_ref, d / ("ref" + src_ref.suffix.lower()))
    (d / "consent.json").write_text(
        json.dumps(consent, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    doc = str(consent.get("consent_doc", "")).strip()
    if doc:
        src_doc = Path(doc)
        if not src_doc.exists() and (src_consent.parent / doc).exists():
            src_doc = src_consent.parent / doc
        if src_doc.exists() and src_doc.resolve() != (d / Path(doc).name).resolve():
            shutil.copy2(src_doc, d / Path(doc).name)

    (d / "voice.json").write_text(
        json.dumps({
            "id": vid,
            "display_name": display_name,
            "ref_audio": "ref" + src_ref.suffix.lower(),
            "prompt_text": prompt_text,
            "prompt_lang": prompt_lang,
            "speed_factor": speed_factor,
            "persona": persona,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return d
