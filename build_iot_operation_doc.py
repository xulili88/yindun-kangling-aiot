"""Legacy document builder kept for history.

Do not use this script for the current project plan. It describes the retired
LD2410D-first route. The active builder is tools/build_master_plan_docx.py and
the active source is docs/PROJECT_MASTER_PLAN.md.
"""

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


OUT = r"E:\iot\隐盾康灵_完整操作文档_调整版.docx"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_text(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(9.5)
    run.bold = bold
    for paragraph in cell.paragraphs:
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.line_spacing = 1.15
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, bold=True)
        set_cell_shading(table.rows[0].cells[i], "E8EEF5")
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], str(value))
    if widths:
        for row in table.rows:
            for idx, width in enumerate(widths):
                row.cells[idx].width = Cm(width)
    doc.add_paragraph()
    return table


def add_code(doc, text):
    p = doc.add_paragraph()
    p.style = "Code"
    for line in text.strip("\n").split("\n"):
        if p.text:
            p.add_run("\n")
        r = p.add_run(line)
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(8.5)
    return p


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.25 + level * 0.2)
    p.paragraph_format.first_line_indent = Inches(-0.15)
    p.add_run(text)
    return p


def add_number(doc, text):
    p = doc.add_paragraph(style="List Number")
    p.add_run(text)
    return p


