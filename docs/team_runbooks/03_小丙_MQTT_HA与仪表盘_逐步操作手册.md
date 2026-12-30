# 小丙操作手册：MQTT、Home Assistant、本地仪表盘与数据回放

适用成员：小丙  
最终职责：让 CSI、雷达和融合事件能够被发布、显示、保存、回放并触发自动化。  
当前起点：本地三栏仪表盘已经可用；先完成纯软件 MQTT/HA 闭环，不等待开发板。

当前若暂缓 LD2410D：不要等待 `radar_state.json`。MQTT bridge 在文件不存在或超过 3 秒未更新时必须自动输出 `radar_available=false`、雷达数值为 `null`、`mode=csi_only`。你临时接管小乙的久坐、长静止和疑似跌倒候选状态机集成，使用总集成手册中的 `bridge_final.py`。

---

## 0. 你最终必须交付什么

1. Windows 上可重复启动的 Mosquitto MQTT Broker。
2. Home Assistant 本地实例。
3. MQTT 状态发布脚本。
4. JSONL 离线回放脚本。
5. HA 中的人体存在、运动状态、CSI 强度、雷达状态、融合事件等实体。
6. `fall_candidate`、`sedentary_candidate` 事件到小丁云端服务的自动化。
7. 当前三栏仪表盘保持可运行，不再反复改布局。
8. 启动、停止、备份、恢复和截图说明。

---

## 1. 首次安装软件

### 1.1 安装 Git 和 VS Code

如果已安装可跳过。

```text
Git：https://git-scm.com/download/win
VS Code：https://code.visualstudio.com/Download
```

验证：

```powershell
git --version
code --version
```

### 1.2 安装 Python

打开 `https://www.python.org/downloads/windows/`，安装 Python 3.12。

安装时勾选：

```text
Add python.exe to PATH
```

验证：

```powershell
python --version
```

安装依赖：

```powershell
python -m pip install paho-mqtt python-dotenv
```

### 1.3 安装 Docker Desktop

推荐用 Docker 同时运行 Mosquitto 和 Home Assistant，避免使用来源不确定的便携版。

1. 打开 `https://www.docker.com/products/docker-desktop/`。
2. 下载 Windows 版 Docker Desktop。
3. 安装时使用 WSL 2 后端。
4. 如果提示启用虚拟化或 WSL，按提示重启电脑。
5. 启动 Docker Desktop，等待左下角显示 Engine running。

验证：

```powershell
docker --version
docker compose version
```

如果学校电脑不允许安装 Docker，停止在这里，向组长说明。备用方案是单独安装 Mosquitto 并让另一台能运行 Docker 的电脑托管 HA，不要自行下载不明 HassWP 压缩包。

### 1.4 获取团队项目

```powershell
cd E:\
git clone https://github.com/xulili88/yindun-kangling-aiot.git iot
cd E:\iot
```

已有仓库：

```powershell
cd E:\iot
git status
git pull
```

---

## 2. 创建本地 MQTT + Home Assistant 环境

### 2.1 创建目录

```powershell
New-Item -ItemType Directory -Force 'E:\iot\deploy\local_stack\mosquitto\config' | Out-Null
New-Item -ItemType Directory -Force 'E:\iot\deploy\local_stack\mosquitto\data' | Out-Null
New-Item -ItemType Directory -Force 'E:\iot\deploy\local_stack\mosquitto\log' | Out-Null
New-Item -ItemType Directory -Force 'E:\iot\deploy\local_stack\homeassistant' | Out-Null
```

### 2.2 创建 `compose.yaml`

文件路径：

```text
E:\iot\deploy\local_stack\compose.yaml
```

内容：

```yaml
services:
  mosquitto:
    image: eclipse-mosquitto:2
    container_name: yindun-mosquitto
    restart: unless-stopped
    ports:
      - "1883:1883"
    volumes:
      - ./mosquitto/config:/mosquitto/config
      - ./mosquitto/data:/mosquitto/data
      - ./mosquitto/log:/mosquitto/log

  homeassistant:
    image: ghcr.io/home-assistant/home-assistant:stable
    container_name: yindun-homeassistant
    restart: unless-stopped
    ports:
      - "8123:8123"
    environment:
      - TZ=Asia/Shanghai
    volumes:
      - ./homeassistant:/config
```

