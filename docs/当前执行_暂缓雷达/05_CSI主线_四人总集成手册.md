# CSI 主线四人总集成手册

> 本手册只集成当前版本：ESP32-C5 Wi-Fi CSI-only 主线、MQTT、Home Assistant、候选事件、豆包和手机通知。LD2410D 暂不连接，后续按第 6 份手册加入。四名成员使用不同电脑；小丙继续使用已经跑通的 Windows Mosquitto 和 Windows HassWP，不迁移 Docker。

## 1. 当前系统最终形态

```text
手机热点/路由器
        |
ESP32-C5 + 乐鑫 esp-radar
        |
COM17 真实 RADAR_DADA
        |
小甲电脑：csi_bridge -> dashboard_state.json -> HTTP 8088
                                              |
                                              v
小丙电脑：bridge_final.py（通过 --csi-url 读取）
        |
Windows Mosquitto MQTT :1883
        |
Windows HassWP Home Assistant :8123
        |
异常候选事件
        |
小丁电脑：豆包/固定模板服务 :5001
        |
家属手机通知
```

统一约束：

```text
device_id = esp32c5-csi-demo
雷达未接入 = false/null
mode = csi_only
fall_candidate = 疑似跌倒候选，不是确认跌倒
activity_score = 相对活动强度，不是概率
micro_motion_level = 微动定性趋势，不是呼吸率
```

四台电脑必须连接同一个局域网。联调开始前记录：

```text
小甲 IP：提供 CSI JSON 和三栏仪表盘，端口 8088
小丙 IP：运行 MQTT 和 HA；MQTT 端口 1883，HA 端口 8123
小乙 IP：当前实时链路不需要开放端口
小丁 IP：提供 /health 和 /alert，端口 5001
```

IP 发生变化后，必须同步修改小丙 `--csi-url` 和 HA 中的小丁 `/alert` 地址。

### 1.1 联调前先验证四台电脑网络

所有人连接同一个普通路由器或同一个允许设备互访的热点。不要使用访客 Wi-Fi、校园网隔离网络，不能让某个人仍连接另一个网络。

分别运行 `ipconfig` 并把 IPv4 写入集成记录。然后验证：

```powershell
# 在小丙电脑测试小甲实时 JSON
Test-NetConnection <小甲IP> -Port 8088

# 在小丙电脑测试小丁服务
Test-NetConnection <小丁IP> -Port 5001

# 后续设备直连 MQTT 时，在其他电脑测试小丙 Broker
Test-NetConnection <小丙IP> -Port 1883
```

【这一步在干什么】先排除网络隔离和防火墙问题。端口不通时继续调 HA、MQTT 主题或状态机没有意义。

## 2. 四个人并行开始

以下四项不互相等待，可以同时进行：

| 成员 | 立即执行 | 第一次必须交付 |
|---|---|---|
| 小甲 | 环境、烧录、三状态训练 | 三份真实 CSI 日志给小乙 |
| 小乙 | CSI-only 规则和事件样例 | 规则/JSON 给小丙、小丁 |
| 小丙 | Windows Mosquitto、Windows HassWP、回放 | 回复小甲“离线 MQTT/HA 已通过” |
| 小丁 | 资源申请、固定模板、服务 | `/health` 和 `/alert` 地址给小丙 |

组长建立集成记录：

```text
E:\iot\contest_materials\logs\integration_log.md
```

记录模板：

```text
日期：
当前 Git commit：
小甲进度：
小乙进度：
小丙进度：
小丁进度：
当前 COM 口：
MQTT 是否正常：
HA 是否正常：
通知服务是否正常：
当前阻塞：
下一次联调时间：
```

## 3. 集成门槛一：纯软件闭环

【负责人】小丙、小丁。  
【不需要】C5、雷达、小甲真实数据。  
【开始条件】小丙 MQTT/HA 启动，小乙至少交付事件样例，小丁服务可运行。  
【通过后通知】小甲可以安排真实 CSI 联调。

