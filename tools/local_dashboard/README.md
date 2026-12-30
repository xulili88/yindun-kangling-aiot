# 本地 CSI 状态仪表盘

> 当前项目以 ESP32-C5 Wi-Fi CSI 为主感知链路，LD2410D 为后续辅助校验。项目总方案见 `docs/PROJECT_MASTER_PLAN.md`，统一接口见 `docs/INTERFACE_CONTRACT_V1.md`。

这个目录用于显示 ESP32-C5 的真实 Wi-Fi CSI 状态，也保留演示数据作为离线备用。

功能：

- 浏览器中显示人体存在、运动状态、CSI 活动等级、CSI 波形抖动、活动强度和状态持续时间。
- 真实数据来自 `tools/csi_bridge/bridge.py`。
- 只在状态变化时生成事件日志。
- 支持开始、暂停、重置。
- 已预留 LD2410D 字段，雷达未接入时保持不可用或 `null`。

## 启动方式

在 PowerShell 中运行：

```powershell
cd E:\iot\tools\local_dashboard
python server.py
```

看到如下提示后，在浏览器打开：

```text
http://127.0.0.1:8088
```

如果 8088 端口被占用，可以指定别的端口：

```powershell
python server.py --port 8090
```

## 接入真实 CSI

关闭 ESP_CSI_TOOL、`idf.py monitor`、XCOM 等占用 COM17 的程序，然后运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17"
```

页面顶部显示 `CSI 已连接` 时表示正在使用真实开发板数据。

## 当前兼容数据

```json
{
  "source": "csi_bridge",
  "device_id": "esp32c5-csi-demo",
  "presence": true,
  "motion": true,
  "csi_presence": true,
  "csi_motion": true,
  "motion_level": "medium",
  "radar_presence": null,
  "radar_motion": null,
  "radar_distance_m": null,
  "energy": 28,
  "state": "active",
  "event": "motion",
  "radar": {
    "jitter": 0.003581
  },
  "ts": "2026-07-13T18:30:00+08:00"
}
```

后续升级到正式 v1 协议时，按 `docs/INTERFACE_CONTRACT_V1.md` 执行。
