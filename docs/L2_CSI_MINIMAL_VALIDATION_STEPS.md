# L2：CSI 最小验证与截图完整操作流程

## 一、阶段目标

本阶段目标不是完成最终系统，而是拿到能放进项目记录/PPT 的证据：

```text
ESP32-C5 能运行 Wi-Fi CSI / esp-radar / esp_wifi_sensing 相关示例；
能连接 Wi-Fi；
能输出 CSI 波形、ACTIVE / INACTIVE、someone / noneone、move / static 或诊断数据；
能保存无人、有人走动、有人静止三类截图。
```

## 二、当前硬件条件是否够

当前只有一套 ESP-SensairShuttle / ESP32-C5 开发板，也可以做。

乐鑫 ESP-CSI 官方说明中，CSI 获取方式包括：

```text
一个 ESP32 + 一个路由器
```

工作方式是：

```text
ESP32-C5 连接路由器/热点；
ESP32-C5 主动 ping 路由器；
ESP32-C5 接收路由器返回包中的 CSI 信息；
算法根据 CSI 变化判断环境中是否有人、是否运动。
```

所以本阶段不需要第二块 C5 板。

## 三、没有路由器能不能用手机热点

可以，用手机热点临时代替路由器。

但要知道区别：

```text
正式路由器：信号更稳定，适合最终演示和录视频。
手机热点：可以验证流程和截图，但 CSI 波形可能更抖，稳定性略差。
```

现阶段为了完成截图，手机热点可以用。

## 四、手机热点设置

### Android 手机

1. 打开“设置”。
2. 找到“个人热点 / 移动热点 / WLAN 热点”。
3. 设置热点名称，建议用英文和数字：

```text
YINDUN_CSI
```

4. 设置密码，建议简单一点：

```text
12345678
```

5. 如果有频段选择，优先选：

```text
2.4 GHz
```

6. 打开热点。
7. 关闭“自动关闭热点”或“无人连接自动关闭”。

### iPhone

1. 打开“设置”。
2. 进入“个人热点”。
3. 打开“允许其他人加入”。
4. 设置 Wi-Fi 密码，例如：

```text
12345678
```

5. 进入“设置 -> 个人热点”，打开：

```text
最大兼容性
```

说明：

```text
最大兼容性通常会让热点更偏向 2.4 GHz，兼容性更好。
```

### 热点使用注意

- 热点手机尽量固定放在桌面上，不要拿着走。
- 手机离 ESP32-C5 建议 1 到 3 米。
- 不要让很多设备同时连热点。
- 测试时尽量只让 ESP32-C5 连接这个热点。
- 手机不要锁屏后自动关闭热点。

## 五、推荐测试环境摆放

建议布置：

```text
手机热点  <---- 1 到 3 米 ---->  ESP32-C5 开发板
```

测试空间：

```text
桌面、宿舍、教室角落都可以。
```

要求：

- 测试时旁边尽量不要有其他人来回走动。
- 空房间训练时，人要离开检测区域。
- 三组截图都在同一个位置做，不要频繁移动手机和板子。

## 六、优先选择哪个示例

推荐顺序：

### 方案 A：esp-radar / console_test

优点：

- 官方 `esp-csi` 仓库示例。
- 支持 ESP32-C5。
- 可视化工具里有 Raw data、Radar model、room state、people movement 等截图点。
- 适合先拿“CSI 波形 + room status”截图。

### 方案 B：esp_wifi_sensing / wifi_sensing_demo

优点：

- 新组件，面向 motion-triggered interaction 和 human presence detection。
- 支持 ESP32-C5。
- 有 ACTIVE / INACTIVE 状态和现场训练逻辑。
- 适合后续做产品化状态机。

本阶段优先建议：

```text
先跑方案 A，拿截图。
再看时间决定是否跑方案 B。
```

## 七、准备工程目录

建议放在：

```text
E:\iot\esp_projects\esp-csi
```

如果还没有下载 esp-csi，打开 PowerShell：

```powershell
cd E:\iot\esp_projects
git clone https://github.com/espressif/esp-csi.git
```

如果下载很慢，可以告诉我，我再帮你换镜像或压缩包方式。

## 八、进入 ESP-IDF 环境

打开 PowerShell，运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py set-target esp32c5"
```

如果提示 target 设置成功，再编译：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py build"
```

## 九、烧录到 C5

ESP-SensairShuttle 用 USB-C 接电脑。