### 3.1 小丙启动 Windows Mosquitto 和 HassWP

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto.exe') -c (Join-Path $MosquittoDir 'mosquitto.conf') -v
```

保持 Mosquitto 窗口运行。另开 PowerShell：

```powershell
$HaDir = 'D:\wulianwang_design\hasswp'
Set-Location $HaDir
& (Join-Path $HaDir 'hass.cmd')
```

确认 `http://127.0.0.1:8123` 可打开，HA 的 MQTT 集成正常。

### 3.2 启动 MQTT 观察窗口

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto_sub.exe') -h 127.0.0.1 -p 1883 -u yindun -P '<MQTT密码>' -t 'yindun/#' -v
```

保持该窗口打开。

### 3.3 启动小丁服务

```powershell
cd E:\iot
Set-ExecutionPolicy -Scope Process Bypass
.\.venv-cloud\Scripts\Activate.ps1
cd E:\iot\cloud_service
python app.py
```

检查：

```powershell
Invoke-RestMethod -Uri 'http://<小丁IP>:5001/health'
```

这条命令由小丙在小丙电脑执行，必须返回 `ok=True`。

### 3.4 启动离线状态回放

```powershell
cd E:\iot\tools\mqtt_bridge
python replay.py --file E:\iot\testdata\state_demo.jsonl --password '<MQTT密码>' --loop
```

检查 MQTT 窗口和 HA 是否依次显示 `empty -> active -> still`。

### 3.5 手动发布异常事件

```powershell
$payload = Get-Content 'E:\iot\testdata\event_fall_candidate.json' -Raw
$MosquittoDir = 'D:\mosquitto'
$payload | & (Join-Path $MosquittoDir 'mosquitto_pub.exe') -h 127.0.0.1 -p 1883 -u yindun -P '<MQTT密码>' -t 'yindun/v1/esp32c5-csi-demo/event' -s
```

依次检查：

```text
1. MQTT 订阅窗口收到 fall_candidate
2. HA 自动化产生执行轨迹
3. 小丁服务终端出现 POST /alert
4. 返回文案包含“疑似”
5. 手机收到提醒，或没有 Key 时固定模板正常
```

【门槛一验收】不插开发板也能完成 `JSON -> MQTT -> HA -> 服务 -> 手机`。未通过时不能把问题归咎于 C5。

【交付】小丙把 MQTT/HA 截图交小丁；小丁把手机通知截图交小丙和组长；小丙通知小甲“可以真实联调”。

## 4. 集成门槛二：真实 CSI 替换回放

【负责人】小甲、小丙。  
【开始条件】门槛一通过；小甲完成三状态训练和真实 bridge。  
【需要小乙】不必等待最终阈值，先用当前参数打通链路。  
【通过后通知】小乙开始真实规则复核，小丁准备完整录屏。

### 4.1 停止假数据

小丙在 `replay.py` 窗口按 `Ctrl+C`。MQTT 中不能同时存在回放和真实发布者。

### 4.2 启动手机热点

1. 开启 2.4 GHz/最大兼容性。
2. 关闭热点自动休眠。
3. 固定手机和 C5 位置。

### 4.3 连接 C5

1. C5 插 USB。
2. 确认 COM17。
3. 关闭官方工具、monitor、XCOM 等串口程序。

### 4.4 小甲启动真实 CSI bridge

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17 --baud 115200"
```

必须持续出现 `RADAR_DADA -> ...`。

小甲另开 PowerShell，开放实时 JSON：

```powershell
cd E:\iot\tools\local_dashboard
python server.py --host 0.0.0.0 --port 8088
```

小甲把 `http://<小甲IP>:8088/dashboard_state.json` 发给小丙。小丙在自己的电脑先运行：

```powershell
Invoke-RestMethod -Uri 'http://<小甲IP>:8088/dashboard_state.json'
```

必须看到 `source = csi_bridge` 和持续更新的 `ts`。

### 4.5 小丙启动最终 MQTT bridge

```powershell
cd E:\iot\tools\mqtt_bridge
python bridge_final.py --password '<MQTT密码>' --csi-url 'http://<小甲IP>:8088/dashboard_state.json'
```

检查：

```text
dashboard_state.json 的 source = csi_bridge
final_state.json 持续更新
MQTT state 主题持续更新
radar_available = false
radar_distance_m = null
mode = csi_only
```