### 2.3 创建 Mosquitto 配置

文件：

```text
E:\iot\deploy\local_stack\mosquitto\config\mosquitto.conf
```

内容：

```conf
listener 1883 0.0.0.0
allow_anonymous false
password_file /mosquitto/config/password

persistence true
persistence_location /mosquitto/data/

log_dest stdout
connection_messages true
log_timestamp true
```

### 2.4 创建 MQTT 用户密码

进入目录：

```powershell
cd E:\iot\deploy\local_stack
```

运行：

```powershell
docker run --rm -it -v "E:/iot/deploy/local_stack/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd -c /mosquitto/config/password yindun
```

按提示输入一个只在团队内部使用的密码。

不要把密码写进 Git、文档截图或聊天记录。小甲需要连接时单独告诉他。

确认文件存在：

```powershell
Get-Item 'E:\iot\deploy\local_stack\mosquitto\config\password'
```

### 2.5 启动容器

```powershell
cd E:\iot\deploy\local_stack
docker compose up -d
```

查看状态：

```powershell
docker compose ps
```

预期两个容器状态为 `Up`：

```text
yindun-mosquitto
yindun-homeassistant
```

查看错误：

```powershell
docker compose logs --tail 100 mosquitto
docker compose logs --tail 100 homeassistant
```

---

## 3. 第一次进入 Home Assistant

1. 浏览器打开：

```text
http://127.0.0.1:8123
```

2. 第一次启动可能需要几分钟。
3. 创建本地管理员账号。
4. 地区选择中国，时区选择 `Asia/Shanghai`。
5. 不要在截图中显示登录密码。

截图：

```text
C_01_HomeAssistant首次启动.png
```

---

## 4. 验证 MQTT Broker

### 4.1 开一个订阅窗口

将 `<MQTT密码>` 换成真实密码：

```powershell
docker exec yindun-mosquitto mosquitto_sub -h localhost -u yindun -P '<MQTT密码>' -t 'yindun/#' -v
```

这个窗口保持打开。

### 4.2 另开窗口发布测试

```powershell
docker exec yindun-mosquitto mosquitto_pub -h localhost -u yindun -P '<MQTT密码>' -t 'yindun/test' -m 'hello'
```

订阅窗口应出现：

```text
yindun/test hello
```

截图：

```text
C_02_MQTT发布订阅成功.png
```

---

## 5. 创建离线状态回放数据

文件：

```text
E:\iot\testdata\state_demo.jsonl
```

内容每行一个 JSON：

```json
{"schema_version":"1.0","device_id":"esp32c5-csi-demo","presence":false,"motion":"none","event":"empty","activity_score":8,"micro_motion_level":"unknown","radar_available":false,"radar_distance_m":null,"state_duration_s":12,"reason_codes":["RADAR_UNAVAILABLE"]}
{"schema_version":"1.0","device_id":"esp32c5-csi-demo","presence":true,"motion":"active","event":"active","activity_score":62,"micro_motion_level":"unknown","radar_available":false,"radar_distance_m":null,"state_duration_s":5,"reason_codes":["CSI_MOTION_TRUE","RADAR_UNAVAILABLE"]}
{"schema_version":"1.0","device_id":"esp32c5-csi-demo","presence":true,"motion":"still","event":"still","activity_score":18,"micro_motion_level":"medium","radar_available":true,"radar_distance_m":1.42,"state_duration_s":40,"reason_codes":["CSI_PRESENCE_TRUE","RADAR_PRESENCE_TRUE"]}
```

---

## 6. 创建 MQTT 回放脚本

文件：

```text
E:\iot\tools\mqtt_bridge\replay.py
```

先创建目录：

```powershell
New-Item -ItemType Directory -Force 'E:\iot\tools\mqtt_bridge' | Out-Null
```

