# 小丙：MQTT、Home Assistant、仪表盘与状态机具体操作手册

> 当前版本明确采用 CSI-only 主线并暂缓 LD2410D。小丙继续使用已经跑通的 Windows HassWP 2026.3.3 和 Windows Mosquitto，不迁移 Docker。她负责离线回放、MQTT、Home Assistant、现有三栏仪表盘、CSI-only 状态机和异常事件转发。雷达文件不存在也必须正常运行。
>
> 本手册采用“保留旧成果，追加新主线”：原来的 `Radar Presence`、`home/radar/presence` 和开关灯自动化可以保留；新项目统一接口使用 `yindun/v1/esp32c5-csi-demo/`。不要删除已经验证成功的 HassWP MQTT 兼容补丁，也不要升级 HassWP 或其 Python 依赖。

## 1. 你的输入、输出和依赖

【可以立即开始】备份现有环境、配置 Windows Mosquitto、检查 HassWP、JSON 回放，不需要开发板。  
【需要等待小乙】状态机正式接入前需要小乙的规则代码和事件样例；但基础 MQTT/HA 不等待。  
【需要等待小甲】真实数据替换回放时才需要小甲运行 CSI bridge。  
【需要等待小丁】异常事件自动调用豆包时需要小丁提供 `/alert` 地址；基础展示不等待。

四台电脑的当前网络数据流：

```text
小甲电脑（C5 + CSI bridge + HTTP 8088）
        -> 小丙电脑（bridge_final.py + Mosquitto 1883 + HassWP 8123）
        -> 小丁电脑（/alert 5001）

小乙电脑通过 Git/共享文件交付规则和阈值，不进入实时网络链路。
```

联调时四台电脑必须连接同一个可互访的路由器或热点。不要使用开启客户端隔离的访客 Wi-Fi，也不要让小甲和小丙连接不同网络。

交付物：

```text
Windows Mosquitto 的 mosquitto.conf 和 password 文件备份（password 不得提交 Git）
HassWP config\configuration.yaml
HassWP config\automations.yaml
E:\iot\tools\mqtt_bridge\replay.py
E:\iot\tools\mqtt_bridge\bridge_final.py
E:\iot\testdata\state_demo.jsonl
MQTT、HA、真实 CSI、事件自动化截图和 Windows 启动说明
```

## 2. 第一次操作前确认路径并完整备份

【前置条件】无。  
【等待他人】不需要。

### 2.1 确认现有安装目录

以前成功运行时使用的默认路径是：

```text
HassWP：D:\wulianwang_design\hasswp
HA 配置：D:\wulianwang_design\hasswp\config
Mosquitto：D:\mosquitto
```

先在 PowerShell 检查：

```powershell
$HaDir = 'D:\wulianwang_design\hasswp'
$HaConfigDir = Join-Path $HaDir 'config'
$MosquittoDir = 'D:\mosquitto'

Get-Item $HaDir
Get-Item (Join-Path $HaDir 'hass.cmd')
Get-Item $HaConfigDir
Get-Item (Join-Path $MosquittoDir 'mosquitto.exe')
Get-Item (Join-Path $MosquittoDir 'mosquitto_pub.exe')
Get-Item (Join-Path $MosquittoDir 'mosquitto_sub.exe')
Get-Item (Join-Path $MosquittoDir 'mosquitto_passwd.exe')
```

【这一步在干什么】确认后面命令使用的是她电脑上的真实安装目录，防止把配置写到错误位置。

如果出现“找不到路径”，不要重新安装，也不要继续复制命令。先在文件资源管理器找到实际的 `hass.cmd` 和 `mosquitto.exe`，然后修改上面三个变量。例如实际 HassWP 在 `D:\hasswp`：

```powershell
$HaDir = 'D:\hasswp'
$HaConfigDir = Join-Path $HaDir 'config'
```

后续每次重新打开 PowerShell，都要重新定义这些变量。

### 2.2 完整备份旧环境

先关闭 HassWP 和 Mosquitto 窗口，再执行：

```powershell
$BackupRoot = 'E:\iot\backups\小丙_Windows_HA_MQTT_迁移前'
New-Item -ItemType Directory -Force $BackupRoot | Out-Null
Copy-Item -LiteralPath $HaDir -Destination (Join-Path $BackupRoot 'hasswp') -Recurse -Force
Copy-Item -LiteralPath $MosquittoDir -Destination (Join-Path $BackupRoot 'mosquitto') -Recurse -Force
Get-ChildItem -LiteralPath $BackupRoot
```

【这一步在干什么】保存已经验证成功的 HassWP、`hass_2026_3.py` MQTT 兼容补丁、旧雷达实体、旧自动化和 Mosquitto 配置。如果后面配置错误，可以从备份恢复，不需要重做以前的排障。

确认备份目录下能看到 `hasswp` 和 `mosquitto` 两个目录后再继续。

### 2.3 确认 Python 和 MQTT Python 库

