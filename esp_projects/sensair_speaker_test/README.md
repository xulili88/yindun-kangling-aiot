# ESP-SensairShuttle Speaker Test

这是一个独立的 ESP32-C5 / ESP-SensairShuttle 扬声器冒烟测试工程。

它不会修改 `esp-csi` 主工程，也不包含 CSI、雷达、MQTT 或异常判断逻辑。

## 引脚

按 ESP-SensairShuttle 原理图：

- `PA_CTL`：GPIO1，功放使能
- `PDM_P`：GPIO7，PDM 正输出
- `PDM_N`：GPIO8，PDM 负输出

## 预期现象

烧录后，串口会循环打印：

```text
SPEAKER_TEST playing: 880Hz, 660Hz, 880Hz
```

扬声器应每隔约 3 秒播放一组 “滴-滴-滴” 测试音。

## 烧录测试

注意：烧录这个工程会临时覆盖当前 CSI/雷达主固件。测完扬声器后，需要再烧回主工程。

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\sensair_speaker_test'; idf.py set-target esp32c5; idf.py -p COM17 flash monitor"
```

如果听到 “滴-滴-滴”，说明阶段 1 的硬件播放链路是通的。

## 恢复 CSI/雷达主工程

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py -p COM17 flash"
```

恢复后仍然用你现在的 bridge 指令运行主链路：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17 --baud 2000000 --classification-mode official --csi-output-type NULL --skip-device-config"
```