代码：

```python
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import paho.mqtt.client as mqtt


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default="yindun")
    parser.add_argument("--password", required=True)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--loop", action="store_true")
    args = parser.parse_args()

    path = Path(args.file)
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="yindun-replay")
    client.username_pw_set(args.username, args.password)
    client.connect(args.host, args.port, 60)
    client.loop_start()

    try:
        while True:
            for line in lines:
                payload = json.loads(line)
                device_id = payload.get("device_id", "esp32c5-csi-demo")
                state_topic = f"yindun/v1/{device_id}/state"
                event_topic = f"yindun/v1/{device_id}/event"
                body = json.dumps(payload, ensure_ascii=False)

                client.publish(state_topic, body, qos=1, retain=True).wait_for_publish()
                client.publish(event_topic, body, qos=1, retain=False).wait_for_publish()
                print(f"发布 {payload.get('event')} -> {state_topic}")
                time.sleep(args.interval)

            if not args.loop:
                break
    finally:
        client.loop_stop()
        client.disconnect()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

运行：

```powershell
cd E:\iot\tools\mqtt_bridge
python replay.py --file E:\iot\testdata\state_demo.jsonl --password '<MQTT密码>' --loop
```

MQTT 订阅窗口应不断看到 `empty -> active -> still`。

---

## 7. 将 Home Assistant 连接到 MQTT

### 7.1 添加 MQTT 集成

1. HA 左侧“设置”。
2. “设备与服务”。
3. “添加集成”。
4. 搜索 `MQTT`。
5. Broker 填：

```text
host.docker.internal
```

6. 端口：`1883`。
7. 用户名：`yindun`。
8. 密码：你创建的 MQTT 密码。
9. 完成。

如果 `host.docker.internal` 连接失败，在 PowerShell 输入：

```powershell
ipconfig
```

找到电脑 Wi-Fi 的 IPv4 地址，例如 `192.168.1.20`，将 Broker 主机改成该地址。

### 7.2 添加 MQTT 实体

编辑：

```text
E:\iot\deploy\local_stack\homeassistant\configuration.yaml
```

保留原有 `default_config:` 等内容，在末尾添加：

```yaml
mqtt:
  binary_sensor:
    - name: "隐盾康灵 人体存在"
      unique_id: "yindun_presence"
      state_topic: "yindun/v1/esp32c5-csi-demo/state"
      value_template: "{{ 'ON' if value_json.presence else 'OFF' }}"
      payload_on: "ON"
      payload_off: "OFF"
      device_class: occupancy

  sensor:
    - name: "隐盾康灵 运动状态"
      unique_id: "yindun_motion"
      state_topic: "yindun/v1/esp32c5-csi-demo/state"
      value_template: "{{ value_json.motion }}"

    - name: "隐盾康灵 融合事件"
      unique_id: "yindun_event"
      state_topic: "yindun/v1/esp32c5-csi-demo/state"
      value_template: "{{ value_json.event }}"

    - name: "隐盾康灵 CSI活动强度"
      unique_id: "yindun_activity_score"
      state_topic: "yindun/v1/esp32c5-csi-demo/state"
      value_template: "{{ value_json.activity_score }}"
      unit_of_measurement: "/100"

    - name: "隐盾康灵 微动趋势"
      unique_id: "yindun_micro_motion"
      state_topic: "yindun/v1/esp32c5-csi-demo/state"
      value_template: "{{ value_json.micro_motion_level }}"

    - name: "隐盾康灵 雷达状态"
      unique_id: "yindun_radar_available"
      state_topic: "yindun/v1/esp32c5-csi-demo/state"
      value_template: "{{ '已接入' if value_json.radar_available else '待接入' }}"

    - name: "隐盾康灵 雷达距离"
      unique_id: "yindun_radar_distance"
      state_topic: "yindun/v1/esp32c5-csi-demo/state"
      value_template: "{{ value_json.radar_distance_m | default(none) }}"
      unit_of_measurement: "m"

    - name: "隐盾康灵 状态持续"
      unique_id: "yindun_state_duration"
      state_topic: "yindun/v1/esp32c5-csi-demo/state"
      value_template: "{{ value_json.state_duration_s }}"
      unit_of_measurement: "s"