```powershell
python --version
python -m pip install paho-mqtt
python -c "import paho.mqtt.client as mqtt; print('paho-mqtt OK')"
```

【这一步在干什么】`replay.py` 和 `bridge_final.py` 在 Windows 主机上运行，需要 `paho-mqtt` 连接 Mosquitto。

Python 3.12 是推荐版本。如果当前 Python 3.13 能显示 `paho-mqtt OK`，可以继续使用，不必卸载。

## 3. 配置现有 Windows Mosquitto

【前置条件】第 2 节备份完成。  
【等待他人】不需要。  
【完成后记录】MQTT 地址和账号供后续 ESP32-C5 直接发布 MQTT 时使用；当前电脑端 CSI 主线由小丙自己的 `bridge_final.py` 连接本机 Broker，不要求小甲电脑直接连接 MQTT。不要发送密码截图。

### 3.1 确认没有两个 Broker 抢占端口

```powershell
Get-NetTCPConnection -LocalPort 1883 -ErrorAction SilentlyContinue |
    Select-Object LocalAddress, LocalPort, State, OwningProcess
Get-Service | Where-Object { $_.Name -match 'mosquitto' -or $_.DisplayName -match 'mosquitto' }
```

【这一步在干什么】确认 1883 是否已被旧 Mosquitto 服务占用。两个 Broker 不能同时使用同一端口。

如果已有 Mosquitto 服务运行，先停止：

```powershell
$service = Get-Service | Where-Object { $_.Name -match 'mosquitto' -or $_.DisplayName -match 'mosquitto' } | Select-Object -First 1
if ($service) { Stop-Service -Name $service.Name }
```

如果没有服务但端口仍被占用，记录 `OwningProcess` 并查看：

```powershell
Get-Process -Id <OwningProcess数字>
```

确认它确实是旧 `mosquitto.exe` 后，关闭对应窗口。不要结束不认识的系统进程。

### 3.2 创建 MQTT 用户和密码文件

```powershell
& (Join-Path $MosquittoDir 'mosquitto_passwd.exe') -c (Join-Path $MosquittoDir 'password') yindun
Get-Item (Join-Path $MosquittoDir 'password')
```

按提示输入两次团队内部 MQTT 密码。输入时终端不显示字符是正常现象。

【这一步在干什么】创建统一账号 `yindun`，供 HA、回放程序、状态机 bridge 和后续设备使用。密码文件不得提交 Git 或发送截图。

以后只是修改同一用户密码时，不要再加 `-c`：

```powershell
& (Join-Path $MosquittoDir 'mosquitto_passwd.exe') (Join-Path $MosquittoDir 'password') yindun
```

### 3.3 修改 Mosquitto 配置

```powershell
notepad (Join-Path $MosquittoDir 'mosquitto.conf')
```

保留原文件中确实需要的内容，并确认以下配置只出现一次：

```conf
listener 1883 0.0.0.0
allow_anonymous false
password_file D:/mosquitto/password
persistence true
persistence_location D:/mosquitto/data/
log_dest stdout
connection_messages true
log_timestamp true
```

如果 `$MosquittoDir` 不是 `D:\mosquitto`，必须把两个路径换成实际完整路径，并使用 `/`。

```powershell
New-Item -ItemType Directory -Force (Join-Path $MosquittoDir 'data') | Out-Null
```

【这一步在干什么】允许局域网连接、禁止匿名访问、保存保留消息，并把日志显示到前台窗口。

### 3.4 前台启动 Mosquitto

新开 PowerShell，重新写入实际的 `$MosquittoDir` 后运行：

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto.exe') -c (Join-Path $MosquittoDir 'mosquitto.conf') -v
```

【这一步在干什么】让 Broker 在前台运行，所有连接、密码和端口错误会直接显示。这个窗口不要关闭。

正常时应看到类似：

```text
Opening ipv4 listen socket on port 1883
mosquitto version ... running
```

常见错误：

- `Address already in use`：返回 3.1，关闭另一个 Broker。
- `Unable to open pwfile`：返回 3.3，检查 `password_file`。
- `Permission denied`：检查数据目录权限，必要时用管理员 PowerShell 验证。

### 3.5 放行 Windows 防火墙

以管理员身份打开 PowerShell，执行一次：

```powershell
New-NetFirewallRule -DisplayName 'Yindun MQTT 1883' -Direction Inbound -Protocol TCP -LocalPort 1883 -Action Allow
```

如果提示同名规则已存在，检查即可：

```powershell
Get-NetFirewallRule -DisplayName 'Yindun MQTT 1883'
```

【这一步在干什么】允许小甲或最终 ESP32-C5 从局域网访问这台电脑上的 Broker。

## 4. 验证 Windows MQTT

【前置条件】Mosquitto 前台窗口正在运行。  
【等待他人】不需要。  
【完成后交给】成功截图交小丁；Broker 信息交小甲。

### 4.1 验证匿名连接被拒绝

新开 PowerShell：

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto_pub.exe') -h 127.0.0.1 -p 1883 -t 'yindun/test' -m 'anonymous-should-fail'
```

