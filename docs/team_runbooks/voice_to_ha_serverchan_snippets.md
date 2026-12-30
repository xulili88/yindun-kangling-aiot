# 阶段 4：老人语音结果接入小丙 HA / 小丁 Server酱

## 1. MQTT 新增 topic

`voice_ai_gateway.py` 会发布：

```text
yindun/v1/esp32c5-csi-demo/voice
```

payload 示例：

```json
{
  "schema_version": "1.0",
  "device_id": "esp32c5-csi-demo",
  "transcript": "请求帮助",
  "intent": "request_family_help",
  "action": "notify_family",
  "reply_text": "已收到求助意图，建议立即通知家属。",
  "requires_notification": true
}
```

## 2. 小丙 HA：configuration.yaml 增加

放在 `mqtt.sensor:` 下面：

```yaml
    - name: "隐盾康灵 老人语音原文"
      unique_id: "yindun_voice_transcript"
      state_topic: "yindun/v1/esp32c5-csi-demo/voice"
      value_template: "{{ value_json.transcript | default('') }}"

    - name: "隐盾康灵 语音意图"
      unique_id: "yindun_voice_intent"
      state_topic: "yindun/v1/esp32c5-csi-demo/voice"
      value_template: "{{ value_json.intent | default('unknown') }}"

    - name: "隐盾康灵 语音动作"
      unique_id: "yindun_voice_action"
      state_topic: "yindun/v1/esp32c5-csi-demo/voice"
      value_template: "{{ value_json.action | default('log_only') }}"

    - name: "隐盾康灵 系统回复"
      unique_id: "yindun_voice_reply"
      state_topic: "yindun/v1/esp32c5-csi-demo/voice"
      value_template: "{{ value_json.reply_text | default('') }}"
```

## 3. 小丁/HA：automations.yaml 增加“大模型 JSON 转发”

这条是“老人回答后再转发一次 JSON 给小丁”。注意：HA 不负责生成最终推送文案；小丁的 `/alert` 服务继续负责调用大模型生成 Server酱文本。

```yaml
- id: yindun_voice_reply_to_cloud
  alias: "隐盾康灵 老人语音回复发送到小丁大模型服务"
  mode: queued
  trigger:
    - platform: mqtt
      topic: "yindun/v1/esp32c5-csi-demo/voice"
  condition:
    - condition: template
      value_template: >-
        {% set data = trigger.payload | from_json %}
        {{ data.transcript is defined and data.transcript | length > 0 }}
  action:
    - service: rest_command.yindun_cloud_alert
      data:
        payload_json: >-
          {% set voice = trigger.payload | from_json %}
          {{
            {
              "schema_version": "1.0",
              "device_id": "esp32c5-csi-demo",
              "event": "voice_reply",
              "related_event": states('sensor.隐盾康灵_当前事件'),
              "voice_transcript": voice.transcript,
              "voice_intent": voice.intent,
              "voice_action": voice.action,
              "voice_reply": voice.reply_text,
              "requires_notification": voice.requires_notification,
              "message_type": "voice_reply"
            } | to_json
          }}
```

## 3.1 小丁 cloud_service/app.py 需要同步支持

小丁的大模型服务原来只允许：

```python
ALLOWED_EVENTS = {
    "fall_candidate",
    "sedentary_candidate",
    "long_still",
    "daily_summary",
}
```

现在需要增加：

```python
ALLOWED_EVENTS = {
    "fall_candidate",
    "sedentary_candidate",
    "long_still",
    "daily_summary",
    "voice_reply",
}
```

`SYSTEM_PROMPT` 增加要求：

```text
如果 event=voice_reply，说明这是老人对刚才异常提醒的语音反馈。
必须结合 related_event、voice_transcript、voice_intent、voice_action、voice_reply 生成家属可读提醒。
如果 voice_action=acknowledge，表达老人已回应“我没事”，建议家属继续关注即可。
如果 voice_action=notify_family，表达老人请求帮助，应提醒家属尽快联系或查看。
如果 voice_action=emergency_notify，表达紧急求助，应使用更高优先级措辞。
不要虚构位置、生命体征、联系人和医疗诊断。
```

`fallback_message(event)` 增加：

```python
if event_name == "voice_reply":
    related = event.get("related_event", "unknown")
    transcript = event.get("voice_transcript", "")
    action = event.get("voice_action", "")
    if action == "acknowledge":
        return f"老人已对 {related} 提醒作出语音回应：{transcript}。建议家属继续关注。"
    if action == "notify_family":
        return f"老人在 {related} 提醒后请求帮助：{transcript}。请家属尽快联系确认。"
    if action == "emergency_notify":
        return f"老人发出紧急求助：{transcript}。请立即联系或安排人员查看。"
    return f"收到老人语音回复：{transcript}。请结合当前状态确认。"
```

`title_map` 增加：

```python
"voice_reply": "隐盾·康灵：老人语音回复",
```

## 4. 小甲/小乙运行 voice_ai_gateway

把语音结果发到小丙 MQTT：

```powershell
$env:ARK_API_KEY="你的 ark-... API Key"
$env:ARK_MODEL="ep-20260725075647-5rlpq"
$env:ARK_AUDIO_FORMAT="input_audio_url"

cd E:\iot\tools\voice_ai_gateway
python voice_ai_gateway.py --asr-provider ark-audio --only-new --mqtt-host 小丙电脑IP --mqtt-port 1883 --mqtt-username yindun --mqtt-password "12345678"
```

如果 MQTT 在本机：

```powershell
python voice_ai_gateway.py --asr-provider ark-audio --only-new --mqtt-host 127.0.0.1 --mqtt-port 1883 --mqtt-username yindun --mqtt-password "12345678"
```

## 5. 小丙 monitor

新版 `E:\iot\tools\mqtt_bridge\monitor.py` 已支持显示 voice topic。运行：

```powershell
cd E:\iot\tools\mqtt_bridge
python monitor.py --host 127.0.0.1 --port 1883 --username yindun --password "12345678"
```
