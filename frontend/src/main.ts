import "./style.css";
import { NeuroFlyNetworkClient } from "./net/wsClient";
import type { CircuitInfo, ClientRole, NeuronNode, ServerMessage } from "./types";
import { NeuroFlyXRScene } from "./xr/xrScene";

const sceneContainer = document.getElementById("scene-container")!;
const vrButtonHost = document.getElementById("vr-button-host")!;

const btnNewSession = document.getElementById("btn-new-session") as HTMLButtonElement;
const inputPin = document.getElementById("input-pin") as HTMLInputElement;
const selectRole = document.getElementById("select-role") as HTMLSelectElement;
const btnJoinPin = document.getElementById("btn-join-pin") as HTMLButtonElement;
const connBadge = document.getElementById("conn-badge")!;
const btnToggleUi = document.getElementById("btn-toggle-ui") as HTMLButtonElement;

const panelLeft = document.getElementById("panel-left")!;
const panelRight = document.getElementById("panel-right")!;
const selectCircuit = document.getElementById("select-circuit") as HTMLSelectElement;
const circuitDesc = document.getElementById("circuit-desc")!;

const sliderIntensity = document.getElementById("slider-intensity") as HTMLInputElement;
const valIntensity = document.getElementById("val-intensity")!;
const sliderDuration = document.getElementById("slider-duration") as HTMLInputElement;
const valDuration = document.getElementById("val-duration")!;
const btnPause = document.getElementById("btn-pause") as HTMLButtonElement;
const btnReset = document.getElementById("btn-reset") as HTMLButtonElement;

const tickCounter = document.getElementById("tick-counter")!;
const motorBadge = document.getElementById("motor-badge")!;
const kpiSpeed = document.getElementById("kpi-speed")!;
const kpiWings = document.getElementById("kpi-wings")!;
const kpiProboscis = document.getElementById("kpi-proboscis")!;
const kpiYaw = document.getElementById("kpi-yaw")!;
const neuronBarsContainer = document.getElementById("neuron-bars")!;
const telemetryLog = document.getElementById("telemetry-log")!;
const btnRefreshLog = document.getElementById("btn-refresh-log") as HTMLButtonElement;

const xrScene = new NeuroFlyXRScene(sceneContainer, vrButtonHost);
const net = new NeuroFlyNetworkClient();

let circuitsCatalog: CircuitInfo[] = [];
let isPaused = false;
const barRefs = new Map<string, { fill: HTMLElement; val: HTMLElement }>();

function buildNeuronBars(nodes: NeuronNode[]): void {
  neuronBarsContainer.innerHTML = "";
  barRefs.clear();

  const order: Record<string, number> = {
    sensory: 0,
    interneuron: 1,
    descending: 2,
    motor: 3,
  };
  const sorted = [...nodes].sort((a, b) => (order[a.layer] ?? 9) - (order[b.layer] ?? 9));

  for (const n of sorted) {
    const row = document.createElement("div");
    row.className = "neuron-row";
    row.title = `${n.display_name} (${n.neurotransmitter})`;

    const nameEl = document.createElement("span");
    nameEl.className = "neuron-name";
    nameEl.textContent = n.node_key;

    const track = document.createElement("div");
    track.className = "bar-track";
    const fill = document.createElement("div");
    fill.className = `bar-fill ${n.layer}`;
    track.appendChild(fill);

    const valEl = document.createElement("span");
    valEl.className = "neuron-val";
    valEl.textContent = "0.00";

    row.append(nameEl, track, valEl);
    neuronBarsContainer.appendChild(row);
    barRefs.set(n.node_key, { fill, val: valEl });
  }
}

async function refreshTelemetryHistory(): Promise<void> {
  if (!net.currentPin) return;
  const events = await net.fetchTelemetry(net.currentPin, 12);
  telemetryLog.innerHTML = "";
  if (events.length === 0) {
    telemetryLog.innerHTML = `<div class="log-item"><span>Sin eventos aún</span></div>`;
    return;
  }
  for (const ev of events) {
    const item = document.createElement("div");
    item.className = "log-item";
    const stim = ev.stimulus_code ? ` [${ev.stimulus_code}]` : "";
    item.innerHTML = `<span>#${ev.tick} ${ev.motor_action}${stim}</span><span>(${ev.fly_pos_x.toFixed(1)}, ${ev.fly_pos_z.toFixed(1)})</span>`;
    telemetryLog.appendChild(item);
  }
}

net.onConnectionChange = (connected, reason) => {
  if (connected && net.currentPin) {
    connBadge.className = "conn-badge connected";
    connBadge.textContent = `PIN: ${net.currentPin} (${net.currentRole.toUpperCase()})`;
    inputPin.value = net.currentPin;
    void refreshTelemetryHistory();
  } else {
    connBadge.className = "conn-badge disconnected";
    connBadge.textContent = reason ? `Desconectado: ${reason}` : "Desconectado";
  }
};

