"""
Definición en memoria de subcircuitos funcionales reales de Drosophila melanogaster
(espejo exacto de database/init.sql para permitir ejecución inmediata sin depender de BD).
"""

from typing import Any, Dict, List

INTEGRATED_NEURONS: List[Dict[str, Any]] = [
    # Capa sensorial
    {"node_key": "R1_R6_L", "display_name": "Fotorreceptores Izq. (R1-R6)", "cell_type": "R1-R6", "layer": "sensory", "hemisphere": "left", "neurotransmitter": "ACh", "baseline": 0.08, "decay": 0.35, "threshold": 0.20, "pos": [-0.85, 0.40, 0.50]},
    {"node_key": "R1_R6_R", "display_name": "Fotorreceptores Der. (R1-R6)", "cell_type": "R1-R6", "layer": "sensory", "hemisphere": "right", "neurotransmitter": "ACh", "baseline": 0.08, "decay": 0.35, "threshold": 0.20, "pos": [0.85, 0.40, 0.50]},
    {"node_key": "LC4_L", "display_name": "Detector Looming Izq. (LC4)", "cell_type": "LC4", "layer": "sensory", "hemisphere": "left", "neurotransmitter": "ACh", "baseline": 0.02, "decay": 0.40, "threshold": 0.25, "pos": [-0.75, 0.60, 0.20]},
    {"node_key": "LC4_R", "display_name": "Detector Looming Der. (LC4)", "cell_type": "LC4", "layer": "sensory", "hemisphere": "right", "neurotransmitter": "ACh", "baseline": 0.02, "decay": 0.40, "threshold": 0.25, "pos": [0.75, 0.60, 0.20]},
    {"node_key": "LPLC2", "display_name": "Detector Expansión Radial (LPLC2)", "cell_type": "LPLC2", "layer": "sensory", "hemisphere": "bilateral", "neurotransmitter": "ACh", "baseline": 0.02, "decay": 0.40, "threshold": 0.25, "pos": [0.00, 0.75, 0.30]},
    {"node_key": "GR5a", "display_name": "Receptor Gustativo Sacarosa (GR5a)", "cell_type": "GR5a", "layer": "sensory", "hemisphere": "bilateral", "neurotransmitter": "ACh", "baseline": 0.02, "decay": 0.25, "threshold": 0.20, "pos": [0.00, -0.70, 0.60]},
    # Interneuronas
    {"node_key": "T4_T5_L", "display_name": "Detector Movimiento Izq. (T4/T5)", "cell_type": "T4/T5", "layer": "interneuron", "hemisphere": "left", "neurotransmitter": "ACh", "baseline": 0.05, "decay": 0.30, "threshold": 0.20, "pos": [-0.60, 0.25, 0.20]},
    {"node_key": "T4_T5_R", "display_name": "Detector Movimiento Der. (T4/T5)", "cell_type": "T4/T5", "layer": "interneuron", "hemisphere": "right", "neurotransmitter": "ACh", "baseline": 0.05, "decay": 0.30, "threshold": 0.20, "pos": [0.60, 0.25, 0.20]},
    {"node_key": "HS_L", "display_name": "Célula Horizontal Izq. (HS)", "cell_type": "HS", "layer": "interneuron", "hemisphere": "left", "neurotransmitter": "ACh", "baseline": 0.05, "decay": 0.28, "threshold": 0.22, "pos": [-0.45, 0.15, 0.00]},
    {"node_key": "HS_R", "display_name": "Célula Horizontal Der. (HS)", "cell_type": "HS", "layer": "interneuron", "hemisphere": "right", "neurotransmitter": "ACh", "baseline": 0.05, "decay": 0.28, "threshold": 0.22, "pos": [0.45, 0.15, 0.00]},
    {"node_key": "PFL3_L", "display_name": "Interneurona Brújula Izq. (PFL3)", "cell_type": "PFL3", "layer": "interneuron", "hemisphere": "left", "neurotransmitter": "ACh", "baseline": 0.06, "decay": 0.25, "threshold": 0.22, "pos": [-0.30, 0.30, -0.15]},
    {"node_key": "PFL3_R", "display_name": "Interneurona Brújula Der. (PFL3)", "cell_type": "PFL3", "layer": "interneuron", "hemisphere": "right", "neurotransmitter": "ACh", "baseline": 0.06, "decay": 0.25, "threshold": 0.22, "pos": [0.30, 0.30, -0.15]},
    {"node_key": "Fdg", "display_name": "Interneurona Alimentación (Fdg)", "cell_type": "Fdg", "layer": "interneuron", "hemisphere": "bilateral", "neurotransmitter": "ACh", "baseline": 0.02, "decay": 0.22, "threshold": 0.22, "pos": [0.00, -0.40, 0.20]},
    {"node_key": "GABA_INH", "display_name": "Inhibidora Motora de Alimentación", "cell_type": "SEZ-GABA", "layer": "interneuron", "hemisphere": "bilateral", "neurotransmitter": "GABA", "baseline": 0.01, "decay": 0.30, "threshold": 0.25, "pos": [0.00, -0.25, -0.10]},
    # Descendentes
    {"node_key": "GF_DNp01", "display_name": "Fibra Gigante Huida (GF/DNp01)", "cell_type": "DNp01", "layer": "descending", "hemisphere": "bilateral", "neurotransmitter": "ACh", "baseline": 0.01, "decay": 0.45, "threshold": 0.45, "pos": [0.00, 0.45, -0.45]},
    {"node_key": "DNa02_L", "display_name": "Descendente Giro Izq. (DNa02)", "cell_type": "DNa02", "layer": "descending", "hemisphere": "left", "neurotransmitter": "ACh", "baseline": 0.08, "decay": 0.30, "threshold": 0.25, "pos": [-0.35, -0.05, -0.45]},
    {"node_key": "DNa02_R", "display_name": "Descendente Giro Der. (DNa02)", "cell_type": "DNa02", "layer": "descending", "hemisphere": "right", "neurotransmitter": "ACh", "baseline": 0.08, "decay": 0.30, "threshold": 0.25, "pos": [0.35, -0.05, -0.45]},
    {"node_key": "DNp09", "display_name": "Descendente Aterrizaje (DNp09)", "cell_type": "DNp09", "layer": "descending", "hemisphere": "bilateral", "neurotransmitter": "ACh", "baseline": 0.02, "decay": 0.25, "threshold": 0.30, "pos": [0.00, -0.45, -0.40]},
    # Motoras
    {"node_key": "TTMn", "display_name": "Motoneurona Salto/Huida (TTMn)", "cell_type": "TTMn", "layer": "motor", "hemisphere": "bilateral", "neurotransmitter": "Glut", "baseline": 0.01, "decay": 0.45, "threshold": 0.40, "pos": [0.00, 0.20, -0.85]},
    {"node_key": "b1_L", "display_name": "Músculo Dirección Ala Izq. (b1)", "cell_type": "b1-MN", "layer": "motor", "hemisphere": "left", "neurotransmitter": "Glut", "baseline": 0.10, "decay": 0.30, "threshold": 0.22, "pos": [-0.40, -0.15, -0.85]},
    {"node_key": "b1_R", "display_name": "Músculo Dirección Ala Der. (b1)", "cell_type": "b1-MN", "layer": "motor", "hemisphere": "right", "neurotransmitter": "Glut", "baseline": 0.10, "decay": 0.30, "threshold": 0.22, "pos": [0.40, -0.15, -0.85]},
    {"node_key": "MN9", "display_name": "Motoneurona Probóscide (MN9)", "cell_type": "MN9", "layer": "motor", "hemisphere": "bilateral", "neurotransmitter": "Glut", "baseline": 0.01, "decay": 0.22, "threshold": 0.30, "pos": [0.00, -0.70, -0.80]},
]