### 4.6 测试四个基础场景

| 顺序 | 操作 | HA 预期 | 持续时间 |
|---|---|---|---|
| 1 | 测试区无人 | empty | 60 秒 |
| 2 | 人进入并走动 | active | 60 秒 |
| 3 | 人坐下静止 | still | 60 秒 |
| 4 | 人离开 | empty | 60 秒 |

记录每个场景的反应延迟、误报、漏报和实际显示。

### 4.7 CSI 断开测试

拔掉 C5 或停止小甲 bridge。3 秒内预期：

```text
event = sensor_degraded
presence = null
motion = unknown
mode = unavailable
```

不能永久显示断开前的旧状态。

【门槛二验收】HA 和本地仪表盘使用真实 CSI；回放已经停止；雷达字段为空；断开后能降级。

【交付】小甲把日志/截图交小乙和小丁；小丙把真实 MQTT/HA 截图交小乙和小丁。

## 5. 集成门槛三：阈值和候选事件

【负责人】小乙、小甲、小丙。  
【开始条件】小甲交日志，小乙交 `threshold_report.md`，小丙基础真实链路通过。  
【不需要】小丁可以不在线，事件形成后再通知小丁。

### 5.1 小甲按小乙报告复测

一次只改一个参数，三状态各复测 3 轮。小甲完成 `CSI参数复测结果.md`。

### 5.2 确认阈值模式

正式记录：

```text
strong_activity_score = 小乙正式建议值，初始 70
fall_quiet_seconds = 30
long_still_seconds = 300
sedentary_seconds = 1800
```

联调演示可临时使用：

```powershell
cd E:\iot\tools\mqtt_bridge
python bridge_final.py --password '<MQTT密码>' --csi-url 'http://<小甲IP>:8088/dashboard_state.json' --strong-activity-score 55 --fall-quiet-seconds 10 --long-still-seconds 20 --sedentary-seconds 40
```

所有使用该命令的截图必须标注“演示阈值”。

### 5.3 安全测试候选事件

严禁真人摔倒。

1. `long_still`：静坐超过演示长静止阈值。
2. `sedentary_candidate`：静坐超过演示久坐阈值。
3. `fall_candidate`：先快速挥手/走动形成强活动，再安全坐下并保持静止。
4. 如果真实场景不稳定，使用小乙事件 JSON 验证后续链路，不伪造真实检测结果。

检查 MQTT 事件：

```text
event_id 存在
event = fall_candidate / long_still / sedentary_candidate
previous_event 存在
state_duration_s 正确
activity_score 存在
radar_available = false
reason_codes 存在
requires_notification = true
```

【门槛三验收】候选事件由连续状态形成，不由单帧峰值直接触发；正式和演示阈值分开记录。

【交付】小乙给小丁交事件术语、原因码和限制；小丙给小丁交事件 MQTT 截图。

## 6. 集成门槛四：真实事件到手机

【负责人】小丙、小丁；小甲、小乙提供现场场景和解释。  
【开始条件】门槛三通过，小丁 `/health` 正常，HA 自动化配置通过。

启动顺序：

1. 小丙 Windows Mosquitto 和 Windows HassWP。
2. MQTT 订阅窗口。
3. 小丁 `python app.py`。
4. 小甲 CSI bridge。
5. 小甲 HTTP 8088 实时 JSON/本地仪表盘。
6. 小丙带 `--csi-url` 的 `bridge_final.py`。

先发布小乙 JSON 验证，再做安全真人场景。检查：

```text
候选事件产生
-> MQTT event
-> HA 自动化
-> POST /alert
-> 豆包或固定模板
-> 手机通知
```

通知文案必须包含“疑似”或“候选”，并建议人工确认。

【门槛四验收】完整链路可录屏；大模型无 Key 时固定模板仍能工作。

## 7. 故障与降级测试

### 7.1 C5/CSI 断开

【负责人】小甲、小丙。  
停止 bridge 或拔 C5，预期 3 秒内 `sensor_degraded`。

### 7.2 MQTT 断开

【负责人】小丙。

```powershell
在小丙电脑的 Mosquitto 前台窗口按 `Ctrl+C`
```

