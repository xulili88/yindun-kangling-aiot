# 四人执行手册总目录

这五份文件按“个人独立开发 -> 全系统总集成”的顺序使用。每名成员先完整阅读自己的文件，再阅读第五份总集成手册。

## 文件列表

1. `01_小甲_ESP32C5与CSI主线_逐步操作手册.md`
   - 唯一 ESP32-C5、Wi-Fi CSI、三状态训练、串口 bridge、最终固件和雷达接口。
2. `02_小乙_LD2410D标定与融合_逐步操作手册.md`
   - LD2410D 独立测试、真实解析、CSI 参数解释、融合规则和疑似跌倒候选状态机。
3. `03_小丙_MQTT_HA与仪表盘_逐步操作手册.md`
   - Mosquitto、Home Assistant、离线回放、原三栏仪表盘、MQTT bridge 和自动化。
4. `04_小丁_豆包通知与参赛材料_逐步操作手册.md`
   - 火山资源申请、豆包服务、固定模板、手机通知、报告、PPT 和演示视频。
5. `05_全系统总集成_按时序逐步操作手册.md`
   - 四人模块按依赖合并、真实硬件接入、故障测试、演示启动和最终交付。

## 正确执行顺序

### 当前推荐：CSI-only 路线，雷达暂缓

如果当前不方便继续 LD2410D，可以暂时不执行小乙手册中的雷达硬件、雷达串口和 CSI+雷达融合步骤，先由小甲、小丙、小丁完成：

```text
小甲：真实 CSI 三状态训练和串口 bridge
-> 小丙：MQTT、Home Assistant、CSI-only 状态机
-> 小丁：豆包、固定模板和手机通知
```

此时不是删除小乙整个角色，而是临时重新分配：

```text
小乙的 CSI 参数解释和阈值记录 -> 暂由小甲负责
小乙的久坐/长静止/疑似跌倒候选状态机 -> 暂由小丙负责
小乙的 LD2410D 硬件、协议解析、辅助融合 -> 暂停，后续恢复
```

CSI-only 阶段必须保持：

```json
{
  "radar_available": false,
  "radar_presence": null,
  "radar_motion": null,
  "radar_distance_m": null,
  "mode": "csi_only"
}
```

详细跳过顺序见 `05_全系统总集成_按时序逐步操作手册.md` 的“CSI-only 快速执行路线”。

### 完整路线：恢复雷达后

```text
第一周并行：
小丙离线 MQTT/HA + 小丁云端/通知 + 小甲 CSI 三状态 + 小乙离线融合

第一次集成：
JSON 回放 -> MQTT -> HA -> 豆包/固定模板 -> 手机

第二次集成：
真实 C5 CSI -> MQTT -> HA -> 豆包/通知

第三次集成：
独立 LD2410D -> radar_state.json -> CSI/雷达融合

最终集成：
LD2410D UART -> ESP32-C5 -> 统一 MQTT -> 完整演示
```

## 必须遵守的接口

统一协议：`E:\iot\docs\INTERFACE_CONTRACT_V1.md`

```text
CSI 状态文件：E:\iot\tools\local_dashboard\static\dashboard_state.json
雷达状态文件：E:\iot\tools\radar_bridge\radar_state.json
云端事件接口：http://127.0.0.1:5001/alert
MQTT 状态主题：yindun/v1/esp32c5-csi-demo/state
MQTT 事件主题：yindun/v1/esp32c5-csi-demo/event
```

两个 bridge 不得写同一个 JSON 文件。真实密码、Wi-Fi 密码、API Key 和 SendKey 不得写入文档或提交 Git。

## 当前开始点

项目已完成 L2 和 L3 大部分。当前优先级：

1. 小甲补做三状态训练和真实日志。
2. 小丙完成离线 MQTT/HA 回放。
3. 小丁用测试 JSON 跑通固定模板和豆包接口。
4. 当前暂缓雷达时，小乙的 CSI 参数解释交给小甲，状态机交给小丙。
5. 小乙的雷达硬件任务保留为待恢复，不阻塞当前主链路。
6. 全员按第五份手册的 CSI-only 路线总集成。