INTEGRATED_SYNAPSES: List[Dict[str, Any]] = [
    {"source": "R1_R6_L", "target": "T4_T5_L", "weight": 0.85, "synapse_count": 42, "neurotransmitter": "ACh"},
    {"source": "R1_R6_R", "target": "T4_T5_R", "weight": 0.85, "synapse_count": 42, "neurotransmitter": "ACh"},
    {"source": "T4_T5_L", "target": "HS_L", "weight": 0.80, "synapse_count": 36, "neurotransmitter": "ACh"},
    {"source": "T4_T5_R", "target": "HS_R", "weight": 0.80, "synapse_count": 36, "neurotransmitter": "ACh"},
    {"source": "HS_L", "target": "PFL3_L", "weight": 0.65, "synapse_count": 24, "neurotransmitter": "ACh"},
    {"source": "HS_R", "target": "PFL3_R", "weight": 0.65, "synapse_count": 24, "neurotransmitter": "ACh"},
    {"source": "HS_L", "target": "DNa02_L", "weight": 0.70, "synapse_count": 28, "neurotransmitter": "ACh"},
    {"source": "HS_R", "target": "DNa02_R", "weight": 0.70, "synapse_count": 28, "neurotransmitter": "ACh"},
    {"source": "PFL3_L", "target": "DNa02_L", "weight": 0.75, "synapse_count": 32, "neurotransmitter": "ACh"},
    {"source": "PFL3_R", "target": "DNa02_R", "weight": 0.75, "synapse_count": 32, "neurotransmitter": "ACh"},
    {"source": "PFL3_L", "target": "DNa02_R", "weight": -0.40, "synapse_count": 14, "neurotransmitter": "GABA"},
    {"source": "PFL3_R", "target": "DNa02_L", "weight": -0.40, "synapse_count": 14, "neurotransmitter": "GABA"},
    {"source": "DNa02_L", "target": "b1_L", "weight": 0.90, "synapse_count": 50, "neurotransmitter": "ACh"},
    {"source": "DNa02_R", "target": "b1_R", "weight": 0.90, "synapse_count": 50, "neurotransmitter": "ACh"},
    {"source": "LC4_L", "target": "GF_DNp01", "weight": 0.80, "synapse_count": 64, "neurotransmitter": "ACh"},
    {"source": "LC4_R", "target": "GF_DNp01", "weight": 0.80, "synapse_count": 64, "neurotransmitter": "ACh"},
    {"source": "LPLC2", "target": "GF_DNp01", "weight": 0.90, "synapse_count": 72, "neurotransmitter": "ACh"},
    {"source": "LC4_L", "target": "DNa02_R", "weight": 0.65, "synapse_count": 22, "neurotransmitter": "ACh"},
    {"source": "LC4_R", "target": "DNa02_L", "weight": 0.65, "synapse_count": 22, "neurotransmitter": "ACh"},
    {"source": "GF_DNp01", "target": "TTMn", "weight": 1.00, "synapse_count": 110, "neurotransmitter": "ACh"},
    {"source": "GF_DNp01", "target": "Fdg", "weight": -0.85, "synapse_count": 20, "neurotransmitter": "GABA"},
    {"source": "GF_DNp01", "target": "MN9", "weight": -0.90, "synapse_count": 25, "neurotransmitter": "GABA"},
    {"source": "GR5a", "target": "Fdg", "weight": 0.95, "synapse_count": 55, "neurotransmitter": "ACh"},
    {"source": "Fdg", "target": "DNp09", "weight": 0.80, "synapse_count": 30, "neurotransmitter": "ACh"},
    {"source": "Fdg", "target": "MN9", "weight": 0.92, "synapse_count": 48, "neurotransmitter": "ACh"},
    {"source": "Fdg", "target": "GABA_INH", "weight": 0.75, "synapse_count": 26, "neurotransmitter": "ACh"},
    {"source": "GABA_INH", "target": "DNa02_L", "weight": -0.55, "synapse_count": 18, "neurotransmitter": "GABA"},
    {"source": "GABA_INH", "target": "DNa02_R", "weight": -0.55, "synapse_count": 18, "neurotransmitter": "GABA"},
]

