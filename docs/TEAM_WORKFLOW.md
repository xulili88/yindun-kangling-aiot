# 团队协作流程

## 分工原则

小甲负责硬件和 ESP32-C5 主程序，小乙负责 MQTT/HA，本地可视化和自动化，小丙负责云端推送和大模型，小丁负责测试记录、视频、PPT 和答辩材料。

## 每日同步

每天结束前每个人提交三项内容：

- 今天完成了什么可运行结果。
- 遇到的阻塞问题是什么。
- 明天最小目标是什么。

不要只汇报“看了文档”或“正在研究”。比赛作品每天都要保留一个能演示的版本。

## Git 使用约定

分支建议：

- `main`：稳定版本，只放能编译或能打开的材料。
- `feature/radar-uart`：雷达串口读取。
- `feature/mqtt-uplink`：Wi-Fi/MQTT 上报。
- `feature/dashboard`：HA 或仪表盘。
- `feature/llm-alert`：大模型和推送。
- `docs/report-video`：报告、PPT、视频脚本。

提交信息建议：

```text
docs: add project roadmap
firmware: add radar uart hex dump
firmware: publish presence over mqtt
docs: record first hardware test
```

## 不要提交的内容

- `build/` 编译产物。
- Wi-Fi 密码、API Key、Token。
- 临时 Word 锁文件，例如 `~$xxx.docx`。
- 个人 VS Code 路径配置。

## 测试记录格式

每次硬件测试至少记录：

- 日期和测试人。
- 固件版本或 Git commit。
- 接线方式。
- 测试场景。
- 预期结果。
- 实际结果。
- 是否通过。
- 视频/截图文件名。

