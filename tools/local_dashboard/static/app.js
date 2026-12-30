const $ = (id) => document.getElementById(id);

const state = {
  running: true,
  useBridge: true,
  tick: 0,
  stateSeconds: 0,
  jitterHistory: Array(28).fill(0),
  energyHistory: Array(28).fill(0),
  events: [],
  lastPresence: null,
  lastMotion: null,
  lastStateName: null,
  lastSource: null,
};

const elements = {
  body: document.body,
  clock: $("clock"),
  deviceDot: $("deviceDot"),
  deviceText: $("deviceText"),
  deviceId: $("deviceId"),
  modeLabel: $("modeLabel"),
  presenceValue: $("presenceValue"),
  presenceNote: $("presenceNote"),
  motionValue: $("motionValue"),
  motionPill: $("motionPill"),
  signalValue: $("signalValue"),
  signalBar: $("signalBar"),
  jitterValue: $("jitterValue"),
  energyValue: $("energyValue"),
  stateTimer: $("stateTimer"),
  eventBody: $("eventBody"),
  eventFilter: $("eventFilter"),
  lastPayload: $("lastPayload"),
  jitterChart: $("jitterChart"),
  energyChart: $("energyChart"),
  startBtn: $("startBtn"),
  pauseBtn: $("pauseBtn"),
  resetBtn: $("resetBtn"),
};
elements.radarAssistText = document.querySelector(".device-info span:nth-child(2)");

const icons = {
  pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7V5Zm6 0h4v14h-4V5Z" /></svg>',
  play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7-11-7Z" /></svg>',
};

const labels = {
  presence: "存在检测",
  motion: "运动变化",
  abnormal: "异常提醒",
  source: "数据源",
};

function nowText() {
  return new Date().toLocaleTimeString("zh-CN", { hour12: false });
}

function pad2(value) {
  return String(value).padStart(2, "0");
}

function formatDuration(seconds) {
  const minutes = Math.floor(seconds / 60);
  const remain = seconds % 60;
  return `${pad2(minutes)}:${pad2(remain)}`;
}

function formatJitter(value) {
  if (!Number.isFinite(value)) return "--";
  if (Math.abs(value) < 0.01) return value.toFixed(6);
  if (Math.abs(value) < 1) return value.toFixed(4);
  return value.toFixed(2);
}

function isBridgeSource(source) {
  return source === "c5_project_state" || source === "csi_bridge" || source === "radar_bridge";
}

function sourceName(source) {
  if (source === "c5_project_state") return "C5 边缘状态";
  if (source === "csi_bridge") return "PC CSI 回退";
  if (source === "radar_bridge") return "雷达桥接";
  return "演示数据";
}

function stateText(stateName, presence, motion) {
  if (stateName === "sensor_degraded") return "设备未接入";
  if (stateName === "active" || motion) return "有人活动";
  if (stateName === "still" || presence) return "有人静止";
  if (stateName === "calibrating") return "校准中";
  return "无人";
}

function motionText(sample) {
  if (sample.motion) return "活动中";
  if (sample.presence) return "静止";
  return "无活动";
}

function currentScenario(tick) {
  const phase = tick % 48;
  if (phase < 12) {
    return {
      source: "simulator",
      deviceId: "esp32c5-csi-demo",
      presence: false,
      motion: false,
      jitter: 0.002 + Math.random() * 0.003,
      energy: 8 + Math.round(Math.random() * 6),
      motionLevel: "low",
      event: "empty",
      stateName: "empty",
      rawBytes: 0,
      radarAvailable: false,
      radarPresence: false,
      radarAssistActive: false,
    };
  }

  if (phase < 31) {
    return {
      source: "simulator",
      deviceId: "esp32c5-csi-demo",
      presence: true,
      motion: true,
      jitter: 0.2 + Math.random() * 0.35,
      energy: 55 + Math.round(Math.random() * 26),
      motionLevel: "medium",
      event: "motion",
      stateName: "active",
      rawBytes: 0,
      radarAvailable: false,
      radarPresence: false,
      radarAssistActive: false,
    };
  }

  return {
    source: "simulator",
    deviceId: "esp32c5-csi-demo",
    presence: true,
    motion: false,
    jitter: 0.03 + Math.random() * 0.04,
    energy: 26 + Math.round(Math.random() * 12),
    motionLevel: "low",
    event: "presence",
    stateName: "still",
    rawBytes: 0,
    radarAvailable: false,
    radarPresence: false,
    radarAssistActive: false,
  };
}

function addEvent(type, message) {
  state.events.unshift({ time: nowText(), type, message });
  state.events = state.events.slice(0, 40);
  renderEvents();
}