CIRCUIT_SUBSETS: Dict[str, Dict[str, Any]] = {
    "neurofly_integrated": {
        "name": "Cerebro Integrado NeuroFly (Multi-comportamiento)",
        "description": "Subcircuito unificado: vía visual, evasión looming, giro DNa02 y alimentación MN9.",
        "nodes": None,  # Todos los nodos
    },
    "visual_optomotor": {
        "name": "Vía Visual y Respuesta Optomotora",
        "description": "Flujo óptico y giro diferencial: R1-R6 -> T4/T5 -> HS -> DNa02 -> b1.",
        "nodes": {"R1_R6_L", "R1_R6_R", "T4_T5_L", "T4_T5_R", "HS_L", "HS_R", "DNa02_L", "DNa02_R", "b1_L", "b1_R"},
    },
    "escape_looming": {
        "name": "Circuito de Evasión (Looming)",
        "description": "Detección de aproximación rápida: LC4 / LPLC2 -> GF/DNp01 -> TTMn.",
        "nodes": {"LC4_L", "LC4_R", "LPLC2", "GF_DNp01", "DNa02_L", "DNa02_R", "TTMn", "b1_L", "b1_R"},
    },
    "flight_steering": {
        "name": "Control de Giro en Vuelo (DNa02)",
        "description": "Integración direccional e inhibición cruzada: HS -> PFL3 -> DNa02 -> b1.",
        "nodes": {"R1_R6_L", "R1_R6_R", "HS_L", "HS_R", "PFL3_L", "PFL3_R", "DNa02_L", "DNa02_R", "b1_L", "b1_R"},
    },
    "feeding_proboscis": {
        "name": "Circuito de Alimentación (PER)",
        "description": "Detección de sacarosa, aterrizaje y extensión de probóscide: GR5a -> Fdg -> DNp09 + MN9.",
        "nodes": {"GR5a", "Fdg", "GABA_INH", "DNp09", "MN9", "DNa02_L", "DNa02_R"},
    },
}