本地 CSI bridge 和本地仪表盘应继续。恢复：

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto.exe') -c (Join-Path $MosquittoDir 'mosquitto.conf') -v
```

### 7.3 大模型失败

【负责人】小丁。  
临时清空 API Key，重启服务，预期固定模板工作。测试后恢复。

### 7.4 手机通知失败

【负责人】小丁。  
临时错误 SendKey，预期 API 仍返回 message，只是 `notification_sent=false`。

### 7.5 雷达未接入

【负责人】小丙。  
这是当前正常模式，不是故障。页面必须显示待接入，距离为空，CSI 主线正常。

每项记录操作、预期、实际、截图和是否通过。

## 8. 最终演示启动顺序

【总控】小丙操作软件，小甲管硬件，小丁管手机/云服务，小乙讲解规则。

### 8.1 硬件

1. 手机热点打开并固定。
2. C5 正常插入，确认 COM17。
3. 不接 LD2410D。

### 8.2 软件

小丙窗口 1：

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto.exe') -c (Join-Path $MosquittoDir 'mosquitto.conf') -v
```

小丙窗口 2：

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto_sub.exe') -h 127.0.0.1 -p 1883 -u yindun -P '<MQTT密码>' -t 'yindun/#' -v
```

小丙窗口 3：启动 HassWP，并确认 `http://127.0.0.1:8123` 可打开。

```powershell
$HaDir = 'D:\wulianwang_design\hasswp'
Set-Location $HaDir
& (Join-Path $HaDir 'hass.cmd')
```

小丁窗口：

```powershell
cd E:\iot
.\.venv-cloud\Scripts\Activate.ps1
cd E:\iot\cloud_service
python app.py
```

小甲窗口 1：先启动 CSI bridge：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17 --baud 115200"
```

小甲窗口 2：再启动 HTTP/仪表盘：

```powershell
cd E:\iot\tools\local_dashboard
python server.py --host 0.0.0.0 --port 8088
```

小丙窗口 4：

```powershell
cd E:\iot\tools\mqtt_bridge
python bridge_final.py --password '<MQTT密码>' --csi-url 'http://<小甲IP>:8088/dashboard_state.json'
```

浏览器：

```text
小甲仪表盘：http://<小甲IP>:8088
小丙 HA：http://127.0.0.1:8123
```

演示阈值时用带参数命令，并口头说明是为了缩短现场等待。

## 9. 推荐演示流程

1. 展示 ESP32-C5、热点和无摄像头架构。
2. 展示空房 `empty`。
3. 人进入走动，展示 `active`。
4. 人静坐，展示 `still` 和微动定性趋势。
5. 展示雷达“待接入”，说明 CSI 主线可独立工作。
6. 使用安全动作或事件 JSON产生 `fall_candidate`。
7. 展示 MQTT、HA 自动化、豆包/固定模板和手机提醒。
8. 展示一次大模型失败固定模板的备用录屏。

项目现状表述：

```text
当前版本完成 Wi-Fi CSI 主感知和端到端监护闭环；LD2410D 辅助校验接口已预留，将在后续版本接入。
```

## 10. 关闭顺序

1. 停止 `bridge_final.py`。
2. 停止 CSI bridge。
3. 停止本地仪表盘。
4. 停止小丁服务。
5. 停止 MQTT 订阅。
6. 小丙按 `Ctrl+C` 正常停止 HassWP 和 Windows Mosquitto。
7. 拔 C5，关闭热点。

## 11. 最终总验收

```text
[ ] 四人个人手册交付均完成
[ ] 四台电脑连接同一可互访局域网，8088/1883/5001 按需互通
[ ] 当前数据源为 CSI-only，LD2410D 未接入
[ ] 纯软件闭环通过
[ ] 回放已被真实 CSI 替换
[ ] 三状态有真实日志和测试
[ ] 候选事件来自连续状态机
[ ] HA 和三栏仪表盘均可用
[ ] 雷达未接入时为 false/null
[ ] 豆包和固定模板均通过
[ ] 手机通知成功
[ ] C5、MQTT、大模型失败有降级记录
[ ] 报告没有虚构雷达融合、跌倒确认或呼吸率
```
