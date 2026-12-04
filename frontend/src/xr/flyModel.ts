import * as THREE from "three";
import type { FlyKinematics, MotorAction } from "../types";

const ACTION_COLORS: Record<MotorAction, number> = {
  CRUISE: 0x38bdf8,
  TURN_LEFT: 0xa855f7,
  TURN_RIGHT: 0xec4899,
  LAND: 0xf59e0b,
  FEED: 0x22c55e,
  ESCAPE: 0xef4444,
};

export class Drosophila3D {
  public readonly root = new THREE.Group();
  public readonly trailLine: THREE.Line;

  private readonly bodyGroup = new THREE.Group();
  private readonly leftWingPivot = new THREE.Group();
  private readonly rightWingPivot = new THREE.Group();
  private readonly proboscisMesh: THREE.Mesh;
  private readonly auraRing: THREE.Mesh;
  private readonly auraMat: THREE.MeshBasicMaterial;

  private targetPos = new THREE.Vector3(0, 1.35, -1.5);
  private targetQuat = new THREE.Quaternion();
  private wingBeatHz = 210;
  private proboscisExt = 0;
  private wingPhase = 0;
  private currentAction: MotorAction = "CRUISE";
  private leftDrive = 0.1;
  private rightDrive = 0.1;

  private readonly maxTrailPoints = 140;
  private readonly trailPositions: Float32Array;
  private readonly trailColors: Float32Array;
  private trailCount = 0;

