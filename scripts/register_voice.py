# -*- coding: utf-8 -*-
"""登记一个声音（必须通过授权校验）。

例子（本人授权，用来给自己的视频配音）:
  python scripts/register_voice.py --id myvoice --name "我" ^
      --ref voice_samples/ref.wav --prompt-text "参考音频里说的那句话" ^
      --consent examples/consent.self.json --persona "语速快，爱用短句"

例子（纪念已故亲人，需直系亲属授权）:
  python scripts/register_voice.py --id grandma --name "奶奶" ^
      --ref voice_samples/grandma.wav --prompt-text "参考音频里说的那句话" ^
      --consent voice_samples/consent.grandma.json --persona "说话慢，爱叫囡囡"
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import voices  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="登记声音（需通过授权校验）")
    ap.add_argument("--id", required=True, help="声音 ID（英文/数字，用作目录名）")
    ap.add_argument("--name", required=True, help="显示名称")
    ap.add_argument("--ref", required=True, help="参考音频（5~15 秒清晰人声）")
    ap.add_argument("--prompt-text", required=True, help="参考音频里说的原话")
    ap.add_argument("--consent", required=True, help="授权文件 consent.json")
    ap.add_argument("--persona", default="", help="说话风格描述（可选）")
    ap.add_argument("--speed", type=float, default=1.0)
    args = ap.parse_args()
    try:
        d = voices.register_voice(
            args.id, args.name, args.ref, args.prompt_text, args.consent,
            persona=args.persona, speed_factor=args.speed,
        )
    except Exception as e:
        print(f"[未通过] {e}")
        sys.exit(1)
    print(f"[已登记] {d}")


if __name__ == "__main__":
    main()
