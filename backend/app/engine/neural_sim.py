"""
Motor de simulación neuronal y cinemática 3D para NeuroFly XR.

Implementa un modelo ligero y explicable de propagación de activación (rate-coded
leaky integrate-and-fire) sobre grafos dirigidos con NetworkX y cálculo matricial
en NumPy. Las decisiones motoras de la mosca emergen directamente de la actividad
de sus neuronas descendentes y motoras (sin animaciones pregrabadas).
"""

from dataclasses import dataclass
import math
from typing import Dict, List, Optional
import networkx as nx
import numpy as np

from app.engine.circuits_seed import STIMULI_PRESETS, get_circuit_definition
from app.models.schemas import FlyKinematics, MotorAction


@dataclass
class ActiveStimulus:
    code: str
    target_nodes: List[str]
    intensity: float
    remaining_ticks: int


class NeuralFlySimulator:
    """Simula un subcircuito de Drosophila y actualiza la cinemática 3D de la mosca."""

    def __init__(self, circuit_code: str = "neurofly_integrated", tick_hz: int = 20) -> None:
        self.tick_hz = max(1, tick_hz)
        self.dt = 1.0 / self.tick_hz
        self.tick = 0
        self.rng = np.random.default_rng()

        self.circuit_code = circuit_code
        self.graph = nx.DiGraph()
        self.node_keys: List[str] = []
        self.node_index: Dict[str, int] = {}

        # Vectores NumPy para propagación eficiente
        self.activations = np.zeros(0, dtype=np.float32)
        self.baselines = np.zeros(0, dtype=np.float32)
        self.decays = np.zeros(0, dtype=np.float32)
        self.thresholds = np.zeros(0, dtype=np.float32)
        self.weights = np.zeros((0, 0), dtype=np.float32)

        self.active_stimuli: List[ActiveStimulus] = []
        self.motor_action: MotorAction = "CRUISE"

        # Estado cinemático 3D de la mosca en la arena virtual (metros)
        self.x = 0.0
        self.y = 1.35
        self.z = -1.5
        self.yaw_deg = 0.0
        self.pitch_deg = 0.0
        self.speed = 0.55
        self.wing_beat_hz = 210.0
        self.proboscis_extension = 0.0

        # Límites de la arena WebXR (metros)
        self.arena_radius = 2.6
        self.min_y = 0.25
        self.max_y = 2.35

        self.load_circuit(circuit_code)

    def load_circuit(self, circuit_code: str) -> None:
        """Carga un subcircuito en NetworkX y compila sus matrices NumPy."""
        circuit = get_circuit_definition(circuit_code)
        self.circuit_code = circuit_code
        self.graph = nx.DiGraph()

        neurons = circuit["neurons"]
        synapses = circuit["synapses"]

        for n in neurons:
            self.graph.add_node(n["node_key"], **n)

        for s in synapses:
            self.graph.add_edge(
                s["source"],
                s["target"],
                weight=float(s["weight"]),
                synapse_count=int(s["synapse_count"]),
                neurotransmitter=s["neurotransmitter"],
            )

        self.node_keys = [n["node_key"] for n in neurons]
        self.node_index = {key: idx for idx, key in enumerate(self.node_keys)}
        count = len(self.node_keys)

        self.baselines = np.array([n["baseline"] for n in neurons], dtype=np.float32)
        self.decays = np.array([n["decay"] for n in neurons], dtype=np.float32)
        self.thresholds = np.array([n["threshold"] for n in neurons], dtype=np.float32)
        self.activations = self.baselines.copy()

        self.weights = np.zeros((count, count), dtype=np.float32)
        for s in synapses:
            src_i = self.node_index[s["source"]]
            dst_i = self.node_index[s["target"]]
            self.weights[src_i, dst_i] = float(s["weight"])

        self.active_stimuli.clear()

    def reset(self) -> None:
        """Reinicia la posición de la mosca y devuelve las neuronas a su nivel basal."""
        self.activations = self.baselines.copy()
        self.active_stimuli.clear()
        self.motor_action = "CRUISE"
        self.x, self.y, self.z = 0.0, 1.35, -1.5
        self.yaw_deg = 0.0
        self.pitch_deg = 0.0
        self.speed = 0.55
        self.wing_beat_hz = 210.0
        self.proboscis_extension = 0.0

    def apply_stimulus(
        self,
        stimulus_code: str,
        intensity: Optional[float] = None,
        duration_ms: Optional[int] = None,
    ) -> None:
        """Inyecta un estímulo externo predefinido sobre sus neuronas sensoriales diana."""
        preset = STIMULI_PRESETS.get(stimulus_code)
        if preset is None:
            raise ValueError(f"Estímulo desconocido: {stimulus_code}")

        eff_intensity = float(intensity if intensity is not None else preset["default_intensity"])
        eff_duration_ms = int(duration_ms if duration_ms is not None else preset["default_duration_ms"])
        ticks = max(1, int(round((eff_duration_ms / 1000.0) * self.tick_hz)))

        self.active_stimuli.append(
            ActiveStimulus(
                code=stimulus_code,
                target_nodes=list(preset["target_nodes"]),
                intensity=float(np.clip(eff_intensity, 0.0, 1.0)),
                remaining_ticks=ticks,
            )
        )

    def _collect_external_inputs(self) -> np.ndarray:
        """Construye el vector de entrada sensorial externa + feedback de paredes de la arena."""
        ext = np.zeros(len(self.node_keys), dtype=np.float32)

        still_active: List[ActiveStimulus] = []
        for stim in self.active_stimuli:
            for node_key in stim.target_nodes:
                idx = self.node_index.get(node_key)
                if idx is not None:
                    ext[idx] = max(ext[idx], stim.intensity * 0.75)
            stim.remaining_ticks -= 1
            if stim.remaining_ticks > 0:
                still_active.append(stim)
        self.active_stimuli = still_active

        # Feedback sensorial autónomo: si la mosca se acerca al borde de la arena,
        # estimula suavemente su lado visual correspondiente para girar hacia el centro.
        dist_center = math.hypot(self.x, self.z)
        if dist_center > self.arena_radius * 0.82:
            angle_to_center = math.degrees(math.atan2(-self.x, -self.z))
            delta = (angle_to_center - self.yaw_deg + 180.0) % 360.0 - 180.0
            sensor_key = "R1_R6_L" if delta > 0 else "R1_R6_R"
            idx = self.node_index.get(sensor_key)
            if idx is not None:
                ext[idx] = max(ext[idx], 0.55)

        return ext

    def _get_act(self, node_key: str) -> float:
        idx = self.node_index.get(node_key)
        if idx is None:
            return 0.0
        return float(self.activations[idx])

    def _decode_motor_action(self) -> MotorAction:
        """Decodifica la acción motora emergente leyendo neuronas descendentes/motoras."""
        ttmn = self._get_act("TTMn")
        gf = self._get_act("GF_DNp01")
        mn9 = self._get_act("MN9")
        dnp09 = self._get_act("DNp09")
        b1_l = self._get_act("b1_L") or self._get_act("DNa02_L")
        b1_r = self._get_act("b1_R") or self._get_act("DNa02_R")

        if ttmn >= 0.42 or gf >= 0.55:
            return "ESCAPE"
        if mn9 >= 0.40:
            return "FEED"
        if dnp09 >= 0.36:
            return "LAND"

        steer_diff = b1_l - b1_r
        if steer_diff > 0.12:
            return "TURN_LEFT"
        if steer_diff < -0.12:
            return "TURN_RIGHT"
        return "CRUISE"

    def _update_kinematics(self) -> None:
        """Actualiza posición, orientación y parámetros biomecánicos según la salida neuronal."""
        b1_l = self._get_act("b1_L") or self._get_act("DNa02_L")
        b1_r = self._get_act("b1_R") or self._get_act("DNa02_R")
        mn9 = self._get_act("MN9")
        steer_diff = b1_l - b1_r

        if self.motor_action == "ESCAPE":
            self.speed = 1.85
            self.wing_beat_hz = 260.0
            self.proboscis_extension = 0.0
            self.yaw_deg = (self.yaw_deg + (160.0 if steer_diff >= 0 else -160.0) * self.dt) % 360.0
            self.pitch_deg = 22.0
            self.y = min(self.max_y, self.y + 0.75 * self.dt)
        elif self.motor_action == "FEED":
            self.speed = 0.05
            self.wing_beat_hz = 0.0
            self.proboscis_extension = round(min(1.0, mn9 * 1.15), 3)
            self.pitch_deg = -12.0
            self.y = max(self.min_y, self.y - 0.85 * self.dt)
        elif self.motor_action == "LAND":
            self.speed = 0.25
            self.wing_beat_hz = 160.0
            self.proboscis_extension = round(mn9 * 0.5, 3)
            self.pitch_deg = -18.0
            self.y = max(self.min_y, self.y - 0.65 * self.dt)
        elif self.motor_action in ("TURN_LEFT", "TURN_RIGHT"):
            self.speed = 0.65
            self.wing_beat_hz = 225.0
            self.proboscis_extension = 0.0
            yaw_rate = np.clip(steer_diff * 220.0, -150.0, 150.0)
            self.yaw_deg = (self.yaw_deg + float(yaw_rate) * self.dt) % 360.0
            self.pitch_deg = 4.0
            # Recupera altura de crucero suavemente
            self.y += (1.35 - self.y) * 1.2 * self.dt
        else:  # CRUISE
            self.speed = 0.58
            self.wing_beat_hz = 210.0
            self.proboscis_extension = 0.0
            self.yaw_deg = (self.yaw_deg + float(self.rng.normal(0.0, 12.0)) * self.dt) % 360.0
            self.pitch_deg = 0.0
            self.y += (1.35 - self.y) * 1.0 * self.dt

        rad = math.radians(self.yaw_deg)
        self.x += math.sin(rad) * self.speed * self.dt
        self.z += math.cos(rad) * self.speed * self.dt

        # Clamping suave para no salir nunca del volumen visible
        dist = math.hypot(self.x, self.z)
        if dist > self.arena_radius:
            scale = self.arena_radius / dist
            self.x *= scale
            self.z *= scale
        self.y = float(np.clip(self.y, self.min_y, self.max_y))

    def step(self) -> Dict[str, object]:
        """Ejecuta un paso de simulación neuronal + actualización motora."""
        self.tick += 1

        ext_inputs = self._collect_external_inputs()
        # Solo las neuronas por encima de su umbral transmiten señal sináptica
        firing = np.maximum(0.0, self.activations - self.thresholds)
        synaptic_drive = self.weights.T @ firing
        noise = self.rng.normal(0.0, 0.012, size=len(self.node_keys)).astype(np.float32)

        # Integración con fuga (leaky rate model)
        gain = 0.95
        next_act = (
            (1.0 - self.decays) * self.activations
            + self.decays * self.baselines
            + gain * synaptic_drive
            + ext_inputs
            + noise
        )
        self.activations = np.clip(next_act, 0.0, 1.0)

        self.motor_action = self._decode_motor_action()
        self._update_kinematics()

        return {
            "tick": self.tick,
            "circuit_code": self.circuit_code,
            "motor_action": self.motor_action,
            "active_stimuli": sorted({s.code for s in self.active_stimuli}),
            "fly": FlyKinematics(
                x=round(self.x, 4),
                y=round(self.y, 4),
                z=round(self.z, 4),
                yaw_deg=round(self.yaw_deg, 2),
                pitch_deg=round(self.pitch_deg, 2),
                speed=round(self.speed, 3),
                wing_beat_hz=round(self.wing_beat_hz, 1),
                proboscis_extension=round(self.proboscis_extension, 3),
            ),
            "activations": {
                key: round(float(self.activations[i]), 3)
                for i, key in enumerate(self.node_keys)
            },
        }

    def get_topology(self) -> Dict[str, object]:
        """Devuelve metadatos de nodos (con coordenadas 3D) y sinapsis para el HUD WebXR."""
        nodes = [
            {
                "node_key": key,
                "display_name": data["display_name"],
                "cell_type": data["cell_type"],
                "layer": data["layer"],
                "hemisphere": data["hemisphere"],
                "neurotransmitter": data["neurotransmitter"],
                "pos": data["pos"],
            }
            for key, data in self.graph.nodes(data=True)
        ]
        edges = [
            {
                "source": u,
                "target": v,
                "weight": data["weight"],
                "synapse_count": data["synapse_count"],
                "neurotransmitter": data["neurotransmitter"],
            }
            for u, v, data in self.graph.edges(data=True)
        ]
        return {
            "circuit_code": self.circuit_code,
            "nodes": nodes,
            "edges": edges,
        }
