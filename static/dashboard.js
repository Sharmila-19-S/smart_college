const fanGrid = document.getElementById("fanGrid");
const connChip = document.getElementById("connChip");
const clockChip = document.getElementById("clockChip");
const logBox = document.getElementById("logBox");
const allOnBtn = document.getElementById("allOnBtn");
const allOffBtn = document.getElementById("allOffBtn");
const refreshBtn = document.getElementById("refreshBtn");

const fanState = { 1: false, 2: false, 3: false, 4: false };

function nowTime() {
  return new Date().toLocaleTimeString();
}

function log(msg) {
  const line = document.createElement("p");
  line.className = "log-line";
  line.textContent = `[${nowTime()}] ${msg}`;
  logBox.prepend(line);
  while (logBox.children.length > 45) {
    logBox.removeChild(logBox.lastChild);
  }
}

function renderCards() {
  fanGrid.innerHTML = "";
  for (let i = 1; i <= 4; i++) {
    const isOn = !!fanState[i];
    const card = document.createElement("article");
    card.className = "panel fan-card";
    card.innerHTML = `
      <h3 class="fan-title">Fan ${i}</h3>
      <p class="state ${isOn ? "on" : "off"}">Status: ${isOn ? "ON" : "OFF"}</p>
      <div class="card-actions">
        <button class="btn btn-on" data-fan="${i}" data-action="on">ON</button>
        <button class="btn btn-off" data-fan="${i}" data-action="off">OFF</button>
      </div>
    `;
    fanGrid.appendChild(card);
  }
}

async function apiJson(url, options = {}) {
  const res = await fetch(url, options);
  const data = await res.json();
  if (!res.ok || !data.ok) {
    throw new Error(data.error || data.message || `HTTP ${res.status}`);
  }
  return data;
}

function setLoading(loading) {
  allOnBtn.disabled = loading;
  allOffBtn.disabled = loading;
  refreshBtn.disabled = loading;
  document.querySelectorAll(".card-actions .btn").forEach((btn) => {
    btn.disabled = loading;
  });
}

function applyFans(payloadFans) {
  for (let i = 1; i <= 4; i++) {
    fanState[i] = !!payloadFans[String(i)];
  }
  renderCards();
}

async function refreshStatus() {
  try {
    const health = await apiJson("/api/health");
    connChip.textContent = health.ok
      ? `ESP Online ${health.esp_ip}:${health.esp_port}`
      : `ESP Offline ${health.esp_ip}:${health.esp_port}`;
    connChip.style.borderColor = health.ok ? "rgba(75,224,127,0.65)" : "rgba(255,123,123,0.7)";

    const status = await apiJson("/api/status");
    applyFans(status.fans);
    log("Status refreshed from ESP");
  } catch (err) {
    connChip.textContent = `ESP Connection Error`;
    connChip.style.borderColor = "rgba(255,123,123,0.7)";
    log(`Refresh failed: ${err.message}`);
  }
}

async function setFan(fanId, action) {
  try {
    setLoading(true);
    const data = await apiJson(`/api/fan/${fanId}/${action}`, { method: "POST" });
    applyFans(data.fans);
    log(`Fan ${fanId} -> ${action.toUpperCase()}`);
  } catch (err) {
    log(`Fan ${fanId} ${action.toUpperCase()} failed: ${err.message}`);
  } finally {
    setLoading(false);
  }
}

async function setAll(action) {
  try {
    setLoading(true);
    const data = await apiJson(`/api/all/${action}`, { method: "POST" });
    applyFans(data.fans);
    log(`All fans -> ${action.toUpperCase()}`);
  } catch (err) {
    log(`All ${action.toUpperCase()} failed: ${err.message}`);
  } finally {
    setLoading(false);
  }
}

fanGrid.addEventListener("click", (evt) => {
  const btn = evt.target.closest("button[data-fan][data-action]");
  if (!btn) return;
  setFan(btn.dataset.fan, btn.dataset.action);
});

allOnBtn.addEventListener("click", () => setAll("on"));
allOffBtn.addEventListener("click", () => setAll("off"));
refreshBtn.addEventListener("click", refreshStatus);

setInterval(() => {
  clockChip.textContent = nowTime();
}, 1000);

renderCards();
refreshStatus();
setInterval(refreshStatus, 6000);
