# 无需 4Pin 转杜邦线的下一步

当前缺少 ESP-SensairShuttle 外接 GPIO 转接线，所以先跳过雷达接入 ESP 的步骤，改做电脑端演示闭环。

## 目标

先完成这条可演示链路：

```text
模拟雷达数据 -> 本地网页仪表盘 -> 状态变化和异常提醒
```

等线材到货后，再替换成：

```text
LD2410D 真实数据 -> ESP32-C5 -> MQTT/HTTP -> 本地网页仪表盘
```

## 第 1 步：启动本地仪表盘

打开 PowerShell，依次输入：

```powershell
cd E:\iot\tools\local_dashboard
python server.py
```

看到：

```text
Local dashboard running at http://127.0.0.1:8088
```

然后打开浏览器访问：

```text
http://127.0.0.1:8088
```

## 第 2 步：确认页面功能

页面打开后检查：

1. 左侧能看到“有人/无人”“活动中/静止”变化。
2. 中间事件日志会自动增加记录。
3. 右侧距离、能量、异常计时会变化。
4. 底部按钮能执行“开始模拟”“暂停”“重置”。

## 第 3 步：用于比赛材料的说法

当前版本不是最终硬件闭环，但可以作为软件端雏形：

```text
我们先完成了上位机可视化和异常状态逻辑，当前使用模拟数据验证页面、事件日志和提醒流程。
硬件线材到货后，只需要将模拟数据源替换为 ESP32-C5 从 LD2410D 读取到的真实 presence/motion 数据。
```

## 第 4 步：继续保留雷达单独测试

线没到之前，可以继续用 LD2410D 底板连接电脑测试：

```text
COM18
256000 baud
8 data bits
1 stop bit
no parity
HEX display
```

建议保存截图：

1. 无人状态。
2. 手靠近状态。
3. 人靠近状态。

这些截图后面可以放进答辩材料，证明雷达模块本身已经能稳定输出数据。

## 第 5 步：下一阶段衔接

4Pin 线到货后继续：

```text
LD2410D UART_Tx -> 1K 电阻 -> ESP CN4 GPIO4
LD2410D GND     -> ESP CN4 GND 共地
LD2410D VCC     -> 5V 独立供电
```

然后烧录：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\radar_uart_test'; idf.py -p COM17 flash monitor"
```
