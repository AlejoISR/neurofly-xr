import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { VRButton } from "three/examples/jsm/webxr/VRButton.js";
import { XRControllerModelFactory } from "three/examples/jsm/webxr/XRControllerModelFactory.js";
import type { StateUpdateMessage, TopologyMessage } from "../types";
import { BrainTelemetryHUD3D } from "./brainHud3d";
import { Drosophila3D } from "./flyModel";

export class NeuroFlyXRScene {
  private readonly scene = new THREE.Scene();
  private readonly camera: THREE.PerspectiveCamera;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly controls: OrbitControls;
  private readonly clock = new THREE.Clock();

  public readonly fly = new Drosophila3D();
  public readonly brainHud = new BrainTelemetryHUD3D();

  private readonly raycaster = new THREE.Raycaster();
  private readonly pointer = new THREE.Vector2();
  private readonly tempMatrix = new THREE.Matrix4();

  // Indicadores visuales de estímulos en la arena 3D
  private readonly leftLightBeacon: THREE.Mesh;
  private readonly rightLightBeacon: THREE.Mesh;
  private readonly foodDishGlow: THREE.Mesh;
  private readonly loomingDome: THREE.Mesh;

  public onHudAction: ((actionId: string) => void) | null = null;

  constructor(container: HTMLElement, vrButtonHost: HTMLElement) {
    this.scene.background = new THREE.Color(0x060b16);
    this.scene.fog = new THREE.FogExp2(0x060b16, 0.065);

    this.camera = new THREE.PerspectiveCamera(
      65,
      container.clientWidth / Math.max(1, container.clientHeight),
      0.05,
      60
    );
    this.camera.position.set(0, 1.65, 2.35);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(container.clientWidth, container.clientHeight);
    this.renderer.xr.enabled = true;
    container.appendChild(this.renderer.domElement);

    // Botón oficial WebXR para entrar en Meta Quest 2
    const vrBtn = VRButton.createButton(this.renderer);
    vrBtn.classList.add("neurofly-vr-btn");
    vrButtonHost.appendChild(vrBtn);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.target.set(-0.25, 1.25, -1.2);
    this.controls.enableDamping = true;
    this.controls.maxPolarAngle = Math.PI * 0.52;
    this.controls.minDistance = 0.8;
    this.controls.maxDistance = 7.5;

    // Iluminación de laboratorio espacial
    const hemi = new THREE.HemisphereLight(0xbae6fd, 0x0f172a, 1.15);
    this.scene.add(hemi);

    const dirLight = new THREE.DirectionalLight(0xffffff, 1.35);
    dirLight.position.set(2.5, 5.0, 2.0);
    this.scene.add(dirLight);

    // Arena circular de vuelo (radio = 2.6 m acorde al backend)
    const grid = new THREE.GridHelper(6.4, 24, 0x1e3a8a, 0x0f172a);
    this.scene.add(grid);

    const arenaBoundary = new THREE.Mesh(
      new THREE.RingGeometry(2.56, 2.62, 64),
      new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.45,
      })
    );
    arenaBoundary.rotation.x = -Math.PI / 2;
    arenaBoundary.position.y = 0.01;
    this.scene.add(arenaBoundary);

    // Estímulos espaciales visibles dentro de la escena VR
    const beaconGeo = new THREE.CylinderGeometry(0.08, 0.08, 2.2, 16);
    this.leftLightBeacon = new THREE.Mesh(
      beaconGeo,
      new THREE.MeshStandardMaterial({
        color: 0x0ea5e9,
        emissive: 0x0ea5e9,
        emissiveIntensity: 0.12,
        transparent: true,
        opacity: 0.55,
      })
    );
    this.leftLightBeacon.position.set(-2.35, 1.1, -0.6);

    this.rightLightBeacon = new THREE.Mesh(
      beaconGeo,
      new THREE.MeshStandardMaterial({
        color: 0x0ea5e9,
        emissive: 0x0ea5e9,
        emissiveIntensity: 0.12,
        transparent: true,
        opacity: 0.55,
      })
    );
    this.rightLightBeacon.position.set(2.35, 1.1, -0.6);

    // Placa Petri con sacarosa en el suelo de la arena
    this.foodDishGlow = new THREE.Mesh(
      new THREE.CylinderGeometry(0.42, 0.46, 0.05, 32),
      new THREE.MeshStandardMaterial({
        color: 0x22c55e,
        emissive: 0x16a34a,
        emissiveIntensity: 0.2,
        transparent: true,
        opacity: 0.72,
      })
    );
    this.foodDishGlow.position.set(0, 0.025, -0.8);

    // Cúpula de amenaza looming (se ilumina al disparar looming_front / looming_left)
    this.loomingDome = new THREE.Mesh(
      new THREE.SphereGeometry(2.65, 28, 18, 0, Math.PI * 2, 0, Math.PI * 0.5),
      new THREE.MeshBasicMaterial({
        color: 0xef4444,
        wireframe: true,
        transparent: true,
        opacity: 0.0,
      })
    );

    this.scene.add(
      this.leftLightBeacon,
      this.rightLightBeacon,
      this.foodDishGlow,
      this.loomingDome,
      this.fly.root,
      this.fly.trailLine,
      this.brainHud.group
    );

    this.setupVRControllers();
    this.setupDesktopInteractions(container);

    this.renderer.setAnimationLoop(() => this.renderFrame());
  }

  private setupVRControllers(): void {
    const modelFactory = new XRControllerModelFactory();
    const laserGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, 0, -4),
    ]);
    const laserMat = new THREE.LineBasicMaterial({ color: 0x38bdf8 });

    for (let i = 0; i < 2; i++) {
      const controller = this.renderer.xr.getController(i);
      controller.add(new THREE.Line(laserGeo, laserMat));
      controller.addEventListener("selectstart", () => this.handleVRSelect(controller));
      this.scene.add(controller);

      const grip = this.renderer.xr.getControllerGrip(i);
      grip.add(modelFactory.createControllerModel(grip));
      this.scene.add(grip);
    }
  }

  private handleVRSelect(controller: THREE.Object3D): void {
    this.tempMatrix.identity().extractRotation(controller.matrixWorld);
    this.raycaster.ray.origin.setFromMatrixPosition(controller.matrixWorld);
    this.raycaster.ray.direction.set(0, 0, -1).applyMatrix4(this.tempMatrix);

    const meshes = this.brainHud.interactiveButtons.map((b) => b.mesh);
    const hits = this.raycaster.intersectObjects(meshes, false);
    if (hits.length > 0) {
      const actionId = hits[0].object.userData.actionId as string | undefined;
      if (actionId) {
        this.onHudAction?.(actionId);
      }
    }
  }

  private setupDesktopInteractions(container: HTMLElement): void {
    this.renderer.domElement.addEventListener("pointerdown", (ev) => {
      const rect = this.renderer.domElement.getBoundingClientRect();
      this.pointer.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
      this.pointer.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;

      this.raycaster.setFromCamera(this.pointer, this.camera);
      const meshes = this.brainHud.interactiveButtons.map((b) => b.mesh);
      const hits = this.raycaster.intersectObjects(meshes, false);
      if (hits.length > 0) {
        const actionId = hits[0].object.userData.actionId as string | undefined;
        if (actionId) {
          this.onHudAction?.(actionId);
        }
      }
    });

    window.addEventListener("resize", () => {
      const w = container.clientWidth;
      const h = Math.max(1, container.clientHeight);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    });
  }

  applyTopology(msg: TopologyMessage): void {
    this.brainHud.setTopology(msg.nodes, msg.edges);
  }

  applyStateUpdate(msg: StateUpdateMessage): void {
    this.fly.applySnapshot(msg.fly, msg.motor_action, msg.activations);
    this.brainHud.updateTelemetry(
      msg.pin,
      msg.motor_action,
      msg.circuit_code,
      msg.active_stimuli,
      msg.activations
    );

    const hasLeftLight = msg.active_stimuli.includes("light_left");
    const hasRightLight = msg.active_stimuli.includes("light_right");
    const hasFood = msg.active_stimuli.includes("food_sucrose");
    const hasLooming =
      msg.active_stimuli.includes("looming_front") || msg.active_stimuli.includes("looming_left");

    (this.leftLightBeacon.material as THREE.MeshStandardMaterial).emissiveIntensity = hasLeftLight
      ? 2.2
      : 0.12;
    (this.rightLightBeacon.material as THREE.MeshStandardMaterial).emissiveIntensity = hasRightLight
      ? 2.2
      : 0.12;
    (this.foodDishGlow.material as THREE.MeshStandardMaterial).emissiveIntensity = hasFood
      ? 2.0
      : 0.2;
    (this.loomingDome.material as THREE.MeshBasicMaterial).opacity = hasLooming ? 0.35 : 0.0;
  }

  private renderFrame(): void {
    const dt = Math.min(0.05, this.clock.getDelta());
    if (!this.renderer.xr.isPresenting) {
      this.controls.update();
    }
    this.fly.update(dt);
    this.renderer.render(this.scene, this.camera);
  }
}