```

同时确认 `configuration.yaml` 中存在下面这一行；如果没有，就在文件末尾再加上：

```yaml
automation: !include automations.yaml
```

这一行用于让 Home Assistant 真正加载后面创建的 `automations.yaml`。同一个文件中只能保留一条顶层 `automation:`，如果已经存在就不要重复添加。

检查配置：

```powershell
docker exec yindun-homeassistant python -m homeassistant --script check_config --config /config
```

没有错误后重启：

```powershell
cd E:\iot\deploy\local_stack
docker compose restart homeassistant
```

---

## 8. 创建 HA 仪表盘

1. 打开 HA 总览。
2. 右上角菜单，选择“编辑仪表盘”。
3. 添加“实体”卡片。
4. 选择：
   - 隐盾康灵 人体存在。
   - 隐盾康灵 运动状态。
   - 隐盾康灵 融合事件。
   - 隐盾康灵 CSI活动强度。
   - 隐盾康灵 微动趋势。
   - 隐盾康灵 雷达状态。
   - 隐盾康灵 雷达距离。
   - 隐盾康灵 状态持续。
5. 添加“历史图表”卡片。
6. 选择人体存在、运动状态、CSI活动强度和融合事件。
7. 保存。

截图：

```text
C_03_HA状态实体.png
C_04_HA历史图表.png
```

---

## 9. 创建真实 CSI 到 MQTT 的桥接

小甲的 CSI bridge 仍写：

```text
E:\iot\tools\local_dashboard\static\dashboard_state.json
```

创建：

```text
E:\iot\tools\mqtt_bridge\bridge.py
```

代码：

```python
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import paho.mqtt.client as mqtt


CSI_PATH = Path(r"E:\iot\tools\local_dashboard\static\dashboard_state.json")
RADAR_PATH = Path(r"E:\iot\tools\radar_bridge\radar_state.json")
DEVICE_ID = "esp32c5-csi-demo"


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def radar_is_fresh(path: Path, max_age: float = 3.0) -> bool:
    try:
        return time.time() - path.stat().st_mtime <= max_age
    except OSError:
        return False


