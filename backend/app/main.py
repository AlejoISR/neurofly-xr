"""
Servidor principal FastAPI de NeuroFly XR.

Expone:
- API REST para consultar circuitos, topologías, estímulos y crear salas por PIN.
- Endpoint WebSocket `/ws/{pin}?role=vr|controller|spectator` para emparejar el visor
  Meta Quest 2 con paneles de control/espectador y emitir telemetría en tiempo real.
"""

import inspect
from typing import Any, Dict, List
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.engine.circuits_seed import CIRCUIT_SUBSETS, STIMULI_PRESETS, get_circuit_definition
from app.models.schemas import (
    CircuitInfo,
    ClientRole,
    CreateSessionRequest,
    SessionInfo,
    StimulusCommand,
)
from app.services.db import db_repo
from app.services.session_manager import session_manager

_fastapi_extra: Dict[str, Any] = {}
if "telemetry" in inspect.signature(FastAPI.__init__).parameters:
    # Desactiva la telemetría OpenTelemetry experimental de FastAPI para evitar
    # incompatibilidades con versiones globales de opentelemetry-api en Windows.
    _fastapi_extra["telemetry"] = {"tracing": False, "metrics": False, "logs": False}

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Backend de simulación neuronal y WebSockets para NeuroFly XR (Meta Quest 2 / WebXR).",
    **_fastapi_extra,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Sistema"])
def health_check() -> dict:
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "tick_hz": settings.sim_tick_hz,
        "active_sessions": len(session_manager.rooms),
        "database_mode": "mariadb" if db_repo.check_connection() else "in_memory_fallback",
    }


@app.get("/api/circuits", response_model=List[CircuitInfo], tags=["Circuitos"])
def list_circuits() -> List[CircuitInfo]:
    result: List[CircuitInfo] = []
    for code in CIRCUIT_SUBSETS:
        c = get_circuit_definition(code)
        result.append(
            CircuitInfo(
                code=c["code"],
                name=c["name"],
                description=c["description"],
                neuron_count=len(c["neurons"]),
                synapse_count=len(c["synapses"]),
            )
        )
    return result


@app.get("/api/circuits/{circuit_code}/topology", tags=["Circuitos"])
def get_circuit_topology(circuit_code: str) -> dict:
    try:
        c = get_circuit_definition(circuit_code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "circuit_code": c["code"],
        "name": c["name"],
        "nodes": c["neurons"],
        "edges": c["synapses"],
    }


@app.get("/api/stimuli", tags=["Estímulos"])
def list_stimuli() -> dict:
    return {"stimuli": STIMULI_PRESETS}


@app.post("/api/sessions", response_model=SessionInfo, tags=["Sesiones"])
def create_session(payload: CreateSessionRequest) -> SessionInfo:
    try:
        room = session_manager.create_room(circuit_code=payload.circuit_code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return SessionInfo(
        pin=room.pin,
        circuit_code=room.simulator.circuit_code,
        status="active",
        connected_clients=room.client_counts(),
    )


@app.get("/api/sessions", response_model=List[SessionInfo], tags=["Sesiones"])
def list_sessions() -> List[SessionInfo]:
    return session_manager.list_rooms()


@app.get("/api/sessions/{pin}/telemetry", tags=["Sesiones"])
def get_session_telemetry(pin: str, limit: int = Query(default=25, ge=1, le=100)) -> dict:
    room = session_manager.get_room(pin)
    if room is None:
        raise HTTPException(status_code=404, detail=f"Sesión '{pin}' no encontrada.")
    return {
        "pin": room.pin,
        "events": db_repo.get_recent_telemetry(pin=room.pin, limit=limit),
    }


@app.post("/api/sessions/{pin}/stimulus", tags=["Sesiones"])
def trigger_stimulus_http(pin: str, cmd: StimulusCommand) -> dict:
    room = session_manager.get_room(pin)
    if room is None:
        raise HTTPException(status_code=404, detail=f"Sesión '{pin}' no encontrada.")
    try:
        room.simulator.apply_stimulus(
            stimulus_code=cmd.stimulus_code,
            intensity=cmd.intensity,
            duration_ms=cmd.duration_ms,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "triggered", "pin": room.pin, "stimulus_code": cmd.stimulus_code}


@app.websocket("/ws/{pin}")
async def websocket_session(
    websocket: WebSocket,
    pin: str,
    role: ClientRole = Query(default="spectator"),
) -> None:
    """
    Canal WebSocket bidireccional emparejado por código PIN.

    Mensajes aceptados desde cliente (VR o Control):
    - {"type": "trigger_stimulus", "stimulus_code": "looming_front", "intensity": 1.0, "duration_ms": 1200}
    - {"type": "switch_circuit", "circuit_code": "escape_looming"}
    - {"type": "pause", "paused": true}
    - {"type": "reset"}
    """
    try:
        room = await session_manager.connect(pin=pin, websocket=websocket, role=role)
    except KeyError:
        await websocket.close(code=4404, reason="PIN de sesión no encontrado")
        return

    try:
        while True:
            msg = await websocket.receive_json()
            msg_type = msg.get("type")

            if msg_type == "trigger_stimulus":
                try:
                    room.simulator.apply_stimulus(
                        stimulus_code=msg["stimulus_code"],
                        intensity=msg.get("intensity"),
                        duration_ms=msg.get("duration_ms"),
                    )
                except (KeyError, ValueError) as exc:
                    await websocket.send_json({"type": "error", "message": str(exc)})

            elif msg_type == "switch_circuit":
                try:
                    room.simulator.load_circuit(msg["circuit_code"])
                    await session_manager.broadcast_json(
                        room,
                        {"type": "topology", "pin": room.pin, **room.simulator.get_topology()},
                    )
                except (KeyError, ValueError) as exc:
                    await websocket.send_json({"type": "error", "message": str(exc)})

            elif msg_type == "pause":
                room.paused = bool(msg.get("paused", not room.paused))
                await session_manager.broadcast_json(
                    room,
                    {"type": "session_status", "pin": room.pin, "paused": room.paused},
                )

            elif msg_type == "reset":
                room.simulator.reset()

            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Tipo de mensaje no soportado: {msg_type}",
                })

    except WebSocketDisconnect:
        session_manager.disconnect(pin, websocket)