应出现 `Not authorized`、`Connection Refused` 或类似失败信息。

【这一步在干什么】确认 `allow_anonymous false` 真的生效。

### 4.2 使用账号密码发布和订阅

窗口 1：

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto_sub.exe') -h 127.0.0.1 -p 1883 -u yindun -P '<MQTT密码>' -t 'yindun/#' -v
```

窗口 2：

```powershell
$MosquittoDir = 'D:\mosquitto'
& (Join-Path $MosquittoDir 'mosquitto_pub.exe') -h 127.0.0.1 -p 1883 -u yindun -P '<MQTT密码>' -t 'yindun/test' -m 'hello'
```

窗口 1 必须出现：

```text
yindun/test hello
```

截图保存为 `C_01_MQTT发布订阅成功.png`。不要把包含真实密码的命令行截进去。

### 4.3 记录后续设备直连 MQTT 时使用的地址

运行 `ipconfig`，找到当前联网网卡的 IPv4，例如 `192.168.1.20`。记录：

```text
Broker：小丙电脑当前局域网 IPv4（后续设备直连 MQTT 时使用）
端口：1883
用户名：yindun
密码：私下提供
主题前缀：yindun/v1/esp32c5-csi-demo/
```

当前 `bridge_final.py` 与 Mosquitto 同在小丙电脑，仍使用默认 `127.0.0.1`。不要把 `127.0.0.1` 交给其他电脑，它只代表本机。

## 5. 启动和检查现有 Windows HassWP

【前置条件】Mosquitto 已通过第 4 节验证。  
【等待他人】不需要。

### 5.1 确认 MQTT 兼容补丁仍在

```powershell
$HaDir = 'D:\wulianwang_design\hasswp'
Get-Item (Join-Path $HaDir 'python\Lib\site-packages\hass_win\hass_2026_3.py')
Select-String -Path (Join-Path $HaDir 'python\Lib\site-packages\hass_win\hass_2026_3.py') -Pattern '_PollingBridge|mqtt-poll-bridge'
```

【这一步在干什么】确认以前已经成功的 Windows MQTT 兼容修复没有丢失。找到 `_PollingBridge` 或 `mqtt-poll-bridge` 即可，不要重复添加补丁，也不要改成 `SelectorEventLoop`。

### 5.2 启动 HassWP

新开 PowerShell：

```powershell
$HaDir = 'D:\wulianwang_design\hasswp'
Set-Location $HaDir
& (Join-Path $HaDir 'hass.cmd')
```

【这一步在干什么】启动现有 Home Assistant。保留这个窗口用于查看启动日志。

打开 `http://127.0.0.1:8123`。如果能看到原来的 Radar Presence 或“雷达监控”仪表盘，说明旧成果仍在。

### 5.3 修改现有 MQTT 集成连接信息

在 HA 中依次操作：

1. 打开“设置”。
2. 打开“设备与服务”。
3. 找到 MQTT 集成。
4. 点击“配置”或“重新配置”。
5. Broker 填 `127.0.0.1`。
6. 端口填 `1883`。
7. 用户名填 `yindun`。
8. 密码填第 3.2 节设置的密码。
9. 保存。

【这一步在干什么】HA 和 Mosquitto 在同一台 Windows 电脑上，因此使用 `127.0.0.1`，不要使用 Docker 专用的 `host.docker.internal`。

如果没有 MQTT 集成，点击“添加集成”，搜索 MQTT，填写同样信息。

### 5.4 验证 HA 已连接 MQTT

Mosquitto 前台窗口应出现 Home Assistant 客户端连接；HA 的 MQTT 集成应显示正常。

如果再次出现 `NotImplementedError`：

1. 停止 HA。
2. 确认第 5.1 节能找到 `_PollingBridge`。
3. 从第 2.2 节备份恢复或对比 `hass_2026_3.py`。
4. 不要切换到 `SelectorEventLoop`，以前已验证它会使 HA 的 subprocess 启动失败。

FFmpeg 找不到文件与 MQTT、CSI 主线无关；只要 HA 能启动且 MQTT 正常，可以暂时忽略。

## 6. 先做离线回放

【前置条件】MQTT、HA 正常。  
【等待他人】不需要，不等小甲开发板。  
【完成后交给】回复小甲“离线 MQTT/HA 已通过”；截图交小丁。

### 6.1 创建离线状态样例

创建 `E:\iot\testdata\state_demo.jsonl`，每行一个 JSON：