def normalize(csi: dict, radar_payload: dict | None) -> dict:
    csi_presence = bool(csi.get("fused_presence", csi.get("presence", False)))
    csi_motion = bool(csi.get("fused_motion", csi.get("motion", False)))
    activity_score = int(csi.get("energy", 0))

    radar = radar_payload.get("radar", {}) if radar_payload else {}
    radar_available = bool(radar_payload and radar_is_fresh(RADAR_PATH) and radar.get("available"))
    radar_presence = radar.get("presence") if radar_available else None
    radar_motion = radar.get("motion") if radar_available else None
    radar_distance = radar.get("distance_m") if radar_available else None

    reasons = []
    if csi_presence:
        reasons.append("CSI_PRESENCE_TRUE")
    if csi_motion:
        reasons.append("CSI_MOTION_TRUE")

    if not radar_available:
        mode = "csi_only"
        reasons.append("RADAR_UNAVAILABLE")
        presence = csi_presence or csi_motion
        motion = "active" if csi_motion else "still" if presence else "none"
        event = "active" if motion == "active" else "still" if motion == "still" else "empty"
    elif csi_motion and radar_presence:
        mode = "csi_radar"
        presence = True
        motion = "active"
        event = "active"
        reasons.extend(["RADAR_PRESENCE_TRUE", "SENSORS_AGREE"])
    elif not csi_motion and radar_presence:
        mode = "csi_radar"
        presence = True
        motion = "still"
        event = "still"
        reasons.append("RADAR_PRESENCE_TRUE")
    elif csi_motion and not radar_presence:
        mode = "csi_radar"
        presence = None
        motion = "unknown"
        event = "uncertain"
        reasons.append("SENSORS_CONFLICT")
    else:
        mode = "csi_radar"
        presence = False
        motion = "none"
        event = "empty"

    return {
        "schema_version": "1.0",
        "device_id": DEVICE_ID,
        "presence": presence,
        "motion": motion,
        "event": event,
        "activity_score": activity_score,
        "micro_motion_level": "unknown",
        "radar_available": radar_available,
        "radar_presence": radar_presence,
        "radar_motion": radar_motion,
        "radar_distance_m": radar_distance,
        "state_duration_s": 0,
        "mode": mode,
        "reason_codes": reasons,
        "timestamp_ms": int(time.time() * 1000),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default="yindun")
    parser.add_argument("--password", required=True)
    args = parser.parse_args()

    state_topic = f"yindun/v1/{DEVICE_ID}/state"
    event_topic = f"yindun/v1/{DEVICE_ID}/event"
    status_topic = f"yindun/v1/{DEVICE_ID}/status"

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="yindun-pc-bridge")
    client.username_pw_set(args.username, args.password)
    client.will_set(status_topic, json.dumps({"online": False}), qos=1, retain=True)
    client.connect(args.host, args.port, 60)
    client.loop_start()
    client.publish(status_topic, json.dumps({"online": True}), qos=1, retain=True)

    last_event = None
    try:
        while True:
            csi = read_json(CSI_PATH)
            if not csi or csi.get("source") != "csi_bridge":
                print("等待真实 CSI JSON")
                time.sleep(1)
                continue

            radar = read_json(RADAR_PATH) if radar_is_fresh(RADAR_PATH) else None
            state = normalize(csi, radar)
            body = json.dumps(state, ensure_ascii=False)
            client.publish(state_topic, body, qos=1, retain=True)

            if state["event"] != last_event:
                client.publish(event_topic, body, qos=1, retain=False)
                last_event = state["event"]

            print(
                f"MQTT event={state['event']} activity={state['activity_score']} "
                f"radar={state['radar_available']}"
            )
            time.sleep(1)
    except KeyboardInterrupt:
        return 0
    finally:
        client.publish(status_topic, json.dumps({"online": False}), qos=1, retain=True)
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
```

注意：小乙的 `bridge_v1.py` 应把雷达数据写到：

```text
E:\iot\tools\radar_bridge\radar_state.json
```

不能让 CSI bridge 和雷达 bridge 同时覆盖同一个 `dashboard_state.json`。

运行：

```powershell
cd E:\iot\tools\mqtt_bridge
python bridge.py --password '<MQTT密码>'
```

---

## 10. 接入小丁大模型服务

小丁交付地址后，预计为：

```text
http://127.0.0.1:5001/alert
```

因为 HA 运行在 Docker 容器内，应使用：

```text
http://host.docker.internal:5001/alert
```

在 `configuration.yaml` 末尾添加：

```yaml
rest_command:
  yindun_cloud_alert:
    url: "http://host.docker.internal:5001/alert"
    method: POST
    headers:
      content-type: "application/json"
    payload: "{{ payload_json }}"
```

编辑：

```text
E:\iot\deploy\local_stack\homeassistant\automations.yaml
```

追加：

```yaml
- id: yindun_event_to_cloud
  alias: "隐盾康灵 异常事件发送到云端"
  mode: queued
  trigger:
    - platform: mqtt
      topic: "yindun/v1/esp32c5-csi-demo/event"
  condition:
    - condition: template
      value_template: >-
        {{ trigger.payload_json.event in
           ['fall_candidate', 'sedentary_candidate', 'long_still'] }}
  action:
    - service: rest_command.yindun_cloud_alert
      data:
        payload_json: "{{ trigger.payload }}"