STIMULI_PRESETS: Dict[str, Dict[str, Any]] = {
    "light_left": {
        "name": "Luz / Flujo Óptico Izquierda",
        "stimulus_type": "visual",
        "default_intensity": 0.90,
        "default_duration_ms": 1800,
        "target_nodes": ["R1_R6_L"],
    },
    "light_right": {
        "name": "Luz / Flujo Óptico Derecha",
        "stimulus_type": "visual",
        "default_intensity": 0.90,
        "default_duration_ms": 1800,
        "target_nodes": ["R1_R6_R"],
    },
    "looming_front": {
        "name": "Obstáculo / Depredador Frontal (Looming)",
        "stimulus_type": "looming",
        "default_intensity": 1.00,
        "default_duration_ms": 1200,
        "target_nodes": ["LC4_L", "LC4_R", "LPLC2"],
    },
    "looming_left": {
        "name": "Amenaza Lateral Izquierda",
        "stimulus_type": "looming",
        "default_intensity": 0.95,
        "default_duration_ms": 1200,
        "target_nodes": ["LC4_L", "LPLC2"],
    },
    "food_sucrose": {
        "name": "Fuente de Alimento (Sacarosa)",
        "stimulus_type": "gustatory",
        "default_intensity": 0.95,
        "default_duration_ms": 2500,
        "target_nodes": ["GR5a"],
    },
}


def get_circuit_definition(circuit_code: str) -> Dict[str, Any]:
    """Devuelve nodos y sinapsis filtrados para el subcircuito solicitado."""
    subset = CIRCUIT_SUBSETS.get(circuit_code)
    if subset is None:
        raise ValueError(f"Circuito desconocido: {circuit_code}")

    allowed = subset["nodes"]
    if allowed is None:
        neurons = list(INTEGRATED_NEURONS)
        synapses = list(INTEGRATED_SYNAPSES)
    else:
        neurons = [n for n in INTEGRATED_NEURONS if n["node_key"] in allowed]
        synapses = [
            s for s in INTEGRATED_SYNAPSES
            if s["source"] in allowed and s["target"] in allowed
        ]

    return {
        "code": circuit_code,
        "name": subset["name"],
        "description": subset["description"],
        "neurons": neurons,
        "synapses": synapses,
    }