```jsonl
{"schema_version":"1.0","device_id":"esp32c5-csi-demo","presence":false,"motion":"none","event":"empty","activity_score":8,"micro_motion_level":"unknown","radar_available":false,"radar_presence":null,"radar_motion":null,"radar_distance_m":null,"state_duration_s":12,"mode":"csi_only","reason_codes":["RADAR_UNAVAILABLE"]}
{"schema_version":"1.0","device_id":"esp32c5-csi-demo","presence":true,"motion":"active","event":"active","activity_score":62,"micro_motion_level":"unknown","radar_available":false,"radar_presence":null,"radar_motion":null,"radar_distance_m":null,"state_duration_s":5,"mode":"csi_only","reason_codes":["CSI_MOTION_TRUE","RADAR_UNAVAILABLE"]}
{"schema_version":"1.0","device_id":"esp32c5-csi-demo","presence":true,"motion":"still","event":"still","activity_score":18,"micro_motion_level":"medium","radar_available":false,"radar_presence":null,"radar_motion":null,"radar_distance_m":null,"state_duration_s":40,"mode":"csi_only","reason_codes":["CSI_PRESENCE_TRUE","RADAR_UNAVAILABLE"]}
```

【这一步在干什么】用三行数据反复模拟“无人 -> 有人活动 -> 有人静止”，在开发板尚未接入时先证明 MQTT、HA 实体和仪表盘链路正常。`radar_available=false` 表示当前没有雷达，但系统仍正常运行。

### 6.2 创建 MQTT 回放程序

创建目录并用记事本打开文件：

```powershell
New-Item -ItemType Directory -Force 'E:\iot\tools\mqtt_bridge' | Out-Null
notepad 'E:\iot\tools\mqtt_bridge\replay.py'
```

写入：

```python
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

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

    lines = [line for line in Path(args.file).read_text(encoding="utf-8").splitlines() if line.strip()]
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="yindun-replay")
    client.username_pw_set(args.username, args.password)
    client.connect(args.host, args.port, 60)
    client.loop_start()
    try:
        while True:
            for line in lines:
                payload = json.loads(line)
                body = json.dumps(payload, ensure_ascii=False)
                topic = f"yindun/v1/{payload['device_id']}/state"
                client.publish(topic, body, qos=1, retain=True).wait_for_publish()
                print(f"publish {payload['event']} -> {topic}")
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

【这一步在干什么】逐行读取 JSON，发布到统一状态主题，并使用 `retain=True` 保留最新状态。HA 即使晚一点启动，也能马上收到最后一条状态。

### 6.3 启动离线回放

```powershell
cd E:\iot\tools\mqtt_bridge
python replay.py --file E:\iot\testdata\state_demo.jsonl --password '<MQTT密码>' --loop
```

这个窗口不要关闭。正常时应循环出现：

```text
publish empty -> yindun/v1/esp32c5-csi-demo/state
publish active -> yindun/v1/esp32c5-csi-demo/state
publish still -> yindun/v1/esp32c5-csi-demo/state
```

同时第 4.2 节的 MQTT 订阅窗口应看到完整 JSON。

如果出现 `ConnectionRefusedError`，检查 Mosquitto 前台窗口是否仍在运行；如果出现 `Not authorized`，检查用户名和密码是否与第 3.2 节一致。

## 7. 配置 HA 实体和仪表盘

【前置条件】回放正在发布。  
【等待他人】不需要。

### 7.1 定位并再次备份 HA 配置

```powershell
$HaDir = 'D:\wulianwang_design\hasswp'
$HaConfigDir = Join-Path $HaDir 'config'
$ConfigurationFile = Join-Path $HaConfigDir 'configuration.yaml'
$AutomationsFile = Join-Path $HaConfigDir 'automations.yaml'

Copy-Item -LiteralPath $ConfigurationFile -Destination "$ConfigurationFile.before_csi.bak" -Force
if (Test-Path -LiteralPath $AutomationsFile) {
    Copy-Item -LiteralPath $AutomationsFile -Destination "$AutomationsFile.before_csi.bak" -Force
}
Get-Item $ConfigurationFile
```

【这一步在干什么】只备份 HA 配置文件，方便发生 YAML 缩进错误时快速恢复，不影响整个 HassWP 备份。

### 7.2 检查顶层配置是否已经存在

```powershell
Select-String -LiteralPath $ConfigurationFile -Pattern '^mqtt:|^automation:'
```

处理规则：

1. 如果已有 `automation: !include automations.yaml`，不要再添加第二行。
2. 如果完全没有顶层 `automation:`，在文件顶层添加 `automation: !include automations.yaml`。
3. 如果已有顶层 `mqtt:`，把下面的 `binary_sensor:` 和 `sensor:` 合并到现有 `mqtt:` 内，不能再建立第二个 `mqtt:`。
4. 原来的 `Radar Presence` 和旧开关灯自动化可以保留，不要删除。

【这一步在干什么】YAML 同一级重复出现两个 `mqtt:` 或两个 `automation:` 时，后一个可能覆盖前一个，导致旧实体或新实体消失。

### 7.3 添加 CSI MQTT 实体

用记事本打开：

```powershell
notepad $ConfigurationFile
```

保留原内容并加入以下配置。若已有 `mqtt:`，不要复制第一行 `mqtt:`，只合并其内部内容：

```yaml
automation: !include automations.yaml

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

    - name: "隐盾康灵 当前事件"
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

【这一步在干什么】把同一条 JSON 状态消息拆成“人体存在、运动状态、当前事件、活动强度、微动趋势、雷达状态、雷达距离、状态持续时间”等多个 HA 实体。

