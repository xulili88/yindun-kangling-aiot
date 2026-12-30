# ESP-SensairShuttle Mic Test

这是独立的 ESP32-C5 / ESP-SensairShuttle 麦克风测试工程。

它不会修改 `esp-csi` 主工程，也不包含 CSI、雷达、MQTT、异常判断或扬声器播报逻辑。

## 引脚

按 ESP-SensairShuttle 原理图：

- 外接 Mic 经过板载运放
- `OPA_OUT` 接到 `GPIO6 / ADC1_CH5`

## 烧录测试

注意：烧录这个工程会临时覆盖当前 CSI/雷达/中文播报主固件。测完麦克风后，需要再烧回主工程。

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\sensair_mic_test'; idf.py set-target esp32c5; idf.py -p COM17 flash monitor"
```

## 预期现象

启动后前 2 秒保持安静，会输出：

```text
MIC_TEST calibrating rms=...
```

之后对着麦克风说话，应该看到：

```text
MIC_TEST rms=... threshold=... speech=1
```

安静时应大多是：

```text
speech=0
```

如果 `rms/p2p` 一直几乎不变，说明麦克风接线、接口方向、电源或原理图引脚需要继续排查。

## 恢复 CSI/雷达/中文播报主工程

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py -p COM17 flash"
```
