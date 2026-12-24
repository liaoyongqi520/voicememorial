# VoiceMemorial（声音纪念）

> **用 AI 生成前任、挚友、离去亲人的声音，陪自己说说话**——但每一位都必须经本人或直系亲属授权。GPT-SoVITS 声音克隆 + 任意 OpenAI 兼容大模型，本地运行，AI 合成全程标识。

用 [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) 克隆**已获本人或直系亲属授权**的声音，接入任意 OpenAI 兼容大模型（DeepSeek / 豆包方舟 / 通义 / Ollama），做成一个本地运行的「AI 声音纪念 / 陪伴」Web 与 API 服务。

> 合规优先：这不是一个"随便克隆谁"的工具。**在世者仅限本人授权；已故者需直系亲属授权并附说明文件；公众人物/角色禁入；所有输出标注 "AI 合成"。** 详见 [docs/伦理与合规.md](docs/伦理与合规.md)。

## 它能做什么

- 选择已登记的声音，在网页里聊天，对方用「TA 的语气 + 声音」回复
- 首次语音自动加一句「这是一段 AI 合成的纪念声音」的播报提示
- 每条回复带 `ai_disclosure` 字段与界面角标，问「你是不是 AI」会如实说明
- 提供 HTTP API，方便接入自己的 App / 小程序 / 机器人
- 语音推理全部在本机，录音与生成音频不上传第三方（只有文字对话发给你自己配置的 LLM）

## 架构

```
浏览器 / 你的 App
      │  POST /api/chat  {voice_id, message, history}
      ▼
voicememorial (FastAPI :8765)
      ├─ 授权校验 consent.py ── 不通过 → 403（拒绝生成）
      ├─ 人设提示词 persona.py（含"必须承认是 AI"约束）
      ├─ 大模型 llm.py → DeepSeek / 豆包方舟 / 通义 / Ollama（OpenAI 兼容）
      └─ 语音合成 tts.py → GPT-SoVITS API (127.0.0.1:9880)
                                    └─ data/voices/<id>/ref.wav 参考音频
```

## 快速开始

### 1. 先备好 GPT-SoVITS