net.onMessage = (msg: ServerMessage) => {
  if (msg.type === "topology") {
    xrScene.applyTopology(msg);
    buildNeuronBars(msg.nodes);
    selectCircuit.value = msg.circuit_code;
    updateCircuitDescription(msg.circuit_code);
  } else if (msg.type === "state_update") {
    xrScene.applyStateUpdate(msg);

    tickCounter.textContent = `Tick #${msg.tick} • VR:${msg.connected_clients.vr ?? 0} Ctrl:${msg.connected_clients.controller ?? 0}`;
    motorBadge.textContent = msg.motor_action;
    motorBadge.className = `motor-badge action-${msg.motor_action}`;

    kpiSpeed.textContent = `${msg.fly.speed.toFixed(2)} m/s`;
    kpiWings.textContent = `${msg.fly.wing_beat_hz.toFixed(0)} Hz`;
    kpiProboscis.textContent = `${Math.round(msg.fly.proboscis_extension * 100)} %`;
    kpiYaw.textContent = `${msg.fly.yaw_deg.toFixed(0)}°`;

    for (const [key, val] of Object.entries(msg.activations)) {
      const ref = barRefs.get(key);
      if (ref) {
        ref.fill.style.width = `${Math.min(100, Math.round(val * 100))}%`;
        ref.val.textContent = val.toFixed(2);
      }
    }

    if (msg.tick % 40 === 0) {
      void refreshTelemetryHistory();
    }
  } else if (msg.type === "session_status") {
    isPaused = msg.paused;
    btnPause.textContent = isPaused ? "▶ Reanudar" : "⏸ Pausar";
  }
};

// Acciones disparadas desde los botones 3D del HUD dentro de Meta Quest 2 o ratón
xrScene.onHudAction = (actionId: string) => {
  if (actionId === "reset") {
    xrScene.fly.clearTrail();
    net.resetSimulation();
  } else {
    net.triggerStimulus(
      actionId,
      parseFloat(sliderIntensity.value),
      parseInt(sliderDuration.value, 10)
    );
  }
};

function updateCircuitDescription(code: string): void {
  const found = circuitsCatalog.find((c) => c.code === code);
  if (found) {
    circuitDesc.textContent = `${found.description} (${found.neuron_count} neuronas, ${found.synapse_count} sinapsis).`;
  }
}

// Eventos de UI 2D
sliderIntensity.addEventListener("input", () => {
  valIntensity.textContent = Number(sliderIntensity.value).toFixed(2);
});

sliderDuration.addEventListener("input", () => {
  valDuration.textContent = `${sliderDuration.value} ms`;
});

document.querySelectorAll<HTMLButtonElement>(".stim-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const stim = btn.dataset.stim;
    if (stim) {
      net.triggerStimulus(
        stim,
        parseFloat(sliderIntensity.value),
        parseInt(sliderDuration.value, 10)
      );
    }
  });
});

selectCircuit.addEventListener("change", () => {
  xrScene.fly.clearTrail();
  net.switchCircuit(selectCircuit.value);
  updateCircuitDescription(selectCircuit.value);
});

btnPause.addEventListener("click", () => {
  isPaused = !isPaused;
  net.togglePause(isPaused);
});

btnReset.addEventListener("click", () => {
  xrScene.fly.clearTrail();
  net.resetSimulation();
});

btnRefreshLog.addEventListener("click", () => {
  void refreshTelemetryHistory();
});

btnToggleUi.addEventListener("click", () => {
  panelLeft.classList.toggle("hidden");
  panelRight.classList.toggle("hidden");
});

btnNewSession.addEventListener("click", async () => {
  try {
    const chosenCircuit = selectCircuit.value || "neurofly_integrated";
    const session = await net.createSession(chosenCircuit);
    xrScene.fly.clearTrail();
    const role = selectRole.value as ClientRole;
    net.connect(session.pin, role);
    window.history.replaceState(null, "", `?pin=${session.pin}&role=${role}`);
  } catch (err) {
    connBadge.textContent = "Error al crear sala";
    console.error(err);
  }
});

btnJoinPin.addEventListener("click", () => {
  const pin = inputPin.value.trim().toUpperCase();
  if (pin.length < 4) return;
  xrScene.fly.clearTrail();
  const role = selectRole.value as ClientRole;
  net.connect(pin, role);
  window.history.replaceState(null, "", `?pin=${pin}&role=${role}`);
});

async function bootstrap(): Promise<void> {
  try {
    circuitsCatalog = await net.fetchCircuits();
    selectCircuit.innerHTML = "";
    for (const c of circuitsCatalog) {
      const opt = document.createElement("option");
      opt.value = c.code;
      opt.textContent = c.name;
      selectCircuit.appendChild(opt);
    }
    updateCircuitDescription(selectCircuit.value);

    // Si la URL incluye ?pin=XXXXXX, nos unimos directamente; si no, reutilizamos la primera sala activa o creamos una
    const params = new URLSearchParams(window.location.search);
    const urlPin = params.get("pin");
    const urlRole = (params.get("role") as ClientRole | null) ?? "vr";
    selectRole.value = urlRole;

    if (urlPin) {
      net.connect(urlPin, urlRole);
    } else {
      const existing = await net.listSessions();
      if (existing.length > 0) {
        net.connect(existing[0].pin, urlRole);
      } else {
        const created = await net.createSession("neurofly_integrated");
        net.connect(created.pin, urlRole);
      }
    }
  } catch (err) {
    connBadge.textContent = "Reintentando conexión con Backend...";
    console.error("Error inicializando NeuroFly XR:", err);
    setTimeout(() => void bootstrap(), 2000);
  }
}

void bootstrap();
