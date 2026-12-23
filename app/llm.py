# -*- coding: utf-8 -*-
"""OpenAI 兼容的对话接口：DeepSeek / 豆包（火山方舟）/ 通义 / 本地 Ollama 均可。

只需设置环境变量：
  VM_LLM_BASE_URL=https://ark.cn-beijing.volces.com/api/v3   # 豆包示例
  VM_LLM_API_KEY=...
  VM_LLM_MODEL=...
未配置 Key 时进入 demo 模式，返回固定示例回复（仍可测通 TTS 链路）。
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from . import config

DEMO_REPLY = "这是演示模式，还没配置大模型密钥，所以这句是固定示例。配好密钥后，我就会按人设正常回你了。"


def chat(messages: list[dict]) -> tuple[str, str]:
    """返回 (回复文本, provider)。"""
    if not config.LLM_API_KEY:
        return DEMO_REPLY, "demo"
    url = config.LLM_BASE_URL.rstrip("/") + "/chat/completions"
    body = json.dumps({
        "model": config.LLM_MODEL,
        "messages": messages,
        "temperature": 0.8,
        "max_tokens": 200,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.LLM_API_KEY}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:300]
        raise RuntimeError(f"LLM 接口错误 {e.code}: {detail}") from e
    except Exception as e:
        raise RuntimeError(f"LLM 接口请求失败: {e}") from e
    text = data["choices"][0]["message"]["content"].strip()
    return text, f"llm:{config.LLM_MODEL}"
