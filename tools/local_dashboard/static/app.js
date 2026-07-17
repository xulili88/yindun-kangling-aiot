const $ = (id) => document.getElementById(id);

const state = {
  running: true,
  useBridge: true,
  tick: 0,
  abnormalSeconds: 0,
  distanceHistory: Array(28).fill(1.8),
  energyHistory: Array(28).fill(72),
  events: [],
  lastPresence: null,
  lastMotion: null,
};

const elements = {
  body: document.body,
  clock: $("clock"),
  modeLabel: $("modeLabel"),
  presenceValue: $("presenceValue"),
  presenceNote: $("presenceNote"),
  motionValue: $("motionValue"),
  motionPill: $("motionPill"),
  signalValue: $("signalValue"),
  signalBar: $("signalBar"),
  distanceValue: $("distanceValue"),
  energyValue: $("energyValue"),
  abnormalTimer: $("abnormalTimer"),
  eventBody: $("eventBody"),
  eventFilter: $("eventFilter"),
  lastPayload: $("lastPayload"),
  distanceChart: $("distanceChart"),
  energyChart: $("energyChart"),
  startBtn: $("startBtn"),
  pauseBtn: $("pauseBtn"),
  resetBtn: $("resetBtn"),
};

const icons = {
  pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7V5Zm6 0h4v14h-4V5Z" /></svg>',
  play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7-11-7Z" /></svg>',
};

const labels = {
  presence: "存在检测",
  motion: "运动变化",
  abnormal: "异常提醒",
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

function currentScenario(tick) {
  const phase = tick % 54;

  if (phase < 9) {
    return {
      presence: false,
      motion: false,
      distance: 0,
      energy: 8 + Math.round(Math.random() * 5),
      signal: -74,
      event: "presence",
      stateName: "empty",
    };
  }

  if (phase < 23) {
    return {
      presence: true,
      motion: true,
      distance: 1.15 + Math.random() * 1.25,
      energy: 68 + Math.round(Math.random() * 21),
      signal: -56,
      event: "motion",
      stateName: "active",
    };
  }

  if (phase < 42) {
    return {
      presence: true,
      motion: false,
      distance: 1.7 + Math.random() * 0.42,
      energy: 42 + Math.round(Math.random() * 13),
      signal: -60,
      event: "presence",
      stateName: "still",
    };
  }

  return {
    presence: true,
    motion: false,
    distance: 1.86 + Math.random() * 0.22,
    energy: 36 + Math.round(Math.random() * 7),
    signal: -64,
    event: "abnormal",
    stateName: "abnormal",
  };
}

function addEvent(type, message) {
  state.events.unshift({
    time: nowText(),
    type,
    message,
  });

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
          <td><span class="event-type ${item.type}">${labels[item.type]}</span></td>
          <td>${item.message}</td>
        </tr>
      `,
    )
    .join("");
}

function drawChart(canvas, values, color, maxValue) {
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;
  const padding = 7;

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

    if (index === 0) {
      ctx.moveTo(x, y);
    } else {
      ctx.lineTo(x, y);
    }
  });

  ctx.stroke();
}

function updatePayload(sample) {
  const payload = {
    device_id: sample.device_id || "sensair-c5-demo",
    presence: sample.presence,
    motion: sample.motion,
    distance_m: Number(sample.distance.toFixed(2)),
    energy: sample.energy,
    signal_dbm: sample.signal,
    abnormal_seconds: state.abnormalSeconds,
    state: sample.stateName,
    event: sample.event,
    ts: new Date().toISOString(),
  };

  const sourceText = sample.source === "radar_bridge" ? "真实雷达桥接" : "模拟数据";
  const rawText = sample.raw_bytes ? ` / raw ${sample.raw_bytes}B` : "";
  elements.lastPayload.textContent = `${sourceText}：${payload.state} / ${payload.distance_m}m / ${payload.energy}${rawText}`;
  return payload;
}

function renderSample(sample) {
  elements.presenceValue.textContent = sample.presence ? "有人" : "无人";
  elements.presenceNote.textContent = sample.presence ? "检测到人体存在" : "未检测到人体存在";
  elements.motionValue.textContent = sample.motion ? "活动中" : "静止";
  elements.motionPill.textContent = sample.motion ? "motion" : "still";
  elements.distanceValue.textContent = sample.presence ? sample.distance.toFixed(2) : "--";
  elements.energyValue.textContent = sample.energy;
  elements.signalValue.textContent = sample.signal > -62 ? "强" : sample.signal > -70 ? "中" : "弱";
  elements.signalBar.style.width = `${Math.max(12, Math.min(96, sample.signal + 120))}%`;
  elements.abnormalTimer.textContent = formatDuration(state.abnormalSeconds);

  elements.body.classList.toggle("no-presence", !sample.presence);
  elements.body.classList.toggle("abnormal", sample.stateName === "abnormal");

  state.distanceHistory.push(sample.presence ? sample.distance : 0);
  state.energyHistory.push(sample.energy);
  state.distanceHistory.shift();
  state.energyHistory.shift();

  drawChart(elements.distanceChart, state.distanceHistory, "#0b8f86", 5);
  drawChart(elements.energyChart, state.energyHistory, "#f08a00", 100);

  updatePayload(sample);
}

function normalizeBridgeSample(payload) {
  return {
    source: payload.source,
    device_id: payload.device_id,
    presence: Boolean(payload.presence),
    motion: Boolean(payload.motion),
    distance: Number(payload.distance_m || 0),
    energy: Number(payload.energy || 0),
    signal: Number(payload.signal_dbm || -75),
    event: payload.event || "presence",
    stateName: payload.state || "empty",
    raw_bytes: Number(payload.raw_bytes || 0),
  };
}

async function readBridgeSample() {
  if (!state.useBridge) {
    return null;
  }

  try {
    const response = await fetch(`./dashboard_state.json?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) {
      return null;
    }

    const payload = await response.json();
    if (payload.source !== "radar_bridge") {
      return null;
    }

    return normalizeBridgeSample(payload);
  } catch {
    return null;
  }
}

