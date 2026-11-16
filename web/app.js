const $ = id => document.getElementById(id);
const state = { deviceId: "", threshold: localStorage.getItem("iot-temperature-threshold") };
const formatNumber = value => Number(value).toFixed(2);
const formatTemperature = value => `${formatNumber(value)} °C`;
const formatTime = value => new Date(value).toLocaleString("es-CL");

function setConnection(kind, text) {
  $("connection").className = `connection ${kind}`;
  $("connection").lastElementChild.textContent = text;
}

function setAlert(id, kind, text) {
  const element = $(id);
  element.className = `alert ${kind}`;
  element.textContent = text;
}

function showReading(reading) {
  $("temperature").textContent = formatTemperature(reading.temperatura);
  $("humidity").textContent = formatNumber(reading.humedad);
  const waterPercent = reading.nivelAgua * 25;
  $("water").textContent = `${waterPercent}%`;
  $("water-fill").style.width = `${waterPercent}%`;
  $("active-device").textContent = reading.deviceId;
  $("reading-time").textContent = formatTime(reading.receivedAt);
  $("updated").textContent = `Actualizado: ${formatTime(reading.receivedAt)}`;
  setAlert("water-alert", reading.nivelAgua <= 1 ? "danger" : "ok", reading.nivelAgua <= 1 ? `Agua baja: ${waterPercent}%` : `Nivel de agua normal: ${waterPercent}%`);
  const threshold = state.threshold === null || state.threshold === "" ? null : Number(state.threshold);
  setAlert("temp-alert", threshold === null ? "neutral" : Number(reading.temperatura) > threshold ? "danger" : "ok", threshold === null ? "Umbral de temperatura no configurado" : Number(reading.temperatura) > threshold ? `Temperatura sobre el umbral (${formatTemperature(threshold)})` : `Temperatura bajo el umbral (${formatTemperature(threshold)})`);
  const age = Date.now() - new Date(reading.receivedAt).getTime();
  setConnection(age > 30000 ? "waiting" : "live", age > 30000 ? "Lectura antigua" : "Datos en vivo");
}

function showHistory(readings) {
  $("count").textContent = `${readings.length} ${readings.length === 1 ? "registro" : "registros"}`;
  const body = $("history");
  body.replaceChildren();
  if (!readings.length) {
    const row = body.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 5;
    cell.textContent = "Todavía no hay lecturas.";
  }
  for (const reading of readings) {
    const row = body.insertRow();
    [formatTime(reading.receivedAt), reading.deviceId, formatTemperature(reading.temperatura), formatNumber(reading.humedad), `${reading.nivelAgua * 25}%`].forEach(value => {
      row.insertCell().textContent = value;
    });
  }
  drawChart([...readings].reverse());
}

function drawChart(readings) {
  const chart = $("chart");
  chart.replaceChildren();
  const ns = "http://www.w3.org/2000/svg";
  const add = (tag, attrs) => {
    const element = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    chart.appendChild(element);
    return element;
  };
  for (const y of [30, 80, 130, 180]) add("line", { x1: 30, y1: y, x2: 600, y2: y, stroke: "#2c4b58", "stroke-dasharray": "4 6" });
  if (!readings.length) return;
  const values = readings.map(r => Number(r.temperatura));
  const min = Math.min(...values) - 1;
  const max = Math.max(...values) + 1;
  const points = values.map((value, index) => `${30 + index * 570 / Math.max(1, values.length - 1)},${180 - (value - min) * 150 / (max - min)}`).join(" ");
  add("polyline", { points, fill: "none", stroke: "#69dcc4", "stroke-width": 3, "stroke-linejoin": "round", "stroke-linecap": "round" });
  for (const point of points.split(" ")) {
    const [cx, cy] = point.split(",");
    add("circle", { cx, cy, r: 4, fill: "#69dcc4" });
  }
}

async function refresh() {
  const query = state.deviceId ? `?deviceId=${encodeURIComponent(state.deviceId)}` : "";
  try {
    const [latestResponse, historyResponse] = await Promise.all([
      fetch(`/sensor-data/latest${query}`, { cache: "no-store" }),
      fetch(`/sensor-data${query ? `${query}&` : "?"}limit=10`, { cache: "no-store" })
    ]);
    if (!historyResponse.ok) throw new Error(`Histórico: HTTP ${historyResponse.status}`);
    const history = await historyResponse.json();
    showHistory(history);
    if (latestResponse.status === 404) {
      $("message").textContent = "Todavía no hay lecturas para este filtro.";
      $("message").className = "message";
      setConnection("waiting", "Sin datos");
      ["temperature", "humidity", "water", "active-device"].forEach(id => $(id).textContent = "—");
      $("water-fill").style.width = "0";
      $("reading-time").textContent = "Sin registro";
      $("updated").textContent = "Sin lecturas";
      setAlert("water-alert", "neutral", "Esperando nivel de agua");
      setAlert("temp-alert", "neutral", "Esperando temperatura");
      return;
    }
    if (!latestResponse.ok) throw new Error(`Última lectura: HTTP ${latestResponse.status}`);
    showReading(await latestResponse.json());
    $("message").textContent = "";
    $("message").className = "message";
  } catch (error) {
    setConnection("error", "Sin conexión");
    $("message").textContent = `No se pudieron actualizar los datos. ${error.message}`;
    $("message").className = "message error";
  }
}

$("apply").addEventListener("click", () => { state.deviceId = $("device").value.trim(); refresh(); });
$("device").addEventListener("keydown", event => { if (event.key === "Enter") $("apply").click(); });
$("threshold").value = state.threshold ?? "";
$("set-threshold").addEventListener("click", () => {
  state.threshold = $("threshold").value;
  if (state.threshold === "") localStorage.removeItem("iot-temperature-threshold");
  else localStorage.setItem("iot-temperature-threshold", state.threshold);
  refresh();
});
refresh();
setInterval(refresh, 10000);
