# 本地模拟仪表盘

这个目录用于在线材未到、雷达还不能接入 ESP32-C5 时，先完成电脑端演示闭环。

功能：

- 浏览器中显示人体存在、运动状态、距离、信号质量、异常计时。
- 自动生成模拟事件日志。
- 支持开始、暂停、重置。
- 数据字段按后续 ESP/MQTT 上报格式设计，方便之后替换真实数据源。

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

## 当前用途

比赛演示流程可以先按这个版本讲：

```text
LD2410D 雷达数据
-> ESP32-C5 解析 presence/motion
-> MQTT/HTTP 上报
-> 电脑端仪表盘显示
-> 异常持续时间超过阈值后提醒
```

目前前两步用模拟数据代替，等 1.0mm 4Pin 转杜邦线到货后，再把模拟数据替换成 ESP32-C5 的真实数据。

## 预留数据格式

```json
{
  "device_id": "sensair-c5-demo",
  "presence": true,
  "motion": true,
  "distance_m": 1.82,
  "energy": 76,
  "signal_dbm": -58,
  "abnormal_seconds": 0,
  "state": "active",
  "event": "motion",
  "ts": "2026-07-13T18:30:00+08:00"
}
```
