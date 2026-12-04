export type MotorAction = "CRUISE" | "TURN_LEFT" | "TURN_RIGHT" | "LAND" | "FEED" | "ESCAPE";
export type ClientRole = "vr" | "controller" | "spectator";
export type NeuronLayer = "sensory" | "interneuron" | "descending" | "motor";

export interface NeuronNode {
  node_key: string;
  display_name: string;
  cell_type: string;
  layer: NeuronLayer;
  hemisphere: string;
  neurotransmitter: string;
  pos: [number, number, number];
}

export interface SynapseEdge {
  source: string;
  target: string;
  weight: number;
  synapse_count: number;
  neurotransmitter: string;
}

export interface CircuitInfo {
  code: string;
  name: string;
  description: string;
  neuron_count: number;
  synapse_count: number;
}

export interface FlyKinematics {
  x: number;
  y: number;
  z: number;
  yaw_deg: number;
  pitch_deg: number;
  speed: number;
  wing_beat_hz: number;
  proboscis_extension: number;
}

export interface TopologyMessage {
  type: "topology";
  pin: string;
  role?: ClientRole;
  circuit_code: string;
  nodes: NeuronNode[];
  edges: SynapseEdge[];
}

export interface StateUpdateMessage {
  type: "state_update";
  pin: string;
  tick: number;
  circuit_code: string;
  motor_action: MotorAction;
  active_stimuli: string[];
  fly: FlyKinematics;
  activations: Record<string, number>;
  connected_clients: Record<string, number>;
}

export interface SessionStatusMessage {
  type: "session_status";
  pin: string;
  paused: boolean;
}

export interface ErrorMessage {
  type: "error";
  message: string;
}

export type ServerMessage =
  | TopologyMessage
  | StateUpdateMessage
  | SessionStatusMessage
  | ErrorMessage;

export interface SessionInfo {
  pin: string;
  circuit_code: string;
  status: string;
  connected_clients: Record<string, number>;
}

export interface TelemetryEvent {
  tick: number;
  motor_action: MotorAction;
  stimulus_code: string | null;
  fly_pos_x: number;
  fly_pos_y: number;
  fly_pos_z: number;
  fly_yaw_deg: number;
  recorded_at: string;
}