### 7.4 在 HA 页面检查配置

1. 保持 HassWP 正在运行。
2. 打开“开发者工具”。
3. 打开“YAML”。
4. 点击“检查配置”。
5. 必须看到配置有效或未发现错误。

【这一步在干什么】使用 HassWP 已经修补过的运行环境验证 YAML，避免直接调用内置 Python 绕过 Windows 兼容补丁。

如果当前页面没有“检查配置”按钮，就依靠第 7.1 节备份，按第 7.5 节正常重启并观察 HassWP 窗口。出现 YAML 行号错误时立即停止 HA、修改对应行，再重新启动。

### 7.5 重启 HassWP

1. 回到 HassWP 运行窗口。
2. 按一次 `Ctrl+C`。
3. 等待进程完全退出。
4. 重新运行：

```powershell
$HaDir = 'D:\wulianwang_design\hasswp'
Set-Location $HaDir
& (Join-Path $HaDir 'hass.cmd')
```

【这一步在干什么】让 HA 重新加载新的 MQTT 实体。不要通过关闭整个电脑的方式代替正常重启。

### 7.6 添加 HA 卡片并验收

1. 打开 `http://127.0.0.1:8123`。
2. 进入“开发者工具 -> 状态”。
3. 搜索名称包含“隐盾康灵”的新实体。
4. 确认运动状态按 `none -> active -> still` 循环变化。
5. 确认当前事件按 `empty -> active -> still` 循环变化。
6. 确认雷达状态显示“待接入”。
7. 确认雷达距离为空。
8. 编辑总览，添加“实体”卡片，放入人体存在、运动状态、当前事件、活动强度、微动趋势和雷达状态。
9. 添加“历史图表”卡片，至少选择人体存在、运动状态和当前事件。

【这一步在干什么】验证完整 JSON 已被 HA 正确拆分，而不是只验证旧 `Radar Presence` 的 ON/OFF。

截图保存为 `C_02_HA离线回放.png`。截图应同时包含多个 CSI 实体，雷达显示“待接入”。

【通知小甲】“离线 MQTT/HA 已通过，请启动 CSI bridge 和 HTTP 8088，把实时 dashboard_state.json 地址发给我并安排联调。”

## 8. 接收小乙规则

【前置条件】小乙交付 `csi_only_logic.py`、事件样例。  
【等待他人】需要等待小乙；等待期间第 2 至 7 节照常完成。  
【完成后交给】状态机接入结果交小乙复核。

### 8.1 检查交付文件

```powershell
Get-Item 'E:\iot\tools\csi_logic\csi_only_logic.py'
Get-Item 'E:\iot\testdata\event_fall_candidate.json'
Get-Item 'E:\iot\testdata\event_sedentary_candidate.json'
Get-Item 'E:\iot\testdata\event_long_still.json'
```

【这一步在干什么】确认小乙交付的规则和三类候选事件样例已经到位。小丙负责接入，不负责擅自改变事件含义。

### 8.2 运行小乙测试

```powershell
cd E:\iot\tools\csi_logic
python -m pytest -q
```

测试不通过时退回小乙，不要自行改变事件含义。

## 9. 创建最终 CSI-only MQTT bridge

【前置条件】小乙规则测试通过。  
【等待他人】代码编写不等待小甲；真实运行需要小甲启动 CSI bridge。  
【完成后交给】运行方法交小甲；候选事件交小丁。

### 9.1 创建正式 bridge 文件

```powershell
New-Item -ItemType Directory -Force 'E:\iot\tools\mqtt_bridge' | Out-Null
notepad 'E:\iot\tools\mqtt_bridge\bridge_final.py'
```

写入：

