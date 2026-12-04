import type {
  CircuitInfo,
  ClientRole,
  ServerMessage,
  SessionInfo,
  TelemetryEvent,
} from "../types";

export class NeuroFlyNetworkClient {
  private ws: WebSocket | null = null;
  public currentPin: string | null = null;
  public currentRole: ClientRole = "vr";

  public onMessage: ((msg: ServerMessage) => void) | null = null;
  public onConnectionChange: ((connected: boolean, reason?: string) => void) | null = null;

  async fetchCircuits(): Promise<CircuitInfo[]> {
    const res = await fetch("/api/circuits");
    if (!res.ok) throw new Error("No se pudieron cargar los circuitos");
    return res.json();
  }

  async createSession(circuitCode = "neurofly_integrated"): Promise<SessionInfo> {
    const res = await fetch("/api/sessions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ circuit_code: circuitCode }),
    });
    if (!res.ok) throw new Error("No se pudo crear la sesión");
    return res.json();
  }

  async listSessions(): Promise<SessionInfo[]> {
    const res = await fetch("/api/sessions");
    if (!res.ok) return [];
    return res.json();
  }

  async fetchTelemetry(pin: string, limit = 15): Promise<TelemetryEvent[]> {
    const res = await fetch(`/api/sessions/${encodeURIComponent(pin)}/telemetry?limit=${limit}`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.events ?? [];
  }

  connect(pin: string, role: ClientRole): void {
    this.disconnect();
    const normalizedPin = pin.trim().toUpperCase();
    this.currentPin = normalizedPin;
    this.currentRole = role;

    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const url = `${proto}//${window.location.host}/ws/${encodeURIComponent(normalizedPin)}?role=${role}`;

    const ws = new WebSocket(url);
    this.ws = ws;

    ws.onopen = () => {
      this.onConnectionChange?.(true);
    };

    ws.onmessage = (ev) => {
      try {
        const parsed = JSON.parse(ev.data) as ServerMessage;
        this.onMessage?.(parsed);
      } catch {
        // Ignorar tramas malformadas
      }
    };

    ws.onclose = (ev) => {
      if (this.ws === ws) {
        this.ws = null;
        this.onConnectionChange?.(false, ev.reason || `Cerrado (${ev.code})`);
      }
    };

    ws.onerror = () => {
      this.onConnectionChange?.(false, "Error de red WebSocket");
    };
  }

  disconnect(): void {
    if (this.ws) {
      const old = this.ws;
      this.ws = null;
      old.close();
    }
  }

  triggerStimulus(stimulusCode: string, intensity = 0.95, durationMs = 1500): void {
    this.send({
      type: "trigger_stimulus",
      stimulus_code: stimulusCode,
      intensity,
      duration_ms: durationMs,
    });
  }

  switchCircuit(circuitCode: string): void {
    this.send({
      type: "switch_circuit",
      circuit_code: circuitCode,
    });
  }

  togglePause(paused: boolean): void {
    this.send({
      type: "pause",
      paused,
    });
  }

  resetSimulation(): void {
    this.send({ type: "reset" });
  }

  private send(payload: Record<string, unknown>): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(payload));
    }
  }
}
