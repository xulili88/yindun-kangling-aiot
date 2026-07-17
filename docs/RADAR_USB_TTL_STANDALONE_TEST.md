# LD2410D 雷达单独 USB-TTL 测试

目的：在接 ESP-SensairShuttle 之前，先确认 LD2410D 本身供电正常、UART 输出正常、串口助手能收到数据。

成功标志：

```text
串口助手持续显示十六进制数据
```

如果能看到类似帧头：

```text
AA FF ...
```

说明进入或输出了对应协议帧。不同输出模式下，帧头可能不完全一样，所以第一目标是“持续有数据”，第二目标才是识别帧头。

## 一、需要的东西

- LD2410D 雷达
- USB-TTL 模块
- 雷达端转杜邦线
- 杜邦线
- 串口助手：XCOM、SSCOM、PuTTY 均可
- 万用表，建议使用

## 二、接线方式

只读取数据时，接 3 根线即可：

```text
LD2410D VCC      -> USB-TTL 5V
LD2410D GND      -> USB-TTL GND
LD2410D UART_Tx  -> USB-TTL RXD
```

暂时不要接：

```text
LD2410D UART_Rx
LD2410D OUT
```

注意：

- 雷达 `UART_Tx` 要接 USB-TTL 的 `RXD`。
- 不要接成 `TXD -> TXD`。
- USB-TTL 如果有 `3.3V / 5V` 选择，雷达 VCC 用 `5V`。
- 第一阶段只读数据，不需要 USB-TTL 的 `TXD`。

## 三、插电脑并确认 COM 口

1. USB-TTL 插入电脑。
2. 打开 Windows 设备管理器。
3. 展开“端口 COM 和 LPT”。
4. 找到新出现的串口，例如：

```text
USB-SERIAL CH340 (COM18)
```

记录这个 COM 号。

## 四、串口助手设置

以 XCOM/SSCOM 为例：

```text
串口号：选择 USB-TTL 对应 COM 口
波特率：256000
数据位：8
停止位：1
校验位：None / 无
流控：None / 无
显示：HEX 显示
```

然后点击“打开串口”。

## 五、判断结果

### 正常

接收窗口持续滚动十六进制数据。

可以测试三种状态：

```text
无人
手靠近雷达
人站到雷达前
```

分别截图保存，后面可以放进答辩材料。

### 不正常

如果完全没数据，按顺序检查：

1. USB-TTL 的 COM 口是否选对。
2. 波特率是否是 `256000`。
3. 是否打开了 HEX 显示。
4. LD2410D VCC 是否接到 `5V`。
5. LD2410D GND 是否接到 USB-TTL GND。
6. LD2410D `UART_Tx` 是否接到 USB-TTL `RXD`。
7. 是否有其他软件占用了同一个 COM 口。
8. 雷达线序是否看反。

## 六、和之前底板 Type-C 测试的关系

如果使用 HLK-LD02-KIT 底板 Type-C 直接接电脑，电脑识别出 `USB-SERIAL` 并且串口助手能收到数据，本质上已经完成了“雷达单独串口输出测试”。

USB-TTL 直连测试只是把底板替换为独立 USB-TTL 模块，用于进一步确认线序和接线能力。

## 七、下一步

单独测试通过后，再接 ESP：

```text
LD2410D VCC      -> 5V 独立供电
LD2410D GND      -> ESP GND 共地
LD2410D UART_Tx  -> 1K 电阻 -> ESP GPIO4
LD2410D UART_Rx  -> 暂不接
```
