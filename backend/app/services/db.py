"""
Capa de acceso a datos relacional (MariaDB / MySQL) con fallback transparente en memoria.

Si MariaDB está disponible (p. ej. levantada con Docker Compose), persiste las sesiones
creadas por PIN y los eventos relevantes de telemetría neuronal y cinemática. Si MariaDB
no está accesible en desarrollo local rápido, mantiene un buffer en memoria sin interrumpir
la simulación WebXR.
"""

from collections import deque
from datetime import datetime, timezone
import json
import logging
from typing import Any, Deque, Dict, List, Optional

import pymysql
from pymysql.cursors import DictCursor

from app.config import settings

logger = logging.getLogger("neurofly.db")


class DatabaseRepository:
    """Repositorio híbrido MariaDB + caché de respaldo en memoria."""

    def __init__(self) -> None:
        self._db_available: Optional[bool] = None
        self._session_ids: Dict[str, int] = {}
        self._memory_telemetry: Dict[str, Deque[Dict[str, Any]]] = {}

    def _connect(self):
        return pymysql.connect(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_password,
            database=settings.db_name,
            charset="utf8mb4",
            cursorclass=DictCursor,
            connect_timeout=2,
            autocommit=True,
        )

    def check_connection(self) -> bool:
        try:
            conn = self._connect()
            conn.close()
            self._db_available = True
            return True
        except Exception as exc:
            if self._db_available is not False:
                logger.info("MariaDB no accesible (%s). Usando respaldo en memoria.", exc)
            self._db_available = False
            return False

    def register_session(self, pin: str, circuit_code: str) -> None:
        self._memory_telemetry.setdefault(pin, deque(maxlen=100))
        if not self.check_connection():
            return
        try:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT id FROM circuits WHERE code = %s", (circuit_code,))
                    row = cur.fetchone()
                    if not row:
                        return
                    cur.execute(
                        """
                        INSERT INTO sessions (pin_code, circuit_id, status)
                        VALUES (%s, %s, 'active')
                        ON DUPLICATE KEY UPDATE circuit_id = VALUES(circuit_id), status = 'active'
                        """,
                        (pin, row["id"]),
                    )
                    cur.execute("SELECT id FROM sessions WHERE pin_code = %s", (pin,))
                    srow = cur.fetchone()
                    if srow:
                        self._session_ids[pin] = int(srow["id"])
        except Exception as exc:
            logger.warning("No se pudo registrar sesión %s en MariaDB: %s", pin, exc)

    def update_session_clients(self, pin: str, vr_count: int, ctrl_count: int) -> None:
        if self._db_available is False:
            return
        try:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE sessions
                        SET vr_client_connected = %s, controller_count = %s
                        WHERE pin_code = %s
                        """,
                        (vr_count > 0, ctrl_count, pin),
                    )
        except Exception:
            pass

    def record_telemetry(
        self,
        pin: str,
        tick: int,
        motor_action: str,
        stimulus_code: Optional[str],
        fly: Dict[str, Any],
        activations: Dict[str, float],
    ) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        entry = {
            "tick": tick,
            "motor_action": motor_action,
            "stimulus_code": stimulus_code,
            "fly_pos_x": fly["x"],
            "fly_pos_y": fly["y"],
            "fly_pos_z": fly["z"],
            "fly_yaw_deg": fly["yaw_deg"],
            "recorded_at": now_iso,
        }
        self._memory_telemetry.setdefault(pin, deque(maxlen=100)).appendleft(entry)

        session_id = self._session_ids.get(pin)
        if not session_id or self._db_available is False:
            return
        try:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO telemetry_events (
                            session_id, tick, motor_action, stimulus_code,
                            fly_pos_x, fly_pos_y, fly_pos_z, fly_yaw_deg, activations_json
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            session_id,
                            tick,
                            motor_action,
                            stimulus_code,
                            fly["x"],
                            fly["y"],
                            fly["z"],
                            fly["yaw_deg"],
                            json.dumps(activations),
                        ),
                    )
        except Exception as exc:
            logger.debug("Error guardando telemetría en MariaDB: %s", exc)

    def get_recent_telemetry(self, pin: str, limit: int = 25) -> List[Dict[str, Any]]:
        session_id = self._session_ids.get(pin.upper())
        if session_id and self._db_available:
            try:
                with self._connect() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            SELECT tick, motor_action, stimulus_code,
                                   fly_pos_x, fly_pos_y, fly_pos_z, fly_yaw_deg, recorded_at
                            FROM telemetry_events
                            WHERE session_id = %s
                            ORDER BY id DESC
                            LIMIT %s
                            """,
                            (session_id, limit),
                        )
                        rows = cur.fetchall()
                        for r in rows:
                            if hasattr(r["recorded_at"], "isoformat"):
                                r["recorded_at"] = r["recorded_at"].isoformat()
                        return rows
            except Exception:
                pass
        buf = self._memory_telemetry.get(pin.upper(), deque())
        return list(buf)[:limit]


db_repo = DatabaseRepository()
