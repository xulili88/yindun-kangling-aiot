# 团队协作流程

详细职责见 `PROJECT_MASTER_PLAN.md`，统一协议见 `INTERFACE_CONTRACT_V1.md`。

## 1. 四人职责

| 成员 | 主责 |
|---|---|
| 小甲 | ESP32-C5、Wi-Fi CSI 主线、最终固件与系统集成 |
| 小乙 | CSI 标定、LD2410D、融合规则和异常状态机 |
| 小丙 | 串口桥、数据回放、MQTT、Home Assistant 和仪表盘 |
| 小丁 | 豆包大模型、手机通知、健康摘要和参赛材料总装 |

## 2. 单开发板协作

- 小甲默认保管唯一 ESP32-C5。
- 其他成员按时间段预约开发板。
- 每次交接必须提供固件 commit、烧录方法、COM 口和恢复步骤。
- 小甲、小乙提供 JSONL 测试样本，其他成员优先离线开发。
- 不能因为没有开发板而等待；MQTT、HA、大模型和通知都必须使用样例先行开发。

## 3. 接口先行

所有模块使用：

```text
docs/INTERFACE_CONTRACT_V1.md
```

接口修改必须：

1. 写明变更原因。
2. 更新协议文档和样例 JSON。
3. 保留兼容期。
4. 通知所有消费者。
5. 通过回放测试再合并。

## 4. 每日同步

每天结束前每个人提交：

- 今天完成了什么可运行结果。
- 交付文件或 Git commit。
- 测试输入和实际结果。
- 遇到的阻塞问题。
- 是否影响其他成员接口。
- 明天最小目标。

模板见 `PROJECT_PROGRESS_AND_DECISIONS.md`。

## 5. Git 分支

```text
main
feature/csi-firmware
feature/radar-fusion
feature/mqtt-ha-dashboard
feature/doubao-alert
docs/contest-materials
```

`main` 只合并能够运行、能够编译或能够正常打开的版本。

提交信息建议：

```text
firmware: publish CSI state schema v1
fusion: add radar unavailable fallback
dashboard: consume unified state message
cloud: add fall candidate alert prompt
docs: record three-state CSI test
```

## 6. 合并前检查

每个模块合并前必须附带：

- 实现目标。
- 运行方法。
- 输入输出样例。
- 自动或手动测试结果。
- 依赖和配置说明。
- 密钥是否已排除。
- 回滚方式。

## 7. 测试证据

每次硬件或系统测试必须记录：

- 日期、测试人、Git commit。
- 硬件、固件和网络环境。
- 测试场景、预期和实际结果。
- 截图、日志和视频文件名。
- 是否通过以及下一步。

## 8. 不可违反约束

- CSI 是主线，雷达是辅助。
- 雷达断开时 CSI 继续运行。
- 大模型不直接判断原始传感器。
- 跌倒只能表述为疑似候选。
- 呼吸只做微动定性趋势。
- 不提交密码、API Key、Token 和 SendKey。
- 不用虚假 0 值代替缺失传感器数据。
