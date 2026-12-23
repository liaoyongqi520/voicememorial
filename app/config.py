# -*- coding: utf-8 -*-
"""VoiceMemorial 配置（全部走环境变量，默认值适合本机体验）。"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 有 .env 就自动加载（python-dotenv 为可选依赖；已存在的环境变量优先）
try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
except Exception:
    pass

DATA_DIR = Path(os.getenv("VM_DATA_DIR", str(ROOT / "data")))
VOICES_DIR = DATA_DIR / "voices"
OUT_DIR = DATA_DIR / "out"
BLOCKLIST_FILE = DATA_DIR / "blocklist.txt"

# OpenAI 兼容的大模型接口：DeepSeek / 豆包（火山方舟）/ 通义 / Ollama 均可用
LLM_BASE_URL = os.getenv("VM_LLM_BASE_URL", "https://api.deepseek.com/v1")
LLM_API_KEY = os.getenv("VM_LLM_API_KEY", "")
LLM_MODEL = os.getenv("VM_LLM_MODEL", "deepseek-chat")

# 本机 GPT-SoVITS 推理 API
TTS_BASE = os.getenv("VM_TTS_BASE", "http://127.0.0.1:9880")

# 可选：写操作管理员口令（为空则不校验，仅建议本机使用）
ADMIN_TOKEN = os.getenv("VM_ADMIN_TOKEN", "")

# 是否在首次语音回复前加一句“这是一段 AI 合成的纪念声音”（合规提示）
SPOKEN_DISCLOSURE = os.getenv("VM_SPOKEN_DISCLOSURE", "1") != "0"

SERVER_HOST = os.getenv("VM_HOST", "127.0.0.1")
SERVER_PORT = int(os.getenv("VM_PORT", "8765"))