如果你的板子还是 `COM17`，运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py -p COM17 flash"
```

如果不是 COM17：

1. 打开设备管理器。
2. 找到“端口 COM 和 LPT”。
3. 看 ESP 板对应的新 COM 口。
4. 把命令里的 `COM17` 改成实际端口。

## 十、打开 CSI 可视化工具

官方 console_test 通常使用工具：

```text
esp-csi/examples/esp-radar/console_test/tools/esp_csi_tool.py
```

先安装工具依赖：

```powershell
cd E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools
python -m pip install -r requirements.txt
```

然后运行：

```powershell
python esp_csi_tool.py -p COM17
```

注意：

```text
运行 esp_csi_tool.py 前，不要同时打开 idf.py monitor。
同一个 COM 口只能被一个程序占用。
```

## 十一、连接手机热点

可视化工具打开后，找到 Router connection / 路由器连接区域。

填写：

```text
SSID：你的手机热点名，例如 YINDUN_CSI
password：你的热点密码，例如 12345678
```

然后点击：

```text
connect
```

连接成功后，观察：

- log 窗口是否显示连接成功。
- Raw data 是否开始出现波形。
- Wi-Fi data 是否出现 RSSI / channel 等信息。

## 十二、空房间训练 / 标定

训练目的：

```text
让设备记住无人状态下的 CSI 基线。
```

操作：

1. 手机热点和 ESP32-C5 都放好，不再移动。
2. 人离开检测区域。
3. 在 room state / calibration 区域设置：

```text
delay：5 到 10 秒
duration：20 到 30 秒
```

4. 点击 start / calibration。
5. 点击后立刻离开检测区域。
6. 等训练结束。

截图 1：

```text
空房间训练完成截图
```

截图重点：

- 校准按钮/状态。
- 阈值信息。
- room status 或日志。

## 十三、无人状态截图

训练结束后，人离开检测区域，等待 10 到 20 秒。

观察：

```text
room status：noneone / no one / inactive
people status：static 或 none
Raw data 波形较平稳
```

保存截图 2：

```text
无人状态 CSI 波形 + room status
```

## 十四、有人走动截图

让一个人从手机和 ESP32-C5 之间或附近走动。

动作建议：

```text
来回走 5 到 10 秒
挥手 5 秒
靠近/远离 5 秒
```

观察：

```text
CSI 波形明显变化
Radar model / room status 变为 someone / move / active
people movement 数据增加
```

保存截图 3：

```text
有人走动 / ACTIVE / move 状态截图
```

## 十五、有人静止截图

让人站在或坐在固定位置，尽量不动，保持 20 到 40 秒。

观察：

```text
room status：someone
people status：static 或 inactive
CSI 波形比无人略有变化，但没有走动时剧烈
```

保存截图 4：

```text
有人静止 / someone-static 状态截图
```

注意：

```text
手机热点环境下，有人静止可能不如走动明显。
如果识别不稳定，先保存日志和波形变化截图，不要硬说已经精确识别静止。
```

## 十六、截图文件命名

建议保存到：

```text
E:\iot\records\csi_l2\
```

文件名：

```text
01_build_success.png
02_flash_success.png
03_hotspot_connected.png
04_empty_training_done.png
05_empty_room_inactive.png
06_person_moving_active.png
07_person_static_someone.png
```

如果没有 `records` 文件夹，可以新建。

## 十七、必须保存的文字记录

在截图旁边记录：

```text
测试日期：2026-07-18
开发板：ESP-SensairShuttle / ESP32-C5
ESP-IDF：v5.5.2
示例工程：esp-csi/examples/esp-radar/console_test
Wi-Fi 发送源：手机热点
热点频段：2.4 GHz / 最大兼容性
测试距离：手机热点与开发板约 1 到 3 米
测试状态：无人、有人走动、有人静止
```

## 十八、如果连接不上热点

按顺序检查：

1. 热点名和密码是否有中文、空格或特殊符号。
2. 手机热点是否开启最大兼容性 / 2.4 GHz。
3. 电脑是否也连了这个热点导致手机限制连接数。
4. 手机是否自动关闭热点。
5. ESP 板是否离手机太远。
6. COM 口是否被 idf.py monitor 占用。
7. 防火墙一般不影响 ESP 连接热点，但可能影响工具依赖下载。

建议热点名先用：

```text
YINDUN_CSI
```

密码先用：

```text
12345678
```

## 十九、如果只能看到波形，没有 ACTIVE / INACTIVE

这种情况也算阶段性成功。

截图时写成：

```text
已完成 ESP32-C5 Wi-Fi CSI 原始数据采集和可视化；
ACTIVE / INACTIVE 阈值仍需进一步训练和调参。
```

不要硬说已经准确识别。

本阶段最低通过标准：

```text
ESP32-C5 能连接热点；
CSI Raw data 有实时波形；
人在附近走动时波形有明显变化；
保存截图和日志。
```

## 二十、建议给 PPT 的表述

```text
在仅有一套 ESP32-C5 开发板的条件下，系统采用 router CSI 模式，以手机热点临时代替路由器。ESP32-C5 连接热点并通过 ping 触发 CSI 数据采样，完成无人、有人走动、有人静止三类场景的初步验证。该阶段用于证明 Wi-Fi CSI 主感知链路可运行，后续将继续进行阈值标定、MQTT 上报和 LD2410D 辅助校验。
```