  constructor() {
    this.root.position.copy(this.targetPos);
    // Escala aumentada (~18 cm) para apreciar claramente anatomía, alas y probóscide en VR
    this.bodyGroup.scale.setScalar(1.35);
    this.root.add(this.bodyGroup);

    const chitinMat = new THREE.MeshStandardMaterial({
      color: 0x8b5e34,
      roughness: 0.45,
      metalness: 0.15,
    });
    const darkBandMat = new THREE.MeshStandardMaterial({
      color: 0x291d12,
      roughness: 0.55,
    });
    const eyeMat = new THREE.MeshStandardMaterial({
      color: 0xd92626,
      emissive: 0x550808,
      roughness: 0.25,
    });
    const wingMat = new THREE.MeshPhysicalMaterial({
      color: 0xdbeafe,
      transparent: true,
      opacity: 0.48,
      roughness: 0.15,
      metalness: 0.05,
      side: THREE.DoubleSide,
    });

    // Tórax
    const thorax = new THREE.Mesh(new THREE.SphereGeometry(0.045, 20, 16), chitinMat);
    thorax.scale.set(0.9, 0.95, 1.25);
    this.bodyGroup.add(thorax);

    // Cabeza (+Z es hacia adelante en el sistema cinemático del motor)
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.032, 18, 14), chitinMat);
    head.position.set(0, 0.008, 0.068);
    head.scale.set(1.05, 0.95, 0.85);
    this.bodyGroup.add(head);

    // Ojos compuestos rojos característicos de Drosophila melanogaster
    const eyeGeo = new THREE.SphereGeometry(0.018, 14, 12);
    const leftEye = new THREE.Mesh(eyeGeo, eyeMat);
    leftEye.position.set(0.024, 0.012, 0.075);
    const rightEye = new THREE.Mesh(eyeGeo, eyeMat);
    rightEye.position.set(-0.024, 0.012, 0.075);
    this.bodyGroup.add(leftEye, rightEye);

    // Probóscide extensible (controlada por la motoneurona MN9)
    const probGeo = new THREE.CylinderGeometry(0.004, 0.007, 0.045, 10);
    probGeo.translate(0, -0.022, 0);
    const probMat = new THREE.MeshStandardMaterial({
      color: 0xfbbf24,
      emissive: 0x451a03,
      roughness: 0.4,
    });
    this.proboscisMesh = new THREE.Mesh(probGeo, probMat);
    this.proboscisMesh.position.set(0, -0.01, 0.082);
    this.proboscisMesh.rotation.x = 0.35;
    this.proboscisMesh.scale.y = 0.25;
    this.bodyGroup.add(this.proboscisMesh);

    // Abdomen estriado
    const abdomen = new THREE.Mesh(new THREE.SphereGeometry(0.048, 20, 16), chitinMat);
    abdomen.position.set(0, -0.008, -0.088);
    abdomen.scale.set(0.85, 0.82, 1.45);
    this.bodyGroup.add(abdomen);

    for (let i = 0; i < 3; i++) {
      const band = new THREE.Mesh(
        new THREE.TorusGeometry(0.036 - i * 0.004, 0.0045, 8, 20),
        darkBandMat
      );
      band.position.set(0, -0.008, -0.072 - i * 0.026);
      this.bodyGroup.add(band);
    }

    // Alas articuladas izquierda (+X cuando mira +Z) y derecha (-X)
    const wingGeo = new THREE.CircleGeometry(0.075, 18);
    wingGeo.scale(0.55, 1.35, 1);

    const leftWing = new THREE.Mesh(wingGeo, wingMat);
    leftWing.rotation.x = -Math.PI / 2;
    leftWing.position.set(0.032, 0, -0.045);
    this.leftWingPivot.position.set(0.022, 0.035, 0.0);
    this.leftWingPivot.add(leftWing);

    const rightWing = new THREE.Mesh(wingGeo, wingMat);
    rightWing.rotation.x = -Math.PI / 2;
    rightWing.position.set(-0.032, 0, -0.045);
    this.rightWingPivot.position.set(-0.022, 0.035, 0.0);
    this.rightWingPivot.add(rightWing);

    this.bodyGroup.add(this.leftWingPivot, this.rightWingPivot);

    // 6 patas estilizadas
    const legGeo = new THREE.CylinderGeometry(0.0025, 0.0018, 0.065, 6);
    for (const side of [-1, 1]) {
      for (const zOff of [0.025, 0.0, -0.025]) {
        const leg = new THREE.Mesh(legGeo, darkBandMat);
        leg.position.set(side * 0.032, -0.042, zOff);
        leg.rotation.z = side * 0.45;
        this.bodyGroup.add(leg);
      }
    }

    // Halo indicador del estado motor debajo de la mosca
    this.auraMat = new THREE.MeshBasicMaterial({
      color: ACTION_COLORS.CRUISE,
      transparent: true,
      opacity: 0.65,
      side: THREE.DoubleSide,
    });
    this.auraRing = new THREE.Mesh(new THREE.RingGeometry(0.11, 0.145, 32), this.auraMat);
    this.auraRing.rotation.x = -Math.PI / 2;
    this.auraRing.position.y = -0.07;
    this.root.add(this.auraRing);

    // Estela 3D coloreada según la decisión neuronal
    this.trailPositions = new Float32Array(this.maxTrailPoints * 3);
    this.trailColors = new Float32Array(this.maxTrailPoints * 3);
    const trailGeo = new THREE.BufferGeometry();
    trailGeo.setAttribute("position", new THREE.BufferAttribute(this.trailPositions, 3));
    trailGeo.setAttribute("color", new THREE.BufferAttribute(this.trailColors, 3));
    trailGeo.setDrawRange(0, 0);

    const trailMat = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.8,
    });
    this.trailLine = new THREE.Line(trailGeo, trailMat);
    this.trailLine.frustumCulled = false;
  }

  applySnapshot(
    fly: FlyKinematics,
    action: MotorAction,
    activations: Record<string, number>
  ): void {
    this.targetPos.set(fly.x, fly.y, fly.z);
    const euler = new THREE.Euler(
      THREE.MathUtils.degToRad(-fly.pitch_deg),
      THREE.MathUtils.degToRad(fly.yaw_deg),
      0,
      "YXZ"
    );
    this.targetQuat.setFromEuler(euler);

    this.wingBeatHz = fly.wing_beat_hz;
    this.proboscisExt = fly.proboscis_extension;
    this.currentAction = action;
    this.leftDrive = activations["b1_L"] ?? activations["DNa02_L"] ?? 0.1;
    this.rightDrive = activations["b1_R"] ?? activations["DNa02_R"] ?? 0.1;

    this.auraMat.color.setHex(ACTION_COLORS[action] ?? 0x38bdf8);
    this.pushTrailPoint(this.targetPos, ACTION_COLORS[action] ?? 0x38bdf8);
  }

  clearTrail(): void {
    this.trailCount = 0;
    this.trailLine.geometry.setDrawRange(0, 0);
  }

  private pushTrailPoint(pos: THREE.Vector3, hexColor: number): void {
    const c = new THREE.Color(hexColor);
    if (this.trailCount < this.maxTrailPoints) {
      const idx = this.trailCount * 3;
      this.trailPositions[idx] = pos.x;
      this.trailPositions[idx + 1] = pos.y;
      this.trailPositions[idx + 2] = pos.z;
      this.trailColors[idx] = c.r;
      this.trailColors[idx + 1] = c.g;
      this.trailColors[idx + 2] = c.b;
      this.trailCount++;
    } else {
      this.trailPositions.copyWithin(0, 3);
      this.trailColors.copyWithin(0, 3);
      const idx = (this.maxTrailPoints - 1) * 3;
      this.trailPositions[idx] = pos.x;
      this.trailPositions[idx + 1] = pos.y;
      this.trailPositions[idx + 2] = pos.z;
      this.trailColors[idx] = c.r;
      this.trailColors[idx + 1] = c.g;
      this.trailColors[idx + 2] = c.b;
    }
    this.trailLine.geometry.setDrawRange(0, this.trailCount);
    this.trailLine.geometry.attributes.position.needsUpdate = true;
    this.trailLine.geometry.attributes.color.needsUpdate = true;
  }

  update(dt: number): void {
    // Interpolación suave para mantener 72-90 FPS fluidos en Meta Quest 2
    const lerpFactor = 1 - Math.exp(-14 * dt);
    this.root.position.lerp(this.targetPos, lerpFactor);
    this.root.quaternion.slerp(this.targetQuat, lerpFactor);

    // Batido alar visible y diferencial entre ala izquierda y derecha (b1_L vs b1_R)
    if (this.wingBeatHz > 5) {
      // Escalamos visualmente la frecuencia real (210 Hz) para evitar aliasing estroboscópico
      const visualFreq = 18 + (this.wingBeatHz - 150) * 0.12;
      this.wingPhase += dt * visualFreq * Math.PI * 2;
      const flapL = Math.sin(this.wingPhase) * (0.55 + this.leftDrive * 0.45);
      const flapR = Math.sin(this.wingPhase) * (0.55 + this.rightDrive * 0.45);
      this.leftWingPivot.rotation.z = 0.25 + flapL;
      this.rightWingPivot.rotation.z = -0.25 - flapR;
    } else {
      // Alas plegadas en reposo / alimentación
      this.leftWingPivot.rotation.z = THREE.MathUtils.lerp(this.leftWingPivot.rotation.z, 0.08, 0.2);
      this.rightWingPivot.rotation.z = THREE.MathUtils.lerp(this.rightWingPivot.rotation.z, -0.08, 0.2);
    }

    // Extensión dinámica de la probóscide (MN9)
    const targetScaleY = 0.25 + this.proboscisExt * 1.45;
    this.proboscisMesh.scale.y = THREE.MathUtils.lerp(
      this.proboscisMesh.scale.y,
      targetScaleY,
      0.25
    );

    // Pulso sutil del anillo en modo ESCAPE o FEED
    const pulse =
      this.currentAction === "ESCAPE" || this.currentAction === "FEED"
        ? 1 + Math.sin(performance.now() * 0.012) * 0.14
        : 1;
    this.auraRing.scale.setScalar(pulse);
  }
}
