# 公共离线测试数据

该目录让四名成员在只有一套 ESP32-C5 的情况下并行开发。

当前已有：

- `event_fall_candidate.json`：小丁用于开发疑似跌倒报警和手机通知。
- `event_long_still.json`：小丁用于开发久坐/长时间静止提醒。

后续由小甲和小乙补充：

```text
csi_empty.jsonl
csi_active.jsonl
csi_still.jsonl
csi_unstable.jsonl
radar_empty.jsonl
radar_active.jsonl
radar_still.jsonl
```

所有数据必须符合 `docs/INTERFACE_CONTRACT_V1.md`。测试数据不得包含 Wi-Fi 密码、API Key、Token 或真实个人隐私信息。
