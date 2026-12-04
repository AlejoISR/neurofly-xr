"""
Gestor de sesiones emparejadas por PIN (inspirado en CyberFly).

Cada sala tiene un código PIN único de 6 caracteres, una instancia propia de
NeuralFlySimulator y un bucle asíncrono que emite el estado cerebral y motor
en tiempo real a todos los clientes conectados (visor Meta Quest 2, control y
espectadores).
"""

import asyncio
from dataclasses import dataclass, field
import secrets
from typing import Dict, List, Optional
from fastapi import WebSocket

from app.config import settings
from app.engine.neural_sim import NeuralFlySimulator
from app.models.schemas import ClientRole, SessionInfo
from app.services.db import db_repo

# Alfabeto sin caracteres ambiguos (O/0, I/1) para dictar o teclear en VR cómodamente
PIN_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


@dataclass
class ClientConnection:
    websocket: WebSocket
    role: ClientRole


@dataclass
class SimulationRoom:
    pin: str
    simulator: NeuralFlySimulator
    clients: List[ClientConnection] = field(default_factory=list)
    task: Optional[asyncio.Task] = None
    paused: bool = False
    last_motor_action: str = "CRUISE"

    def client_counts(self) -> Dict[str, int]:
        counts = {"vr": 0, "controller": 0, "spectator": 0}
        for c in self.clients:
            counts[c.role] = counts.get(c.role, 0) + 1
        return counts


class SessionManager:
    """Administra el ciclo de vida de las salas PIN y la difusión WebSocket."""

    def __init__(self) -> None:
        self.rooms: Dict[str, SimulationRoom] = {}

    def _generate_pin(self) -> str:
        for _ in range(50):
            pin = "".join(secrets.choice(PIN_ALPHABET) for _ in range(6))
            if pin not in self.rooms:
                return pin
        raise RuntimeError("No se pudo generar un PIN único.")

    def create_room(self, circuit_code: str = "neurofly_integrated") -> SimulationRoom:
        pin = self._generate_pin()
        sim = NeuralFlySimulator(circuit_code=circuit_code, tick_hz=settings.sim_tick_hz)
        room = SimulationRoom(pin=pin, simulator=sim)
        self.rooms[pin] = room
        db_repo.register_session(pin=pin, circuit_code=circuit_code)
        return room

    def get_room(self, pin: str) -> Optional[SimulationRoom]:
        return self.rooms.get(pin.upper())

    def list_rooms(self) -> List[SessionInfo]:
        return [
            SessionInfo(
                pin=room.pin,
                circuit_code=room.simulator.circuit_code,
                status="paused" if room.paused else "active",
                connected_clients=room.client_counts(),
            )
            for room in self.rooms.values()
        ]

    async def connect(self, pin: str, websocket: WebSocket, role: ClientRole) -> SimulationRoom:
        room = self.get_room(pin)
        if room is None:
            raise KeyError(f"Sesión con PIN '{pin}' no encontrada.")

        await websocket.accept()
        room.clients.append(ClientConnection(websocket=websocket, role=role))
        counts = room.client_counts()
        db_repo.update_session_clients(room.pin, counts["vr"], counts["controller"])

        # Enviamos la topología inicial para que el HUD 3D construya nodos y sinapsis
        await websocket.send_json({
            "type": "topology",
            "pin": room.pin,
            "role": role,
            **room.simulator.get_topology(),
        })

        # Arrancamos el bucle de simulación si es el primer cliente conectado
        if room.task is None or room.task.done():
            room.task = asyncio.create_task(self._run_room_loop(room))

        return room

    def disconnect(self, pin: str, websocket: WebSocket) -> None:
        room = self.get_room(pin)
        if room is None:
            return
        room.clients = [c for c in room.clients if c.websocket is not websocket]
        counts = room.client_counts()
        db_repo.update_session_clients(room.pin, counts["vr"], counts["controller"])

        # Si no queda nadie conectado, detenemos el bucle para ahorrar CPU
        if not room.clients and room.task and not room.task.done():
            room.task.cancel()

    async def broadcast_json(self, room: SimulationRoom, payload: dict) -> None:
        dead: List[ClientConnection] = []
        for client in list(room.clients):
            try:
                await client.websocket.send_json(payload)
            except Exception:
                dead.append(client)

        if dead:
            dead_ws = {c.websocket for c in dead}
            room.clients = [c for c in room.clients if c.websocket not in dead_ws]

    async def _run_room_loop(self, room: SimulationRoom) -> None:
        interval = 1.0 / max(1, settings.sim_tick_hz)
        try:
            while room.clients:
                if not room.paused:
                    state = room.simulator.step()
                    fly_dict = state["fly"].model_dump()
                    motor_action = str(state["motor_action"])
                    active_stimuli = state["active_stimuli"]

                    # Guardamos telemetría cada 20 ticks (1 s) o ante cambio de estado motor
                    if state["tick"] % 20 == 0 or motor_action != room.last_motor_action:
                        room.last_motor_action = motor_action
                        db_repo.record_telemetry(
                            pin=room.pin,
                            tick=int(state["tick"]),
                            motor_action=motor_action,
                            stimulus_code=active_stimuli[0] if active_stimuli else None,
                            fly=fly_dict,
                            activations=state["activations"],
                        )

                    payload = {
                        "type": "state_update",
                        "pin": room.pin,
                        "tick": state["tick"],
                        "circuit_code": state["circuit_code"],
                        "motor_action": motor_action,
                        "active_stimuli": active_stimuli,
                        "fly": fly_dict,
                        "activations": state["activations"],
                        "connected_clients": room.client_counts(),
                    }
                    await self.broadcast_json(room, payload)
                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            pass


session_manager = SessionManager()