function renderEvents() {
  const filter = elements.eventFilter.value;
  const visibleEvents = state.events.filter((item) => filter === "all" || item.type === filter);

  elements.eventBody.innerHTML = visibleEvents
    .map(
      (item) => `
        <tr>
          <td>${item.time}</td>
          <td><span class="event-type ${item.type}">${labels[item.type] || item.type}</span></td>
          <td>${item.message}</td>
        </tr>
      `,
    )
    .join("");
}

function drawChart(canvas, values, color) {
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;
  const padding = 7;
  const maxValue = Math.max(...values, 0.001) * 1.12;

  ctx.clearRect(0, 0, width, height);
  ctx.lineWidth = 3;
  ctx.strokeStyle = color;
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.beginPath();

  values.forEach((value, index) => {
    const x = padding + (index / (values.length - 1)) * (width - padding * 2);
    const normalized = Math.max(0, Math.min(1, value / maxValue));
    const y = height - padding - normalized * (height - padding * 2);
    if (index === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });

  ctx.stroke();
}

function activityLevel(sample) {
  if (sample.motionLevel === "high" || sample.energy >= 70) return { text: "高", width: 88 };
  if (sample.motionLevel === "medium" || sample.energy >= 35) return { text: "中", width: 58 };
  return { text: "低", width: 28 };
}

function renderSample(sample) {
  const level = activityLevel(sample);
  const connected = isBridgeSource(sample.source) && sample.stateName !== "sensor_degraded";
  const stateLabel = stateText(sample.stateName, sample.presence, sample.motion);

  elements.deviceText.textContent = sample.stateName === "sensor_degraded"
    ? "设备未接入"
    : connected ? `${sourceName(sample.source)}已接入` : "演示模式";
  if (elements.deviceDot) elements.deviceDot.classList.toggle("offline", !connected);
  elements.deviceId.textContent = sample.deviceId;

  if (sample.calibrationStatus === "calibrating") {
    elements.presenceValue.textContent = "校准中";
    if (sample.calibrationPhase === "leaving_area") {
      elements.presenceNote.textContent = `请离开监测区域，准备进度 ${Math.round(sample.leaveProgress * 100)}%`;
      elements.motionValue.textContent = "等待人员离开";
    } else {
      elements.presenceNote.textContent = `请保持空场，基线进度 ${Math.round(sample.calibrationProgress * 100)}%`;
      elements.motionValue.textContent = "建立空场基线";
    }
    elements.motionPill.textContent = "calibration";
  } else {
    elements.presenceValue.textContent = stateLabel;
    elements.presenceNote.textContent = sample.radarAssistActive
      ? "LD2410D 辅助确认人体静止"
      : sample.presence
        ? "C5/CSI 检测到人体存在"
        : "C5/CSI 与辅助雷达均未检测到人体";
    elements.motionValue.textContent = motionText(sample);
    elements.motionPill.textContent = sample.motion ? "motion" : sample.presence ? "still" : "empty";
  }

  elements.jitterValue.textContent = formatJitter(sample.jitter);
  elements.energyValue.textContent = sample.energy;
  elements.signalValue.textContent = level.text;
  elements.signalBar.style.width = `${level.width}%`;
  elements.stateTimer.textContent = formatDuration(state.stateSeconds);

  elements.body.classList.toggle("no-presence", !sample.presence);
  elements.body.classList.toggle("abnormal", sample.stateName === "abnormal");

  state.jitterHistory.push(sample.jitter);
  state.energyHistory.push(sample.energy);
  state.jitterHistory.shift();
  state.energyHistory.shift();

  drawChart(elements.jitterChart, state.jitterHistory, "#0b8f86");
  drawChart(elements.energyChart, state.energyHistory, "#f08a00");
  updatePayload(sample);
}

async function readBridgeSample() {
  if (!state.useBridge) return null;

  try {
    const response = await fetch(`./dashboard_state.json?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) return null;
    const payload = await response.json();
    if (!isBridgeSource(payload.source)) return null;
    const payloadTime = Date.parse(payload.ts || "");
    if (Number.isFinite(payloadTime) && Date.now() - payloadTime > 5000) {
      return {
        source: payload.source,
        deviceId: payload.device_id || "esp32c5-csi-demo",
        presence: false,
        motion: false,
        jitter: 0,
        energy: 0,
        motionLevel: "unknown",
        event: "sensor_degraded",
        stateName: "sensor_degraded",
        rawBytes: 0,
        calibrationStatus: "disabled",
        calibrationProgress: 0,
        calibrationPhase: "disabled",
        leaveProgress: 1,
        radarAvailable: false,
        radarPresence: false,
        radarAssistActive: false,
      };
    }
    return normalizeBridgeSample(payload);
  } catch {
    return null;
  }
}

function maybeLogEvents(sample) {
  if (sample.calibrationStatus === "calibrating") return;

  if (state.lastSource !== sample.source && isBridgeSource(sample.source)) {
    addEvent("source", `数据源切换为 ${sourceName(sample.source)}`);
  }

  if (state.lastPresence !== sample.presence) {
    addEvent("presence", sample.presence ? "监测区域有人" : "监测区域无人");
  }

  if (sample.presence && state.lastMotion !== sample.motion) {
    addEvent("motion", sample.motion ? "检测到人体活动" : "人体活动停止，当前为静止状态");
  }

  if (sample.stateName === "abnormal" && state.lastStateName !== "abnormal") {
    addEvent("abnormal", "检测到异常候选状态");
  }

  state.lastPresence = sample.presence;
  state.lastMotion = sample.motion;
  state.lastSource = sample.source;
}

function updateRadarAssistText(sample) {
  if (!elements.radarAssistText) return;

  if (!sample.radarAvailable) {
    elements.radarAssistText.textContent = "辅助雷达：未接入";
    return;
  }

  const assist = sample.radarAssistActive ? "（辅助触发）" : "";
  elements.radarAssistText.textContent = `辅助雷达：${sample.radarPresence ? "有人" : "无人"}${assist}`;
}

function updatePayload(sample) {
  const rawText = sample.rawBytes ? ` / ${sample.rawBytes}B` : "";
  const radarText = sample.radarAvailable ? ` / LD2410D ${sample.radarPresence ? "ON" : "OFF"}` : " / LD2410D --";
  elements.lastPayload.textContent = `${sourceName(sample.source)} / ${sample.stateName} / jitter ${formatJitter(sample.jitter)} / score ${sample.energy}${radarText}${rawText}`;
  updateRadarAssistText(sample);
}

function normalizeBridgeSample(payload) {
  const calibrating = payload.calibration_status === "calibrating";
  const rawPresence = calibrating ? false : payload.fused_presence ?? payload.presence ?? payload.csi_presence;
  const rawMotion = calibrating ? false : payload.fused_motion ?? payload.motion ?? false;
  const displayPresence = Boolean(rawPresence || rawMotion);
  const radar = payload.radar || {};
  const radarPresence = payload.radar_presence ?? radar.ld2410d_presence;
  const radarAvailable = radarPresence !== null && radarPresence !== undefined;

  return {
    source: payload.source,
    deviceId: payload.device_id || "esp32c5-csi-demo",
    presence: displayPresence,
    motion: Boolean(rawMotion),
    jitter: Number(radar.jitter ?? payload.waveform_jitter ?? 0),
    energy: Math.max(0, Math.min(100, Number(payload.activity_score ?? payload.energy ?? 0))),
    motionLevel: payload.motion_level || "low",
    event: payload.event || (rawMotion ? "motion" : "presence"),
    stateName: payload.state || (rawMotion ? "active" : displayPresence ? "still" : "empty"),
    rawBytes: Number(payload.raw_bytes || 0),
    calibrationStatus: payload.calibration_status || "disabled",
    calibrationProgress: Number(payload.calibration_progress || 0),
    calibrationPhase: payload.calibration_phase || "disabled",
    leaveProgress: Number(payload.leave_progress || 0),
    radarAvailable,
    radarPresence: Boolean(radarPresence),
    radarAssistActive: Boolean(payload.radar_assist_active ?? radar.ld2410d_assist_active),
  };
}

async function step() {
  elements.clock.textContent = nowText();
  if (!state.running) return;

  const sample = (await readBridgeSample()) || currentScenario(state.tick);
  if (state.lastStateName === sample.stateName) state.stateSeconds += 1;
  else state.stateSeconds = 0;

  renderSample(sample);
  maybeLogEvents(sample);
  state.lastStateName = sample.stateName;
  state.tick += 1;
}

function setRunning(isRunning) {
  state.running = isRunning;
  elements.body.classList.toggle("paused", !isRunning);
  elements.modeLabel.textContent = isRunning ? "运行中" : "已暂停";
  elements.pauseBtn.innerHTML = isRunning ? `${icons.pause}暂停` : `${icons.play}继续`;
}

function reset() {
  state.tick = 0;
  state.stateSeconds = 0;
  state.jitterHistory = Array(28).fill(0);
  state.energyHistory = Array(28).fill(0);
  state.events = [];
  state.lastPresence = null;
  state.lastMotion = null;
  state.lastStateName = null;
  state.lastSource = null;
  renderEvents();
  renderSample(currentScenario(0));
}

elements.startBtn.addEventListener("click", () => setRunning(true));
elements.pauseBtn.addEventListener("click", () => setRunning(!state.running));
elements.resetBtn.addEventListener("click", reset);
elements.eventFilter.addEventListener("change", renderEvents);

reset();
step();
setInterval(step, 1000);
