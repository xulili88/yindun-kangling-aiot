# Stage 4 语音 AI 入口

这个目录用于阶段 4 的第一步：把 C5 麦克风保存下来的 WAV 文件接到“语音识别 / 大模型 / 回复”流程。

当前版本支持两种入口：

1. 监听 `E:\iot\voice_captures`。
2. 发现新的 WAV 后读取音频信息。
3. 可以用 `--mock-input` 模拟 ASR 结果。
4. 也可以用 `--asr-provider ark-audio` 接边缘大模型网关音频理解。
5. 也保留 `--asr-provider doubao` 接 openspeech ASR 的入口。
4. 输出结构化结果到 `E:\iot\voice_ai_results`。
5. 默认只保留最近 20 个原始 WAV，避免录音文件越积越多。

测试命令：

```powershell
cd E:\iot\tools\voice_ai_gateway
python voice_ai_gateway.py --mock-text "我没事"
```

如果想临时改保留数量：

```powershell
python voice_ai_gateway.py --mock-text "我没事" --keep-wav 20
```

如果要在未接入真实 ASR 前测试不同回答，例如“我没事”“呼叫家属”“救命”，使用交互模拟：

```powershell
python voice_ai_gateway.py --mock-input
```

每次新 WAV 出现后，它会让你手动输入这一段录音对应的文字。

## 豆包 ASR

先安装 WebSocket 依赖：

```powershell
python -m pip install websocket-client
```

设置凭据，推荐新版 API Key：

```powershell
$env:DOUBAO_ASR_API_KEY="你的豆包/火山引擎 ASR API Key"
```

如果你的控制台是旧版 App Key / Access Key：

```powershell
$env:DOUBAO_ASR_APP_KEY="你的 App Key"
$env:DOUBAO_ASR_ACCESS_KEY="你的 Access Key"
```

然后运行：

```powershell
cd E:\iot\tools\voice_ai_gateway
python voice_ai_gateway.py --asr-provider doubao
```

当前默认使用：

```text
wss://openspeech.bytedance.com/api/v3/sauc/bigmodel_async
resource_id=volc.seedasr.sauc.duration
```

## 边缘大模型网关音频理解

如果使用火山方舟 / 边缘大模型网关的 Responses API，设置：

```powershell
$env:ARK_API_KEY="你的 ark-... API Key"
$env:ARK_MODEL="ep-20260725075647-5rlpq"
```

运行：

```powershell
cd E:\iot\tools\voice_ai_gateway
python voice_ai_gateway.py --asr-provider ark-audio --only-new
```

这个模式会把 C5 保存的 WAV 作为 `input_audio` 发给：

```text
https://ark.cn-beijing.volces.com/api/v3/responses
```

并要求模型只返回语音转写文本，然后由本地规则判断：

```text
我没事 -> acknowledge
呼叫家属 -> notify_family
救命/报警 -> emergency_notify
```

输出文件：

```text
E:\iot\voice_ai_results\latest_voice_ai.json
E:\iot\voice_ai_results\voice_ai_events.jsonl
```
