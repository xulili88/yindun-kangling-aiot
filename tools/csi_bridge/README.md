# ESP32-C5 CSI 串口桥

该脚本读取乐鑫 `esp-radar/console_test` 输出的 `RADAR_DADA`，转换为本地仪表盘可读取的 JSON。

项目角色：

```text
ESP32-C5 Wi-Fi CSI 主线
-> COM17
-> csi_bridge
-> dashboard_state.json
-> 本地仪表盘
```

LD2410D 尚未接入时，雷达字段保持 `null`；不能使用 0 米代替缺失距离。

运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17"
```

COM17 不能同时被以下程序占用：

- ESP_CSI_TOOL。
- `idf.py monitor`。
- XCOM / SSCOM。
- VS Code 串口监视器。

当前输出同时保留 L3 兼容字段。后续正式接口以 `docs/INTERFACE_CONTRACT_V1.md` 为准。