```python
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import paho.mqtt.client as mqtt


OUTPUT_PATH = Path(r"E:\iot\tools\mqtt_bridge\final_state.json")
DEVICE_ID = "esp32c5-csi-demo"
LAST_CSI_TS = None
LAST_CSI_CHANGED_AT = 0.0


def read_csi(csi_url: str, max_age_s: float = 3.0) -> dict | None:
    global LAST_CSI_TS, LAST_CSI_CHANGED_AT
    try:
        request = Request(csi_url, headers={"Cache-Control": "no-cache"})
        with urlopen(request, timeout=2.0) as response:
            data = json.loads(response.read().decode("utf-8"))
        if data.get("source") != "csi_bridge":
            return None
        remote_ts = data["ts"]
        if remote_ts != LAST_CSI_TS:
            LAST_CSI_TS = remote_ts
            LAST_CSI_CHANGED_AT = time.monotonic()
        if time.monotonic() - LAST_CSI_CHANGED_AT > max_age_s:
            return None
        return data
    except (OSError, KeyError, ValueError, json.JSONDecodeError, URLError):
        return None


class Tracker:
    def __init__(self) -> None:
        self.base_event = None
        self.started = time.monotonic()
        self.strong_activity_seen = False
        self.emitted = set()

    def update(self, base_event, score, args):
        now = time.monotonic()
        if base_event != self.base_event:
            self.base_event = base_event
            self.started = now
            self.emitted.clear()
        duration = int(now - self.started)

        if base_event == "active" and score >= args.strong_activity_score:
            self.strong_activity_seen = True
        if base_event in ("empty", "sensor_degraded"):
            self.strong_activity_seen = False
            return duration, None, []
        if base_event == "still":
            if self.strong_activity_seen and duration >= args.fall_quiet_seconds and "fall_candidate" not in self.emitted:
                self.emitted.add("fall_candidate")
                self.strong_activity_seen = False
                return duration, "fall_candidate", ["STRONG_ACTIVITY_THEN_STILL", "STATE_DURATION_EXCEEDED"]
            if duration >= args.sedentary_seconds and "sedentary_candidate" not in self.emitted:
                self.emitted.add("sedentary_candidate")
                return duration, "sedentary_candidate", ["STATE_DURATION_EXCEEDED"]
            if duration >= args.long_still_seconds and "long_still" not in self.emitted:
                self.emitted.add("long_still")
                return duration, "long_still", ["STATE_DURATION_EXCEEDED"]
        return duration, None, []


def normalize(csi: dict | None) -> dict:
    if csi is None:
        return {
            "presence": None,
            "motion": "unknown",
            "event": "sensor_degraded",
            "activity_score": 0,
            "micro_motion_level": "unknown",
            "reason_codes": ["CSI_UNAVAILABLE", "RADAR_UNAVAILABLE"],
        }

    presence_raw = bool(csi.get("fused_presence", csi.get("presence", False)))
    motion_raw = bool(csi.get("fused_motion", csi.get("motion", False)))
    presence = presence_raw or motion_raw
    motion = "active" if motion_raw else "still" if presence else "none"
    event = "active" if motion == "active" else "still" if motion == "still" else "empty"
    reasons = ["RADAR_UNAVAILABLE"]
    if presence_raw:
        reasons.append("CSI_PRESENCE_TRUE")
    if motion_raw:
        reasons.append("CSI_MOTION_TRUE")
    score = max(0, min(100, int(csi.get("energy", 0))))
    if score >= 70:
        reasons.append("CSI_ACTIVITY_HIGH")
    return {
        "presence": presence,
        "motion": motion,
        "event": event,
        "activity_score": score,
        "micro_motion_level": csi.get("micro_motion_level", "unknown"),
        "reason_codes": reasons,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default="yindun")
    parser.add_argument("--password", required=True)
    parser.add_argument("--csi-url", required=True)
    parser.add_argument("--strong-activity-score", type=int, default=70)
    parser.add_argument("--fall-quiet-seconds", type=int, default=30)
    parser.add_argument("--long-still-seconds", type=int, default=300)
    parser.add_argument("--sedentary-seconds", type=int, default=1800)
    args = parser.parse_args()

    state_topic = f"yindun/v1/{DEVICE_ID}/state"
    event_topic = f"yindun/v1/{DEVICE_ID}/event"
    status_topic = f"yindun/v1/{DEVICE_ID}/status"
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="yindun-csi-only-bridge")
    client.username_pw_set(args.username, args.password)
    client.will_set(status_topic, json.dumps({"online": False}), qos=1, retain=True)
    client.connect(args.host, args.port, 60)
    client.loop_start()
    client.publish(status_topic, json.dumps({"online": True}), qos=1, retain=True)

    tracker = Tracker()
    last_base_event = None
    try:
        while True:
            state = normalize(read_csi(args.csi_url))
            duration, care_event, care_reasons = tracker.update(state["event"], state["activity_score"], args)
            payload = {
                "schema_version": "1.0",
                "device_id": DEVICE_ID,
                "timestamp_ms": int(time.time() * 1000),
                "presence": state["presence"],
                "motion": state["motion"],
                "event": state["event"],
                "activity_score": state["activity_score"],
                "micro_motion_level": state["micro_motion_level"],
                "radar_available": False,
                "radar_presence": None,
                "radar_motion": None,
                "radar_distance_m": None,
                "state_duration_s": duration,
                "mode": "csi_only" if state["event"] != "sensor_degraded" else "unavailable",
                "reason_codes": state["reason_codes"],
            }
            OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            body = json.dumps(payload, ensure_ascii=False)
            client.publish(state_topic, body, qos=1, retain=True)
            if payload["event"] != last_base_event:
                client.publish(event_topic, body, qos=1, retain=False)
                last_base_event = payload["event"]
            if care_event:
                event_payload = dict(payload)
                event_payload.update({
                    "event_id": f"{DEVICE_ID}-{int(time.time())}-{care_event}",
                    "previous_event": payload["event"],
                    "event": care_event,
                    "reason_codes": payload["reason_codes"] + care_reasons,
                    "requires_notification": True,
                })
                client.publish(event_topic, json.dumps(event_payload, ensure_ascii=False), qos=1, retain=False)
                print(f"care event -> {care_event}")
            print(f"event={payload['event']} duration={duration}s score={payload['activity_score']}")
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

【这一步在干什么】小甲和小丙使用不同电脑，因此小丙不能读取小甲电脑的本地磁盘路径。程序每秒通过局域网 HTTP 读取小甲提供的 `dashboard_state.json`，转换成统一 JSON 状态并发布到小丙电脑的 MQTT；如果远端 `ts` 连续 3 秒没有变化或网络断开，就自动输出 `sensor_degraded`；达到演示阈值时发布候选事件。

### 9.2 先做语法检查

```powershell
python -m py_compile 'E:\iot\tools\mqtt_bridge\bridge_final.py'
```

没有输出表示语法通过。若报错，按行号修正后再继续。

## 10. 接入小甲真实 CSI

【前置条件】小甲运行 CSI bridge，并在小甲电脑开放实时 JSON 地址；你已完成第 9 节。  
【需要同时在线】小甲、小丙。  
【完成后交给】真实状态截图交小乙、小丁。

### 10.1 停止假数据

在 `replay.py` 窗口按一次 `Ctrl+C`，等待程序返回 PowerShell 提示符。

【这一步在干什么】确保 MQTT 中只有一个状态发布者。回放和真实 bridge 同时运行会让 HA 状态来回跳变。

### 10.2 等小甲启动 CSI bridge

让小甲运行 CSI bridge 和 HTTP 服务，并向小丙提供地址，例如：

```text
http://192.168.1.20:8088/dashboard_state.json
```

在小丙电脑 PowerShell 测试：

```powershell
$CsiUrl = 'http://<小甲电脑IP>:8088/dashboard_state.json'
$state = Invoke-RestMethod -Uri $CsiUrl -Headers @{ 'Cache-Control' = 'no-cache' }
$state | ConvertTo-Json -Depth 6
```

连续执行两次，`ts` 应持续更新，JSON 中应有：

```json
"source": "csi_bridge"
```

【这一步在干什么】确认四台电脑之间的第一段网络链路“小甲电脑 -> 小丙电脑”已经打通，而且读取的是实时 CSI，不是静态模拟数据。

如果访问失败，依次检查：

1. 四台电脑是否连接同一个路由器或热点。
2. 小甲 HTTP 服务是否使用 `--host 0.0.0.0` 启动。
3. 小甲是否放行 TCP 8088 防火墙。
4. 小甲 IP 是否因重新联网发生变化。

### 10.3 启动正式 bridge

```powershell
cd E:\iot\tools\mqtt_bridge
python bridge_final.py --password '<MQTT密码>' --csi-url 'http://<小甲电脑IP>:8088/dashboard_state.json'
```

正常时每秒输出 `event=... duration=... score=...`。同时检查：

1. MQTT 订阅窗口持续收到 `/state`。
2. HA 新实体不再按固定 2 秒循环，而是跟随真人状态。
3. 雷达状态仍为“待接入”，距离为空。

### 10.4 测试四个基础场景

按顺序测试，每项保持约 10 秒：

1. 房间无人：HA 预期 `empty`、人体不存在。
2. 有人明显活动：预期 `active`、活动强度升高。
3. 有人保持相对静止：预期 `still`。
4. 人离开：预期回到 `empty`。

【这一步在干什么】证明真实 CSI 已经替代离线回放，并且基础状态变化符合现场情况。

### 10.5 测试 CSI 断开降级

让小甲停止 CSI bridge 或断开 C5。记录时间，3 秒内检查：

```text
event = sensor_degraded
mode = unavailable
reason_codes 包含 CSI_UNAVAILABLE
```

恢复小甲 bridge 后，应自动回到实际状态，不需要重启 MQTT 或 HA。

### 10.6 使用演示阈值验证候选事件

先按 `Ctrl+C` 停止普通参数的 `bridge_final.py`，再运行：

```powershell
python bridge_final.py --password '<MQTT密码>' --csi-url 'http://<小甲电脑IP>:8088/dashboard_state.json' --strong-activity-score 55 --fall-quiet-seconds 10 --long-still-seconds 20 --sedentary-seconds 40
```

截图必须注明“演示阈值”。正式演示前按小乙 `thresholds_v1.json` 确认参数。

## 11. 接入小丁服务

【前置条件】小丁回复 `/health` 正常，并说明通知服务运行在哪台电脑。  
【等待他人】必须等待小丁服务。  
【完成后交给】完整闭环交小丁录屏。

### 11.1 确定 `/alert` 地址

四个人使用不同电脑，因此必须使用小丁电脑的局域网 IPv4，例如：

```text
http://192.168.1.30:5001/alert
```

小丁必须让 Flask 监听 `0.0.0.0` 并放行防火墙 5001 端口。

先在小丙电脑直接测试地址：

```powershell
Invoke-RestMethod -Uri 'http://<小丁电脑IP>:5001/health'
```

必须成功后再配置 HA。不要填写 `127.0.0.1`，因为在小丙电脑上它会指向小丙自己，而不是小丁。

【这一步在干什么】确定 Windows HA 能真正访问小丁服务。Windows 本机不使用 `host.docker.internal`。

### 11.2 配置 HA REST 调用

在现有 `configuration.yaml` 加入以下内容。如果文件中已有顶层 `rest_command:`，只在其内部添加 `yindun_cloud_alert:`，不能建立第二个顶层 `rest_command:`：

```yaml
rest_command:
  yindun_cloud_alert:
    url: "http://<小丁电脑IP>:5001/alert"
    method: POST
    headers:
      content-type: "application/json"
    payload: "{{ payload_json }}"
