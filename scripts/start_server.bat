@echo off
chcp 65001 >nul
cd /d "%~dp0.."
if exist ".env" (
  for /f "usebackq eol=# tokens=1,* delims==" %%a in (".env") do set "%%a=%%b"
)
if "%VM_LLM_API_KEY%"=="" (
  echo [提示] 未配置 VM_LLM_API_KEY，当前为 demo 模式（固定示例回复）。
)
echo 启动 VoiceMemorial: http://127.0.0.1:8765
echo 需要先在 GPT-SoVITS 目录运行 api_v2.py（默认 127.0.0.1:9880）启动语音推理服务。
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
pause