function maybeLogEvents(sample) {
  if (state.lastPresence !== sample.presence) {
    addEvent("presence", sample.presence ? "检测到有人进入监测区域" : "监测区域恢复无人状态");
  }

  if (sample.presence && state.lastMotion !== sample.motion) {
    addEvent("motion", sample.motion ? "检测到人体移动" : "人体移动停止，进入静止观察");
  }

  if (sample.stateName === "abnormal" && state.abnormalSeconds === 1) {
    addEvent("abnormal", "静止持续时间超过演示阈值，触发疑似异常提醒");
  }

  state.lastPresence = sample.presence;
  state.lastMotion = sample.motion;
}

async function step() {
  elements.clock.textContent = nowText();

  if (!state.running) {
    return;
  }

  const sample = (await readBridgeSample()) || currentScenario(state.tick);

  if (sample.stateName === "abnormal") {
    state.abnormalSeconds += 1;
  } else {
    state.abnormalSeconds = 0;
  }

  renderSample(sample);
  maybeLogEvents(sample);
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
  state.abnormalSeconds = 0;
  state.distanceHistory = Array(28).fill(1.8);
  state.energyHistory = Array(28).fill(72);
  state.events = [];
  state.lastPresence = null;
  state.lastMotion = null;
  renderEvents();
  renderSample(currentScenario(0));
}

elements.startBtn.addEventListener("click", () => {
  setRunning(true);
});

elements.pauseBtn.addEventListener("click", () => {
  setRunning(!state.running);
});

elements.resetBtn.addEventListener("click", reset);
elements.eventFilter.addEventListener("change", renderEvents);

reset();
setInterval(step, 1000);