```

把 `<小丁电脑IP>` 换成小丁实际 IPv4，不要保留尖括号。

【这一步在干什么】在 HA 中建立一个可复用服务，把 MQTT 事件原样 POST 给小丁的通知程序。

### 11.3 添加 MQTT 事件自动化

备份并打开现有 `automations.yaml`：

```powershell
$HaDir = 'D:\wulianwang_design\hasswp'
$AutomationsFile = Join-Path $HaDir 'config\automations.yaml'
if (Test-Path -LiteralPath $AutomationsFile) {
    Copy-Item -LiteralPath $AutomationsFile -Destination "$AutomationsFile.before_alert.bak" -Force
}
notepad $AutomationsFile
```

不要删除旧 `Radar Light On` 和 `Radar Light Off`。在文件末尾追加：

```yaml
- id: yindun_event_to_cloud
  alias: "隐盾康灵 异常候选发送到通知服务"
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

【这一步在干什么】只转发 `fall_candidate`、`sedentary_candidate`、`long_still` 三类候选事件，普通 `empty/active/still` 不会触发手机通知。

### 11.4 检查配置并重启 HassWP

1. 在 HA 中打开“开发者工具 -> YAML”。
2. 点击“检查配置”。
3. 检查通过后，回到 HassWP 窗口按 `Ctrl+C`。
4. 等待退出后重新运行 `hass.cmd`。

