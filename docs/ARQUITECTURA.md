# Notas de Arquitectura - NeuroFly XR

Documento técnico de apoyo para la memoria del Proyecto Intermodular (2º DAM).

## 1. Separación entre simulación y renderizado

El problema principal al llevar una simulación biológica a unas gafas autónomas como las Meta Quest 2 es mantener la tasa de refresco estable entre 72 y 90 FPS. Si el navegador del visor tiene que resolver grafos neuronales complejos al mismo tiempo que renderiza geometría 3D con luces y sombras en estéreo, aparecen caídas de frames que provocan mareo.

Por eso el proyecto separa responsabilidades en tres piezas:

1. **Frontend WebXR (`/frontend`):** solo se ocupa del renderizado 3D en Three.js, la entrada de los mandos VR y la interpolación visual entre estados.
2. **Backend de simulación (`/backend`):** ejecuta en Python el modelo neuronal a una frecuencia fija de 20 Hz (`dt = 50 ms`) y reparte el resultado por WebSockets a todos los clientes unidos al mismo PIN.
3. **Base de datos (`/database`):** almacena en MariaDB 11.4 el catálogo de circuitos, neuronas, sinapsis, sesiones creadas y el registro de cambios de comportamiento (`telemetry_events`).

## 2. Subcircuitos incluidos

En `database/init.sql` y `backend/app/engine/circuits_seed.py` hay cinco configuraciones seleccionables en caliente:

- `neurofly_integrated`: circuito completo con 22 neuronas y 28 sinapsis que junta visión, escape, dirección de vuelo y alimentación.
- `visual_optomotor`: fotorreceptores `R1-R6`, neuronas de movimiento `T4/T5`, células horizontales `HS`, brújula central `EPG -> PFL3` y neuronas descendentes de giro `DNa02_L/R`.
- `escape_looming`: detectores visuales de colisión `LC4` y `LPLC2` conectados a la fibra gigante `GF_DNp01` y al músculo de salto/escape `TTMn`.
- `flight_steering`: control fino de rumbo entre el complejo central, `DNa02` y las motoneuronas alares `b1_L` y `b1_R`.
- `feeding_proboscis`: receptores gustativos de sacarosa `GR5a`, interneurona de mando `Fdg` y motoneurona `MN9` encargada de extender la probóscide.

## 3. Protocolo de mensajes por WebSocket

Ruta de conexión: `/ws/{pin}?role=vr|controller|spectator`

### Del servidor al cliente

1. **`topology` (se envía al entrar a la sala o al cambiar de circuito):**
```json
{
  "type": "topology",
  "pin": "K7M4P9",
  "circuit_code": "neurofly_integrated",
  "name": "Conectoma Integrado NeuroFly",
  "nodes": [
    {
      "node_key": "GF_DNp01",
      "display_name": "Giant Fiber (DNp01)",
      "layer": "descending",
      "neurotransmitter": "ACh",
      "pos": [0.0, 0.1, 0.2]
    }
  ],
  "edges": [
    {
      "source": "LC4_L",
      "target": "GF_DNp01",
      "weight": 0.95,
      "neurotransmitter": "ACh"
    }
  ]
}
```

2. **`state_update` (se emite cada 50 ms mientras la sala no esté en pausa):**
```json
{
  "type": "state_update",
  "pin": "K7M4P9",
  "tick": 142,
  "circuit_code": "neurofly_integrated",
  "motor_action": "ESCAPE",
  "active_stimuli": ["looming_front"],
  "activations": {
    "LC4_L": 0.912,
    "GF_DNp01": 0.864,
    "TTMn": 0.811
  },
  "fly": {
    "x": 0.142,
    "y": 1.62,
    "z": -1.18,
    "yaw_deg": 48.5,
    "pitch_deg": 18.0,
    "speed": 1.45,
    "wing_beat_hz": 255.0,
    "proboscis_extension": 0.0
  },
  "connected_clients": {
    "vr": 1,
    "controller": 1,
    "spectator": 0
  }
}
```

### Del cliente al servidor

- **Lanzar un estímulo sensorial:**
  `{ "action": "apply_stimulus", "stimulus_code": "looming_front", "intensity": 1.0, "duration_ticks": 25 }`
- **Cambiar el subcircuito en vivo:**
  `{ "action": "switch_circuit", "circuit_code": "escape_looming" }`
- **Pausar / reanudar / reiniciar la simulación:**
  `{ "action": "pause" }`, `{ "action": "resume" }`, `{ "action": "reset" }`

## 4. Esquema relacional en MariaDB (`database/init.sql`)

- `circuits`: catálogo de subcircuitos disponibles.
- `neurons`: neuronas con su identificador de FlyWire, capa funcional (`sensory`, `interneuron`, `descending`, `motor`), neurotransmisor principal y coordenadas `(pos_x, pos_y, pos_z)` para dibujarlas en el HUD 3D.
- `synapses`: aristas dirigidas entre neuronas con peso sináptico con signo (positivo excitatorio, negativo inhibitorio) y recuento aproximado de sinapsis.
- `stimuli_presets`: estímulos preconfigurados y nodos diana sobre los que actúan.
- `sessions`: salas generadas por código PIN y recuento de dispositivos conectados.
- `telemetry_events`: histórico de transiciones motoras y posición de la mosca asociado a cada sesión.
