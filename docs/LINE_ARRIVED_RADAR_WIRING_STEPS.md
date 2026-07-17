# 4Pin 转杜邦线到货后的雷达接入步骤

目标：让 ESP-SensairShuttle 通过 `GPIO4` 读到 LD2410D 的 UART 原始数据。

成功标志：

```text
RADAR_UART: RX xx bytes
```

如果一直显示：

```text
No radar bytes
```

说明供电、共地、TX 到 GPIO4、波特率或接口方向有问题。

## 一、先准备这些东西

必需：

- ESP-SensairShuttle 开发板
- LD2410D 雷达
- ESP 侧 `1.0mm 4Pin 转杜邦线`
- USB-TTL 模块或 LD2410D 底板，用于给雷达 5V 供电
- 1K 电阻
- 面包板
- 杜邦线
- 万用表，强烈建议使用

暂时不要接：

- LD2410D 的 `UART_Rx`
- LD2410D 的 `OUT`
- ESP CN4 的 `VCC_3V3`

## 二、ESP-SensairShuttle CN4 引脚

官方原理图标注：

```text
CN4: HC-1.0-4PWT
```

CN4 四个引脚是：

```text
1 -> GPIO5 / EXT_IO2
2 -> GPIO4 / EXT_IO1
3 -> VCC_3V3
4 -> GND
```

第一阶段只使用：

```text
GPIO4
GND
```

不要使用：

```text
VCC_3V3
```

原因：LD2410D 的 VCC 需要 5V，CN4 的 VCC 是 3.3V。

## 三、先确认 4Pin 线哪根是 GND 和 GPIO4

不要按颜色猜，按万用表确认。

### 方法 1：确认 GND

1. ESP 板先只插电脑 Type-C，不接雷达。
2. 4Pin 线插到 ESP 的 CN4 接口。
3. 万用表调到蜂鸣档/通断档。
4. 一支表笔碰 ESP 板的 USB-C 金属外壳。
5. 另一支表笔依次碰 4 根杜邦线金属头。
6. 会蜂鸣/接近 0 欧姆的那根就是 `GND`。

### 方法 2：确认 VCC_3V3

1. 万用表调到直流电压档。
2. 黑表笔接刚确认的 `GND`。
3. 红表笔依次测其他三根线。
4. 读数约 `3.3V` 的那根是 `VCC_3V3`。

### 方法 3：确认 GPIO4

CN4 顺序是：

```text
GPIO5
GPIO4
VCC_3V3
GND
```

确认 `GND` 和 `VCC_3V3` 后，紧挨着 `VCC_3V3`、另一侧的那根就是 `GPIO4`。

如果你不确定方向，先不要接雷达，把接口和线拍照发给我确认。

## 四、推荐接线：USB-TTL 给雷达供电，ESP 只读 TX

这是第一阶段最稳的接法。

### LD2410D 端

LD2410D 常见引脚：

```text
OUT
UART_Tx
UART_Rx
GND
VCC
```

第一阶段使用：

```text
UART_Tx
GND
VCC
```

### 实际接线

```text
LD2410D VCC      -> USB-TTL 5V
LD2410D GND      -> USB-TTL GND
LD2410D GND      -> ESP CN4 GND
LD2410D UART_Tx  -> 1K 电阻 -> ESP CN4 GPIO4
LD2410D UART_Rx  -> 暂不接
LD2410D OUT      -> 暂不接
```

重点：

- USB-TTL 的 `5V` 只给雷达供电。
- USB-TTL 的 `GND`、雷达 `GND`、ESP `GND` 必须连在一起。
- 雷达 `UART_Tx` 经过 `1K 电阻` 再到 ESP `GPIO4`。
- 不要把雷达 `VCC` 接 ESP 的 `VCC_3V3`。

## 五、1K 电阻怎么接

接 ESP 之前，建议先测一下 LD2410D `UART_Tx` 的空闲电压：

```text
黑表笔 -> LD2410D GND
红表笔 -> LD2410D UART_Tx
```

判断：

```text
约 3.3V：用 1K 串联即可
接近 5V：改用 1K + 2K 分压
```

大多数情况下先按 1K 串联做，但如果你量到接近 5V，不要直接接 ESP GPIO。

### 情况 A：UART_Tx 约 3.3V

用面包板串联：

```text
LD2410D UART_Tx -> 面包板 A1
1K 电阻一端    -> 面包板 A1
1K 电阻另一端  -> 面包板 A5
ESP GPIO4       -> 面包板 A5
```

这叫“串联电阻”。

它不是接到电源，也不是接到 GND，而是夹在：

```text
雷达 TX 和 ESP GPIO4 中间
```

### 情况 B：UART_Tx 接近 5V

用 1K + 2K 分压：

```text
LD2410D UART_Tx -> 1K 电阻 -> ESP GPIO4
ESP GPIO4       -> 2K 电阻 -> GND
LD2410D GND     -> ESP GND 共地
```

面包板示例：

```text
LD2410D UART_Tx -> 面包板 A1
1K 电阻一端    -> 面包板 A1
1K 电阻另一端  -> 面包板 A5
ESP GPIO4       -> 面包板 A5
2K 电阻一端    -> 面包板 A5
2K 电阻另一端  -> GND 那一排
```

## 六、烧录和查看输出

接线完成后：

1. ESP-SensairShuttle 用 Type-C 接电脑。
2. USB-TTL 接电脑，给 LD2410D 供电。
3. 关闭 XCOM，避免串口被占用。
4. 打开 PowerShell。
5. 运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\radar_uart_test'; idf.py -p COM17 flash monitor"
```

## 七、看结果

### 成功

如果看到：

```text
RADAR_UART: RX 128 bytes
RADAR_UART: xx xx xx xx ...
```

说明 ESP 已经读到雷达 UART 数据。

这时可以测试：

1. 手靠近雷达。
2. 人站到雷达前。
3. 离开雷达范围。

先不用肉眼解析 HEX，只要确认持续有数据。

### 失败

如果一直看到：

```text
No radar bytes
```

按顺序检查：

1. LD2410D 有没有 5V 供电。
2. 雷达 GND、USB-TTL GND、ESP GND 是否共地。
3. 是否把 `UART_Tx` 接到了 ESP `GPIO4`，不是接到 `UART_Rx`。
4. 1K 电阻是否串在 TX 和 GPIO4 中间。
5. ESP CN4 的线是否认错，尤其是 GPIO4 和 GPIO5。
6. XCOM 是否还占着 USB-TTL 串口。

## 八、不要做的事

第一阶段不要做：

```text
雷达 VCC -> ESP CN4 VCC_3V3
雷达 UART_Rx -> ESP GPIO5
雷达 OUT -> ESP GPIO
USB-TTL TX -> ESP GPIO4
同时让 XCOM 和 ESP-IDF monitor 占用同一个串口
```

先拿到 `RX xx bytes`，再进入协议解析。