如果页面没有检查按钮，按同样方式重启并观察启动窗口；一旦出现 YAML 行号错误，立即停止并修正。

### 11.5 使用小乙事件样例测试完整闭环

先确认第 4.2 节 MQTT 订阅窗口和小丁服务窗口都开着，然后运行：

```powershell
$MosquittoDir = 'D:\mosquitto'
$payload = Get-Content 'E:\iot\testdata\event_fall_candidate.json' -Raw
$payload | & (Join-Path $MosquittoDir 'mosquitto_pub.exe') -h 127.0.0.1 -p 1883 -u yindun -P '<MQTT密码>' -t 'yindun/v1/esp32c5-csi-demo/event' -s
```

使用 `-s` 从标准输入读取 JSON，可以避免 PowerShell 对引号再次转义。

依次检查：

1. MQTT 订阅窗口收到 `fall_candidate`。
2. HA 中该自动化的“上次触发”时间更新。
3. HA 自动化轨迹显示 `rest_command.yindun_cloud_alert` 已调用。
4. 小丁 Flask 终端出现 `POST /alert`。
5. 手机收到通知，或在未配置真实 SendKey 时看到明确降级结果。

【这一步在干什么】验证完整的 `JSON -> MQTT -> HA -> /alert -> 豆包/固定模板 -> 手机` 软件闭环，不依赖开发板。

## 12. 保持现有本地仪表盘

【前置条件】小甲 CSI bridge 运行。  
【等待他人】需要小甲实时数据。  
【完成后交给】截图交小丁。

现有三栏仪表盘和真实 JSON 在小甲电脑运行。小甲启动：

```powershell
cd E:\iot\tools\local_dashboard
python server.py --host 0.0.0.0 --port 8088
```

小丙在自己的浏览器打开：

```text
http://<小甲电脑IP>:8088
```

【这一步在干什么】小丙通过局域网查看小甲电脑上的现有三栏仪表盘，不复制实时状态文件，也不在小丙电脑另开一个没有数据的仪表盘。

保留当前三栏布局，不继续重做。页面显示真实 CSI；雷达仅显示“待接入”，不显示冗长内部说明。

## 13. 完成标准

```text
[ ] Mosquitto 禁止匿名并通过 pub/sub
[ ] 当前主线为 CSI-only，未连接 LD2410D
[ ] 四台电脑位于同一可互访局域网
[ ] HA 实体和历史图表能显示离线回放
[ ] 小甲电脑的 `/dashboard_state.json` 能从小丙电脑访问
[ ] 已通知小甲可以交付真实 CSI
[ ] 小乙规则测试通过并接入 bridge_final.py
[ ] replay.py 已被真实数据替代
[ ] 雷达不存在时系统正常运行
[ ] C5 断开后 3 秒内 sensor_degraded
[ ] 候选事件能调用小丁服务
[ ] 现有三栏仪表盘保持可用
[ ] HA 使用小丁电脑真实 IPv4 调用 `/alert`
[ ] 密码文件和真实密码未提交 Git
```
