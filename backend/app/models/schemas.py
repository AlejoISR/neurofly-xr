"""Modelos Pydantic para la API REST y los mensajes WebSocket en tiempo real."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

MotorAction = Literal["CRUISE", "TURN_LEFT", "TURN_RIGHT", "LAND", "FEED", "ESCAPE"]
ClientRole = Literal["vr", "controller", "spectator"]
NeuronLayer = Literal["sensory", "interneuron", "descending", "motor"]


class NeuronMeta(BaseModel):
    node_key: str
    display_name: str
    cell_type: str
    layer: NeuronLayer
    hemisphere: str
    neurotransmitter: str
    pos: List[float] = Field(..., description="[x, y, z] normalizados para el HUD 3D")


class SynapseMeta(BaseModel):
    source: str
    target: str
    weight: float
    synapse_count: int
    neurotransmitter: str


class CircuitInfo(BaseModel):
    code: str
    name: str
    description: str
    neuron_count: int
    synapse_count: int


class StimulusCommand(BaseModel):
    stimulus_code: str = Field(..., examples=["light_left", "looming_front", "food_sucrose"])
    intensity: float = Field(default=0.9, ge=0.0, le=1.0)
    duration_ms: int = Field(default=1500, ge=100, le=10000)


class FlyKinematics(BaseModel):
    x: float
    y: float
    z: float
    yaw_deg: float
    pitch_deg: float
    speed: float
    wing_beat_hz: float
    proboscis_extension: float


class SimulationSnapshot(BaseModel):
    type: Literal["state_update"] = "state_update"
    pin: str
    tick: int
    circuit_code: str
    motor_action: MotorAction
    active_stimuli: List[str]
    fly: FlyKinematics
    activations: Dict[str, float]
    connected_clients: Dict[str, int]


class CreateSessionRequest(BaseModel):
    circuit_code: str = "neurofly_integrated"


class SessionInfo(BaseModel):
    pin: str
    circuit_code: str
    status: str
    connected_clients: Dict[str, int]