```

检查并重启：

```powershell
docker exec yindun-homeassistant python -m homeassistant --script check_config --config /config
cd E:\iot\deploy\local_stack
docker compose restart homeassistant
```

---

## 11. 手动测试异常事件

### 11.1 疑似跌倒事件

```powershell
$payload = Get-Content 'E:\iot\testdata\event_fall_candidate.json' -Raw
docker exec yindun-mosquitto mosquitto_pub -h localhost -u yindun -P '<MQTT密码>' -t 'yindun/v1/esp32c5-csi-demo/event' -m "$payload"
```

如果 PowerShell 引号导致失败，先直接测试小丁接口：

```powershell
$payload = Get-Content 'E:\iot\testdata\event_fall_candidate.json' -Raw
Invoke-RestMethod -Uri 'http://127.0.0.1:5001/alert' -Method Post -ContentType 'application/json' -Body $payload
```

### 11.2 查看自动化日志

```powershell
docker compose logs --tail 100 homeassistant
```

HA 中进入“设置 -> 自动化与场景”，查看该自动化运行轨迹。

---

## 12. 保持原三栏仪表盘

当前仪表盘：

```powershell
cd E:\iot\tools\local_dashboard
python server.py
```

浏览器：

```text
http://127.0.0.1:8088
```

不要再大改布局。只允许：

- 修参数名称。
- 修真实数据映射。
- 增加雷达接入状态。
- 修交互错误。

不允许：

- 加长篇内部逻辑说明。
- 显示不存在的距离。
- 把活动强度当概率。
- 雷达未接入时阻止 CSI 状态显示。

---

## 13. 每次工作启动顺序

1. 启动 Docker Desktop。
2. 启动本地栈：

```powershell
cd E:\iot\deploy\local_stack
docker compose up -d
```

3. 启动 MQTT 订阅窗口。
4. 没有真实板子时运行 `replay.py`。
5. 有真实板子时让小甲运行 CSI bridge，再运行 `mqtt_bridge/bridge.py`。
6. 需要本地三栏界面时运行 `local_dashboard/server.py`。
7. 小丁服务启动后测试异常自动化。

停止：

```powershell
cd E:\iot\deploy\local_stack
docker compose stop
```

不要随意执行 `docker compose down -v`，它可能删除持久化数据。

---

## 14. 你什么时候向谁交付

### 给小甲

```text
Broker IP：
端口：1883
用户名：yindun
密码：私下发送
MQTT 主题：
状态发布测试截图：
```

### 给小乙

```text
radar_state.json 目标路径
雷达字段要求
融合冲突在 HA 中的显示结果
```

### 给小丁

```text
HA 调用地址要求：http://host.docker.internal:5001/alert
事件主题：yindun/v1/esp32c5-csi-demo/event
允许事件：fall_candidate / sedentary_candidate / long_still
```

---

## 15. 完成验收

- [ ] Docker 重启后 Mosquitto 和 HA 自动恢复。
- [ ] MQTT 禁止匿名访问。
- [ ] `state_demo.jsonl` 可循环回放。
- [ ] HA 实体随 empty/active/still 更新。
- [ ] 雷达未接入显示“待接入”，距离为空。
- [ ] 真实 CSI 能替代回放数据。
- [ ] event 主题只在事件变化时发布。
- [ ] 异常事件能调用小丁接口。
- [ ] 本地仪表盘仍可运行。
- [ ] 密码没有提交到 Git。

---

## 16. 常见错误

### Docker Desktop 启动失败

检查 BIOS 虚拟化、WSL 2 和 Windows 功能。不要反复修改项目代码。

### Mosquitto 容器不断重启

查看：

```powershell
docker compose logs mosquitto
```

通常是 password 文件不存在或配置路径错误。

### HA 连接不上 MQTT

先用容器内 `mosquitto_pub/sub` 验证 Broker，再检查 `host.docker.internal`、端口、用户和密码。

### HA YAML 报错

YAML 只能使用空格缩进，不能用 Tab。运行 check_config 后再重启。

### HA 调不到小丁服务

确认小丁服务监听 `0.0.0.0:5001`，Windows 防火墙允许 Python，HA URL 使用 `host.docker.internal`。

### 两个 bridge 相互覆盖数据

CSI 写 `dashboard_state.json`，雷达写 `radar_state.json`，MQTT bridge 负责合并。不要让两个程序写同一文件。