- 按 [GPT-SoVITS 官方文档](https://github.com/RVC-Boss/GPT-SoVITS) 部署一份能跑推理的本地环境，假设装在 `GPT-SoVITS/` 目录
- 启动推理 API：双击其 `start_api.bat`，或在该目录执行 `python api_v2.py -a 127.0.0.1 -p 9880 -c GPT_SoVITS/configs/tts_infer.yaml`，等约 1 分钟加载完成
- 4GB 显存建议只开这个服务；跑不动就用 CPU 或换 v2 底模

### 2. 配环境

```bash
cd voicememorial
pip install -r requirements.txt
```

### 3. 配大模型（可选，不配也能用 demo 模式测通链路）

复制 `.env.example` 为 `.env`，按注释填写任一家的 `VM_LLM_BASE_URL / VM_LLM_API_KEY / VM_LLM_MODEL`。
DeepSeek、豆包（火山方舟）、通义千问都提供 OpenAI 兼容接口；本地 Ollama 填 `http://127.0.0.1:11434/v1` 即可。

### 4. 登记一个声音（必须过授权校验）

```bat
:: 本人授权（给自己的视频配音）
python scripts\register_voice.py --id myvoice --name "我" ^
  --ref voice_samples\ref.wav --prompt-text "参考音频里说的那句话" ^
  --consent examples\consent.self.json --persona "语速快，爱用短句"

:: 纪念已故亲人（需直系亲属授权）
python scripts\register_voice.py --id grandma --name "奶奶" ^
  --ref voice_samples\grandma.wav --prompt-text "参考音频里说的那句话" ^
  --consent voice_samples\consent.grandma.json --persona "说话慢，爱叫囡囡"
```

录音要求：安静环境、3~10 秒（建议 5~8 秒）清晰单一说话人、不要特效/配乐、首尾不要长段留白，参考文本必须与录音逐字一致（标点可忽略，字不能错）。
已故亲人授权参考 `examples/consent.deceased.json` + `examples/authorization.txt`（授权人签名、注明日期，文件与 consent.json 放同一目录）。

### 5. 启动服务

```bat
scripts\start_server.bat
:: 或
set VM_LLM_API_KEY=你的key
uvicorn app.main:app --host 127.0.0.1 --port 8765
```

打开 http://127.0.0.1:8765 即可聊天试听。

## API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 服务状态、LLM 是否已配置 |
| GET | `/api/voices` | 已登记且通过授权校验的声音列表 |
| POST | `/api/chat` | `{"voice_id":"grandma","message":"奶奶我想你了","history":[]}` → `{reply, audio_url, ai_disclosure}` |
| POST | `/api/tts` | `{"voice_id":"grandma","text":"..."}` → `{audio_url}` |
| GET | `/api/audio/{name}` | 取生成的 wav |

```bash
curl -X POST http://127.0.0.1:8765/api/chat -H "Content-Type: application/json" \
  -d '{"voice_id":"grandma","message":"奶奶，我今天吃饭了","history":[]}'
```

## 关于"替换豆包声音"

不要改豆包 App 的安装包或替换它的语音资源——那属于篡改第三方软件、违反其用户协议，且应用商店审核通不过。
这个项目用**官方开放接口**达到同样目的：豆包（火山方舟）提供 OpenAI 兼容的文本对话接口，让大模型负责"想说什么"，GPT-SoVITS 负责"用谁的声音说"，你的界面/小程序负责展示与播放。

## 伦理底线（写进了代码）

1. 在世的人只认本人授权，`grantor_relation` 非 `self` 直接 403——**前任、挚友、朋友、同事若未本人授权（含你单方面代授权）一律拒绝；本人自愿授权可以**
2. 已故者需配偶/子女/父母/兄弟姐妹/孙辈/遗产管理人授权，且授权说明文件真实存在
3. 公众人物/影视角色黑名单（`data/blocklist.txt`，自己补充）
4. 授权说明出现"冒充/欺骗/诈骗/骚扰/前任"等关键词直接拒绝
5. 每条回复带 `ai_disclosure`，界面常驻「AI 合成 · 非真人」提示
6. 首次语音自动播报「这是一段 AI 合成的纪念声音」
7. 人设提示词强制：被问是否为真人必须坦白；不承诺"真实陪着你"；重大决定劝与家人/专业人士商量；自伤倾向引导拨打心理援助热线 12356

## 目录

```
voicememorial/
├─ app/                 # FastAPI 服务：config consent voices persona llm tts main
├─ web/index.html       # 聊天界面（单文件，零依赖）
├─ scripts/             # register_voice.py 登记声音；start_server.bat 启动
├─ examples/            # 授权文件与授权书模板
├─ docs/伦理与合规.md    # 法律依据、使用边界、心理支持提醒
├─ tests/test_consent.py
└─ data/                # 声音、输出音频（已 .gitignore，不入库）
```

## 常见问题

**Q：没有独立显卡能跑吗？**
可以，GPT-SoVITS 支持 CPU 推理，只是慢；4GB 显存足够跑 v2Pro 推理（训练/微调建议 6GB 以上或走云端）。

**Q：克隆出来不像、没有感情？**
零样本克隆只靠几秒参考音频，音色接近但语气平淡是正常的。想更像，用同一人的 1~5 分钟干净录音微调 GPT + SoVITS 两个模块（社区有现成脚本），再把人设提示词和语速调到贴近本人的说话习惯。

**Q：能把豆包 / 微信 / 剪映里的声音换成克隆声音吗？**
不能，本项目也不提供这种做法：修改第三方 App 的语音资源属于篡改软件、违反用户协议。本项目的做法是让大模型负责「说什么」、GPT-SoVITS 负责「用谁的声音说」，用你自己的界面播放。

**Q：生成音频音量偏小或语速慢？**
GPT-SoVITS 直出电平偏低，接入时可统一做响度归一；语速用 `--speed 1.1~1.25` 或 `speed_factor` 调整。

**Q：能部署到公网给所有人用吗？**
不建议。声音是生物识别信息，请只在本机或可信的内网使用；确需对外提供服务时，必须保留授权校验、AI 标识与访问控制，并遵守当地法律与平台规则。

## 运行测试

```bash
python tests/test_consent.py   # 8 项授权校验用例，全部通过才说明底线逻辑没被改坏
```

## 免责声明

本项目仅提供技术实现与合规框架，不构成法律意见。使用者应确保已取得声音权利人的合法授权，并对生成内容依法标注 AI 合成、承担相应责任。禁止用于冒充他人、诈骗、骚扰、造谣或侵犯他人声音权益的任何用途。

## 致谢

- [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS)：少样本声音克隆与推理
- 所有在「技术能做什么」与「应不应该做」之间选择后者的开发者

## 许可

MIT。GPT-SoVITS 为 MIT 许可，模型权重请遵循其各自条款。
