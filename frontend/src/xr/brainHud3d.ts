import * as THREE from "three";
import type { MotorAction, NeuronLayer, NeuronNode, SynapseEdge } from "../types";

const LAYER_COLORS: Record<NeuronLayer, number> = {
  sensory: 0x38bdf8,
  interneuron: 0xa855f7,
  descending: 0xf59e0b,
  motor: 0x22c55e,
};

export interface InteractiveButton3D {
  mesh: THREE.Mesh;
  actionId: string;
  label: string;
}

export class BrainTelemetryHUD3D {
  public readonly group = new THREE.Group();
  public readonly interactiveButtons: InteractiveButton3D[] = [];

  private readonly graphContainer = new THREE.Group();
  private readonly nodeMeshes = new Map<
    string,
    { mesh: THREE.Mesh; mat: THREE.MeshStandardMaterial; baseColor: THREE.Color }
  >();
  private readonly edgeLines: Array<{
    source: string;
    target: string;
    weight: number;
    mat: THREE.LineBasicMaterial;
  }> = [];

  private readonly headerCanvas: HTMLCanvasElement;
  private readonly headerCtx: CanvasRenderingContext2D;
  private readonly headerTex: THREE.CanvasTexture;

  constructor() {
    // Posicionado a la izquierda de la arena para verse cómodamente en VR junto a la mosca
    this.group.position.set(-1.55, 1.52, -1.65);
    this.group.rotation.y = 0.42;

    // Panel de fondo holográfico
    const backPanel = new THREE.Mesh(
      new THREE.PlaneGeometry(1.38, 1.32),
      new THREE.MeshPhysicalMaterial({
        color: 0x091122,
        transparent: true,
        opacity: 0.78,
        roughness: 0.25,
        metalness: 0.1,
        side: THREE.DoubleSide,
      })
    );
    this.group.add(backPanel);

    const border = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.PlaneGeometry(1.38, 1.32)),
      new THREE.LineBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.55 })
    );
    border.position.z = 0.002;
    this.group.add(border);

    // Cabecera Canvas 2D renderizada como textura 3D (PIN + Acción Motora + Circuito)
    this.headerCanvas = document.createElement("canvas");
    this.headerCanvas.width = 768;
    this.headerCanvas.height = 176;
    this.headerCtx = this.headerCanvas.getContext("2d")!;
    this.headerTex = new THREE.CanvasTexture(this.headerCanvas);

    const headerMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(1.3, 0.29),
      new THREE.MeshBasicMaterial({ map: this.headerTex, transparent: true })
    );
    headerMesh.position.set(0, 0.47, 0.01);
    this.group.add(headerMesh);

    // Cápsula translúcida del conectoma cerebral
    this.graphContainer.position.set(0, -0.02, 0.12);
    this.graphContainer.scale.setScalar(0.42);
    this.group.add(this.graphContainer);

    const brainShell = new THREE.Mesh(
      new THREE.SphereGeometry(1.05, 24, 18),
      new THREE.MeshBasicMaterial({
        color: 0x1e293b,
        wireframe: true,
        transparent: true,
        opacity: 0.16,
      })
    );
    brainShell.scale.set(1.15, 0.9, 0.95);
    this.graphContainer.add(brainShell);

    // Botonera 3D inferior (usable con puntero láser de Meta Quest 2 o clic de ratón)
    this.buildInteractiveButtons();
    this.drawHeader("SIN SESIÓN", "CRUISE", "neurofly_integrated", []);
  }

  private buildInteractiveButtons(): void {
    const specs = [
      { id: "light_left", label: "Luz Izq", color: "#0284c7" },
      { id: "light_right", label: "Luz Der", color: "#0284c7" },
      { id: "looming_front", label: "Looming!", color: "#dc2626" },
      { id: "food_sucrose", label: "Sacarosa", color: "#16a34a" },
      { id: "reset", label: "Reset", color: "#475569" },
    ];

    const startX = -0.52;
    const stepX = 0.26;

    specs.forEach((spec, idx) => {
      const canvas = document.createElement("canvas");
      canvas.width = 256;
      canvas.height = 96;
      const ctx = canvas.getContext("2d")!;
      ctx.beginPath();
      ctx.fillStyle = spec.color;
      ctx.roundRect(6, 6, 244, 84, 16);
      ctx.fill();
      ctx.strokeStyle = "#e2e8f0";
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 32px Inter, system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(spec.label, 128, 50);

      const tex = new THREE.CanvasTexture(canvas);
      const mesh = new THREE.Mesh(
        new THREE.BoxGeometry(0.23, 0.09, 0.025),
        new THREE.MeshBasicMaterial({ map: tex })
      );
      mesh.position.set(startX + idx * stepX, -0.54, 0.025);
      mesh.userData.actionId = spec.id;
      this.group.add(mesh);

      this.interactiveButtons.push({
        mesh,
        actionId: spec.id,
        label: spec.label,
      });
    });
  }

  setTopology(nodes: NeuronNode[], edges: SynapseEdge[]): void {
    // Limpiar grafo previo manteniendo la cápsula base (índice 0)
    while (this.graphContainer.children.length > 1) {
      const child = this.graphContainer.children.pop()!;
      this.graphContainer.remove(child);
    }
    this.nodeMeshes.clear();
    this.edgeLines.length = 0;

    const posMap = new Map<string, THREE.Vector3>();
    const sphereGeo = new THREE.SphereGeometry(0.068, 16, 12);

    for (const n of nodes) {
      const baseHex = LAYER_COLORS[n.layer] ?? 0x38bdf8;
      const baseColor = new THREE.Color(baseHex);
      const mat = new THREE.MeshStandardMaterial({
        color: baseColor,
        emissive: baseColor.clone().multiplyScalar(0.25),
        roughness: 0.25,
      });
      const mesh = new THREE.Mesh(sphereGeo, mat);
      const v = new THREE.Vector3(n.pos[0], n.pos[1], n.pos[2]);
      mesh.position.copy(v);
      posMap.set(n.node_key, v);
      this.graphContainer.add(mesh);
      this.nodeMeshes.set(n.node_key, { mesh, mat, baseColor });
    }

    for (const e of edges) {
      const p1 = posMap.get(e.source);
      const p2 = posMap.get(e.target);
      if (!p1 || !p2) continue;

      const geo = new THREE.BufferGeometry().setFromPoints([p1, p2]);
      const isInhibitory = e.weight < 0;
      const mat = new THREE.LineBasicMaterial({
        color: isInhibitory ? 0xf43f5e : 0x38bdf8,
        transparent: true,
        opacity: 0.2,
      });
      const line = new THREE.Line(geo, mat);
      this.graphContainer.add(line);
      this.edgeLines.push({ source: e.source, target: e.target, weight: e.weight, mat });
    }
  }

  updateTelemetry(
    pin: string,
    action: MotorAction,
    circuitCode: string,
    activeStimuli: string[],
    activations: Record<string, number>
  ): void {
    for (const [key, entry] of this.nodeMeshes.entries()) {
      const act = activations[key] ?? 0;
      const scale = 0.75 + act * 1.45;
      entry.mesh.scale.setScalar(scale);
      entry.mat.emissive.copy(entry.baseColor).multiplyScalar(0.15 + act * 1.6);
    }

    for (const edge of this.edgeLines) {
      const srcAct = activations[edge.source] ?? 0;
      edge.mat.opacity = 0.12 + Math.min(0.88, srcAct * 0.95);
    }

    this.drawHeader(pin, action, circuitCode, activeStimuli);
  }

  private drawHeader(
    pin: string,
    action: MotorAction,
    circuitCode: string,
    activeStimuli: string[]
  ): void {
    const ctx = this.headerCtx;
    ctx.clearRect(0, 0, 768, 176);

    ctx.beginPath();
    ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
    ctx.roundRect(4, 4, 760, 168, 18);
    ctx.fill();

    ctx.fillStyle = "#94a3b8";
    ctx.font = "600 22px Inter, system-ui, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(`NEUROFLY XR HUD  •  PIN: ${pin}`, 26, 42);

    ctx.fillStyle = "#e2e8f0";
    ctx.font = "500 20px Inter, system-ui, sans-serif";
    ctx.fillText(`Circuito: ${circuitCode}`, 26, 84);

    const stimLabel = activeStimuli.length > 0 ? activeStimuli.join(", ") : "ninguno (autónomo)";
    ctx.fillStyle = activeStimuli.length > 0 ? "#fde047" : "#64748b";
    ctx.fillText(`Estímulo: ${stimLabel}`, 26, 124);

    // Insignia de estado motor a la derecha
    const badgeColors: Record<MotorAction, string> = {
      CRUISE: "#0284c7",
      TURN_LEFT: "#9333ea",
      TURN_RIGHT: "#db2777",
      LAND: "#d97706",
      FEED: "#16a34a",
      ESCAPE: "#dc2626",
    };
    ctx.beginPath();
    ctx.fillStyle = badgeColors[action] ?? "#0284c7";
    ctx.roundRect(520, 36, 220, 96, 16);
    ctx.fill();

    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 30px Inter, system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(action, 630, 94);

    this.headerTex.needsUpdate = true;
  }
}