def set_styles(doc):
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    for name, size, color, before, after in [
        ("Heading 1", 16, "2E74B5", 16, 8),
        ("Heading 2", 13, "2E74B5", 12, 6),
        ("Heading 3", 11.5, "1F4D78", 8, 4),
    ]:
        style = styles[name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    if "Code" not in styles:
        styles.add_style("Code", 1)
    code = styles["Code"]
    code.font.name = "Consolas"
    code._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    code.font.size = Pt(8.5)
    code.paragraph_format.left_indent = Cm(0.3)
    code.paragraph_format.right_indent = Cm(0.3)
    code.paragraph_format.space_before = Pt(4)
    code.paragraph_format.space_after = Pt(8)
    code.paragraph_format.line_spacing = 1.0


doc = Document()
set_styles(doc)

section = doc.sections[0]
section.top_margin = Inches(0.85)
section.bottom_margin = Inches(0.85)
section.left_margin = Inches(0.85)
section.right_margin = Inches(0.85)

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("“隐盾·康灵”物联网设计赛完整操作文档（调整版）")
r.font.name = "Microsoft YaHei"
r._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
r.font.size = Pt(20)
r.bold = True
r.font.color.rgb = RGBColor.from_string("0B2545")

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
subtitle.add_run("适用硬件：官方 ESP32-C5 开发板、HLK-LD2410D 雷达、杜邦线、1K/2K 1/4W 电阻等\n")
subtitle.add_run("版本日期：2026-07-12；目标：先跑通可演示 MVP，再做融合与加分项")

doc.add_heading("一、先回答：还要不要按原分工推进？", level=1)
doc.add_paragraph(
    "不要原样推进。原分工的方向正确，但把 Wi-Fi CSI、毫米波雷达、Home Assistant、大模型、语音、板载传感器同时作为主线，会把风险集中到最后联调阶段。"
    "现在应改成“分层交付”：第 1 层先保证实物闭环可演示，第 2 层补融合规则和数据记录，第 3 层接大模型摘要，第 4 层再做 CSI/语音等亮点。"
)
add_table(
    doc,
    ["层级", "目标", "是否必须", "验收标准"],
    [
        ["L1 MVP 闭环", "LD2410D 检测人体存在，ESP32-C5 上报 MQTT，HA/电脑端显示，灯或蜂鸣器响应", "必须", "现场 10 次测试成功 9 次以上"],
        ["L2 异常监护", "实现久坐、夜间异常活动、长时间静止、疑似跌倒提醒规则", "必须", "能解释规则，能导出测试记录"],
        ["L3 大模型摘要", "把事件整理成家属可读提醒，不让大模型决定生死判断", "强烈建议", "报警消息简洁、稳定、延迟可接受"],
        ["L4 加分项", "Wi-Fi CSI 数据展示、语音控制、板载传感器扩展", "可选", "不影响 L1-L3 演示稳定性"],
    ],
    widths=[2.2, 6.2, 2.0, 5.0],
)

doc.add_heading("二、最终作品建议定位", level=1)
doc.add_paragraph("推荐把项目正式定位为：")
p = doc.add_paragraph()
p.add_run("基于 ESP32-C5 与毫米波雷达融合的非接触式居家老人异常监护系统").bold = True
doc.add_paragraph(
    "答辩时避免说成“医疗级跌倒检测”。更稳妥的说法是：系统通过毫米波雷达、Wi-Fi CSI 信号变化和时序规则，识别疑似异常状态并向家属提醒，最终由家属确认。"
)
add_table(
    doc,
    ["建议表述", "不建议表述", "原因"],
    [
        ["疑似跌倒提醒", "精准跌倒识别", "你们短期内很难证明医学级准确率"],
        ["异常活动/长时间静止监测", "老人健康诊断", "大模型不能作为医疗诊断依据"],
        ["非接触、低隐私侵入", "完全无误报", "无线感知和雷达都存在环境误差"],
        ["融合规则降低误报", "AI 自动判断所有异常", "比赛更看重工程闭环和可解释性"],
    ],
    widths=[4, 4, 7],
)

doc.add_heading("三、调整后的团队分工", level=1)
add_table(
    doc,
    ["角色", "主任务", "前 7 天交付", "后续加分"],
    [
        ["小甲：硬件与嵌入式负责人", "ESP32-C5 环境、LD2410D 接线、UART 读取、MQTT 上报", "串口能读到雷达状态；MQTT 能发布 presence/active/still", "接入 CSI 示例或板载传感器"],
        ["小乙：本地系统负责人", "MQTT Broker、Home Assistant 或电脑端仪表盘、自动化规则", "电脑端能看到实时状态；能控制灯/蜂鸣器", "做可视化曲线和演示界面"],
        ["小丙：云端与通知负责人", "Server 酱/企业微信/短信类推送，大模型摘要", "触发事件后手机收到提醒", "豆包摘要、日报生成"],
        ["小丁：测试与材料负责人", "测试用例、数据记录、视频素材、PPT 和答辩脚本", "完成 20 组测试记录表", "语音交互演示或剪辑演示视频"],
    ],
    widths=[3.2, 4.8, 4.8, 3.2],
)
doc.add_paragraph("注意：小甲不再独自承担 CSI、雷达、语音、板载传感器全部任务。CSI 作为亮点由小甲和小丁共同推进，不能拖累基础闭环。")

doc.add_heading("四、硬件接线方案", level=1)
doc.add_heading("4.1 先确认开发板引脚", level=2)
doc.add_paragraph(
    "你们说的是“官方 C5 板子”，可能是 ESP32-C5-DevKitC 类开发板，也可能是赛题配套板。先不要照搬 GPIO4/GPIO5，必须看板子丝印或官方原理图，确认可用的 5V、3V3、GND 和普通 GPIO。"
)
add_bullet(doc, "雷达 VCC 接开发板 5V；GND 接 GND。")
add_bullet(doc, "雷达 TX 接 ESP32-C5 的 UART RX 引脚。建议优先选普通 GPIO，例如 GPIO4、GPIO5、GPIO6 中板子实际引出的可用脚。")
add_bullet(doc, "雷达 RX 只有在需要配置雷达参数时才接；第一阶段只读数据，可以不接。")
add_bullet(doc, "不要占用 USB 串口下载/日志使用的 TX0/RX0，避免烧录和日志冲突。")

doc.add_heading("4.2 LD2410D 到 ESP32-C5 接线", level=2)
add_table(
    doc,
    ["LD2410D 引脚", "连接目标", "说明"],
    [
        ["VCC", "开发板 5V", "LD2410D 通常按 5V 供电使用，先确认模块丝印"],
        ["GND", "开发板 GND", "必须共地"],
        ["TX", "ESP32-C5 UART RX", "雷达输出，ESP32 接收；电平不确定时先测量"],
        ["RX", "可暂不接；需要配置时接 ESP32 UART TX", "只读存在状态时可不接"],
    ],
    widths=[3, 5, 7],
)

doc.add_heading("4.3 1K/2K 电阻怎么用", level=2)
doc.add_paragraph(
    "先用万用表测 LD2410D TX 空闲电压。若 TX 空闲约 3.3V，可直接接 ESP32-C5 RX，建议串 1K 做保护。若 TX 空闲接近 5V，必须降压。你们手上的 1K 和 2K 可以组成分压："
)
add_code(
    doc,
    """
LD2410D TX ---- 1K ---- ESP32-C5 RX
                       |
                       2K
                       |
                      GND
"""
)
doc.add_paragraph(
    "这个分压会把 5V 降到约 3.3V。若雷达 TX 本身只有 3.3V，分压后可能降到约 2.2V，存在识别不稳风险，所以必须先测电压。"
)

doc.add_heading("五、软件环境安装", level=1)
doc.add_heading("5.1 ESP-IDF", level=2)
add_number(doc, "安装 VS Code。路径不要有中文和空格，建议使用 D:\\workspace。")
add_number(doc, "安装 Espressif IDF 插件。")
add_number(doc, "安装比赛要求或官方推荐的 ESP-IDF 版本。若赛题指定 v5.5.2，就统一使用 v5.5.2；不要每个人版本不同。")
add_number(doc, "新建 hello_world 工程，target 选择 esp32c5，完成一次 build、flash、monitor。")
add_code(
    doc,
    """
idf.py set-target esp32c5
idf.py build
idf.py -p COMx flash monitor
"""
)
doc.add_paragraph("验收：串口能看到 hello world 或芯片启动日志，证明环境、线材、驱动和下载模式正常。")

doc.add_heading("5.2 MQTT 与本地验证工具", level=2)
doc.add_paragraph("第一阶段不要直接卡在 Home Assistant。先用最小工具验证 MQTT：")
add_bullet(doc, "Windows 电脑安装 Mosquitto Broker，监听 1883 端口。")
add_bullet(doc, "安装 MQTTX 或 MQTT Explorer，用来订阅主题和手动发布命令。")
add_bullet(doc, "确认电脑防火墙允许局域网设备访问 1883。")
add_code(
    doc,
    """
# 主题建议
home/yindun/presence     ON/OFF
home/yindun/motion       still/active/none
home/yindun/event        normal/long_still/night_active/suspected_fall
home/yindun/light/cmd    ON/OFF
"""
)
doc.add_paragraph("验收：MQTTX 订阅 home/yindun/# 后，能看到 ESP32-C5 发布的数据。")

doc.add_heading("六、第一阶段：先跑通 LD2410D 串口读取", level=1)
doc.add_paragraph("目标不是一开始就写完整系统，而是让雷达数据稳定出现在串口。")
add_number(doc, "先用 USB 转 TTL 单独测试 LD2410D。波特率通常使用 256000，8N1。确认模块持续输出数据。")
add_number(doc, "再接到 ESP32-C5 的 UART RX。")
add_number(doc, "ESP32-C5 程序先只做一件事：读取 UART 字节并打印十六进制，确认帧头和数据变化。")
add_code(
    doc,
    """
// 先做原始字节打印，不要一上来写复杂解析
uint8_t buf[128];
int len = uart_read_bytes(UART_NUM_1, buf, sizeof(buf), pdMS_TO_TICKS(100));
if (len > 0) {
    ESP_LOG_BUFFER_HEX("LD2410D", buf, len);
}
"""
)
doc.add_paragraph(
    "验收：人在雷达前移动、坐下、离开时，串口数据有稳定变化。如果连原始字节都读不到，先查供电、GND、RX/TX、波特率和电平，不要继续写 MQTT。"
)

doc.add_heading("七、第二阶段：ESP32-C5 上报 MQTT", level=1)
doc.add_paragraph("串口数据稳定后，再做 Wi-Fi 和 MQTT。程序结构建议如下：")
add_code(
    doc,
    """
app_main()
  init_nvs()
  init_wifi_sta()
  init_mqtt_client()
  init_radar_uart()
  create_task(radar_task)
  create_task(rule_task)

radar_task:
  读取 LD2410D
  转成 presence / motion / distance
  放入全局状态或队列

rule_task:
  每 1 秒发布一次状态
  状态变化时立即发布事件
"""
)
doc.add_paragraph("最小上报策略：")
add_bullet(doc, "presence：有人为 ON，无人为 OFF。")
add_bullet(doc, "motion：有明显运动为 active，静止人体为 still，无人为 none。")
add_bullet(doc, "distance：若解析得到距离，单位 cm；解析不到可以先不上报。")
add_bullet(doc, "event：规则触发时发布，例如 long_still、night_active、suspected_fall。")

doc.add_heading("八、第三阶段：本地自动化与可视化", level=1)
doc.add_paragraph("Home Assistant 是展示和自动化平台，但不是第一天就必须成功。建议按下面顺序推进：")
add_table(
    doc,
    ["顺序", "工具", "目的", "通过标准"],
    [
        ["1", "MQTTX/MQTT Explorer", "确认 ESP32-C5 上报主题", "能看到 home/yindun/# 数据"],
        ["2", "Mosquitto Broker", "本地稳定消息中枢", "ESP32 与电脑互通"],
        ["3", "Home Assistant", "仪表盘、历史记录、自动化规则", "能显示 presence/motion/event"],
        ["4", "继电器/LED/蜂鸣器", "实物反馈", "人来灯亮、人走灯灭或报警响"],
    ],
    widths=[1.5, 3.5, 6, 4],
)
doc.add_paragraph("HA 的 MQTT 实体示例：")
add_code(
    doc,
    """
mqtt:
  binary_sensor:
    - name: "Yindun Presence"
      state_topic: "home/yindun/presence"
      payload_on: "ON"
      payload_off: "OFF"
      device_class: occupancy
  sensor:
    - name: "Yindun Motion"
      state_topic: "home/yindun/motion"
    - name: "Yindun Event"
      state_topic: "home/yindun/event"
"""
)

doc.add_heading("九、第四阶段：异常监护规则", level=1)
doc.add_paragraph("不要让大模型直接判断跌倒。ESP32-C5 或 HA 先做可解释规则，大模型只负责把事件转成自然语言。")
add_table(
    doc,
    ["场景", "规则建议", "报警文案", "演示方式"],
    [
        ["久坐/长时间静止", "presence=ON 且 motion=still 持续 30-60 分钟；比赛演示可缩短为 30 秒", "老人长时间未活动，请电话确认", "坐在雷达前 30 秒不动"],
        ["夜间异常活动", "设定夜间时段，presence/motion 突然 active", "夜间检测到活动，请关注是否起夜或异常", "把演示时间窗口临时设成当前时间"],
        ["疑似跌倒", "短时间 active 后进入 still，且持续无正常移动；可结合 CSI 波动或距离突变", "检测到疑似跌倒后的静止状态，请尽快确认", "快速蹲下/坐倒后保持静止"],
        ["离家/无人", "presence=OFF 持续一段时间", "当前房间无人，系统进入低风险状态", "离开雷达检测区域"],
    ],
    widths=[3, 6, 4, 3],
)
doc.add_paragraph("演示时把真实阈值和演示阈值分开。文档里写真实阈值，视频里说明为了演示把 30 分钟缩短成 30 秒。")

doc.add_heading("十、第五阶段：大模型与手机通知", level=1)
doc.add_paragraph("大模型接入顺序：先手机推送，后大模型润色。没有手机推送，大模型再好也展示不出来。")
add_number(doc, "小丙先接 Server 酱、企业微信机器人或其他稳定推送渠道。")
add_number(doc, "HA 或本地 Python 脚本收到 event 后，先发送固定模板报警。")
add_number(doc, "固定模板稳定后，再调用豆包生成更自然的摘要。")
add_number(doc, "若大模型接口失败或延迟超过 3 秒，自动退回固定模板。")
add_code(
    doc,
    """
固定模板：
【隐盾康灵】检测到疑似异常：{event}
时间：{time}
状态：presence={presence}, motion={motion}
建议：请联系老人或查看现场情况。

大模型输入：
请把以下设备事件改写成简洁、克制、适合发给家属的提醒。
不要做医疗诊断，不要夸大风险。
"""
)

doc.add_heading("十一、Wi-Fi CSI 加分项怎么做", level=1)
doc.add_paragraph(
    "CSI 是亮点，但不要压成主线。官方 ESP-IDF 文档要求启用 Wi-Fi CSI、注册 CSI 回调、配置 CSI 并启用。CSI 回调运行在 Wi-Fi 任务中，不能做耗时处理，应把数据放入队列后再处理。"
)
add_bullet(doc, "第一目标：串口或网页显示 CSI 幅度随人体移动变化。")
add_bullet(doc, "第二目标：提取一个简单指标，例如短时间窗口内 CSI 幅度方差，作为 motion_score。")
add_bullet(doc, "第三目标：把 motion_score 作为 LD2410D 的辅助证据，而不是单独判断跌倒。")
add_code(
    doc,
    """
融合规则示例：
if radar_presence == true and motion_score < LOW_TH for 30min:
    event = long_still

if motion_score suddenly_high and then radar_presence == true and motion_score low for 60s:
    event = suspected_fall

if radar_presence == false but motion_score high:
    event = possible_interference
"""
)
doc.add_paragraph(
    "CSI 演示最小交付：把人在房间走动、静止、离开三种情况下的 motion_score 曲线截图放进 PPT。只要能证明你们使用了 ESP32-C5 的无线感知能力，就比单纯雷达项目更有竞争力。"
)

doc.add_heading("十二、14 天推进计划（从 2026-07-12 开始）", level=1)
add_table(
    doc,
    ["日期", "目标", "小甲", "小乙", "小丙", "小丁"],
    [
        ["7/12", "确认硬件和引脚", "拍板子丝印，确定 5V/GND/GPIO", "装 MQTTX/Mosquitto", "确定推送渠道", "建测试表"],
        ["7/13", "ESP-IDF 跑通", "hello_world 烧录", "学习 MQTT 主题", "申请/确认豆包额度", "记录环境截图"],
        ["7/14", "雷达原始数据", "USB-TTL 或 ESP32 读 UART 原始帧", "准备电脑端订阅", "写固定报警模板", "拍接线照片"],
        ["7/15", "雷达状态解析", "输出 presence/motion", "订阅显示数据", "准备推送脚本", "做第一轮测试"],
        ["7/16", "MQTT 上报", "ESP32 发布 MQTT", "Broker 稳定运行", "本地事件触发推送", "记录 20 次测试"],
        ["7/17", "本地自动化", "接 LED/继电器/蜂鸣器", "HA 仪表盘或替代仪表盘", "异常事件推送", "整理视频素材"],
        ["7/18", "MVP 验收", "修稳定性问题", "修仪表盘", "修通知", "完成 MVP 演示脚本"],
        ["7/19-7/21", "融合规则", "实现久坐/疑似跌倒规则", "历史记录与自动化", "大模型摘要", "设计测试场景"],
        ["7/22-7/24", "CSI/语音择一加分", "优先 CSI 数据曲线", "展示曲线", "接入摘要兜底", "剪视频初版"],
        ["7/25-7/27", "稳定性测试", "连续运行", "记录误报", "优化推送", "做 PPT/报告"],
        ["7/28-7/30", "最终材料", "实物打包", "演示环境备份", "API Key 检查", "答辩演练"],
    ],
    widths=[2.1, 3.0, 3.2, 3.2, 3.2, 3.2],
)

doc.add_heading("十三、现场操作流水线：从零到可演示", level=1)
doc.add_paragraph("下面这段是实际开工时按顺序执行的流水线。任何一步失败，都先解决当前步，不要跳到后面的云端或大模型。")
add_table(
    doc,
    ["步骤", "操作", "成功标志", "失败时检查"],
    [
        ["1", "开发板 USB 接电脑，烧录 hello_world", "串口持续输出启动日志", "USB 线、COM 口、驱动、下载模式"],
        ["2", "LD2410D 单独上电或 USB-TTL 测试", "串口有稳定数据帧", "5V/GND、波特率 256000、TX/RX"],
        ["3", "LD2410D 接 ESP32-C5 UART RX", "ESP32 串口打印雷达原始十六进制", "共地、电平、RX 引脚、UART 编号"],
        ["4", "解析 presence/motion", "有人/无人状态能随动作变化", "协议偏移、阈值、防抖时间"],
        ["5", "ESP32-C5 连 Wi-Fi", "串口打印 IP 地址", "SSID/密码、2.4G 网络、防火墙"],
        ["6", "ESP32-C5 发布 MQTT", "MQTTX 看到 home/yindun/#", "Broker IP、端口 1883、电脑防火墙"],
        ["7", "接 LED/继电器/蜂鸣器", "收到命令后执行动作", "GPIO、供电、电平、继电器接法"],
        ["8", "接 HA/仪表盘和推送", "页面显示状态，手机收到提醒", "HA 配置、自动化触发条件、推送 Key"],
    ],
    widths=[1.4, 5.2, 4.4, 5.0],
)

doc.add_heading("十四、每日验收清单", level=1)
add_bullet(doc, "今天是否有一个能运行的版本，而不是只写了文档或代码。")
add_bullet(doc, "是否拍了串口、仪表盘、实物动作的截图或视频。")
add_bullet(doc, "是否记录了失败原因：接线、供电、波特率、Wi-Fi、MQTT、HA、API。")
add_bullet(doc, "是否保留了上一个可运行版本，避免改坏后无法演示。")
add_bullet(doc, "是否把 API Key、Wi-Fi 密码放在本地配置文件，提交材料时不要泄露。")

doc.add_heading("十五、比赛展示建议", level=1)
doc.add_paragraph("演示视频建议 120-150 秒，结构如下：")
add_table(
    doc,
    ["时长", "内容", "画面"],
    [
        ["0-15 秒", "痛点：独居老人、摄像头隐私、手环佩戴问题", "场景照片或简洁文字"],
        ["15-35 秒", "系统架构：ESP32-C5、LD2410D、MQTT、HA、大模型、手机", "架构图"],
        ["35-70 秒", "实物演示：人来、人走、静止、异常", "开发板、雷达、灯/蜂鸣器、仪表盘同屏"],
        ["70-95 秒", "手机报警和大模型摘要", "手机通知截图"],
        ["95-120 秒", "CSI 或融合数据曲线", "三种状态曲线和测试表"],
        ["120-150 秒", "总结：低成本、非接触、可解释、可扩展", "最终系统全景"],
    ],
    widths=[2.2, 6, 7],
)

doc.add_heading("十六、风险与降级方案", level=1)
add_table(
    doc,
    ["风险", "表现", "降级方案"],
    [
        ["CSI 调不出来", "没有稳定回调或曲线不可解释", "只展示 LD2410D 主闭环，把 CSI 放入未来工作"],
        ["HA 安装卡住", "加载项或 MQTT 集成失败", "用 MQTTX + Python/网页仪表盘替代，保证演示"],
        ["大模型 API 不稳定", "延迟大、额度问题、接口失败", "固定模板报警兜底"],
        ["雷达误报", "窗帘/人员经过触发", "增加持续时间阈值和状态机，不做瞬时报警"],
        ["继电器不稳", "灯不亮或供电不足", "改用 LED/蜂鸣器演示，不影响核心逻辑"],
    ],
    widths=[3.2, 5, 7],
)

doc.add_heading("十七、资料来源与技术依据", level=1)
add_bullet(doc, "Espressif ESP-IDF ESP32-C5 Wi-Fi 文档：说明 ESP32-C5 支持 Wi-Fi CSI，并给出 esp_wifi_set_csi_rx_cb、esp_wifi_set_csi_config、esp_wifi_set_csi 等使用步骤。")
add_bullet(doc, "Espressif ESP-CSI 技术文档：说明 CSI 可用于更细粒度的无线感知和人体感知类应用。")
add_bullet(doc, "HLK-LD2410D 厂商资料/模块手册：用于确认供电、电平、UART 波特率和数据协议。实操时以你们手上模块丝印和实测为准。")

doc.add_heading("十八、最终验收标准", level=1)
add_table(
    doc,
    ["项目", "最低标准", "优秀标准"],
    [
        ["实物闭环", "人来/人走能触发状态变化", "连续 30 分钟运行稳定，无明显卡死"],
        ["通知报警", "异常事件能推送到手机", "有大模型摘要和固定模板兜底"],
        ["数据证据", "有 20 组测试记录", "有误报分析、响应时间、曲线截图"],
        ["答辩表达", "能讲清楚系统架构", "能讲清楚为什么融合能降低误报"],
        ["工程规范", "代码和接线可复现", "有版本备份、配置说明、演示预案"],
    ],
    widths=[3, 6, 6],
)

doc.add_paragraph()
end = doc.add_paragraph()
end.add_run("执行原则：每天必须留下一个能演示的版本。先证明系统能工作，再追求功能完整。").bold = True

for section in doc.sections:
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("隐盾·康灵项目操作文档 | 调整版 | 2026-07-12")

doc.save(OUT)
print(OUT)
