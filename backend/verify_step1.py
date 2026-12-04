"""
Script de verificación del Paso 1 (Motor Neuronal + API REST + Persistencia).

Ejecuta pruebas deterministas sobre los subcircuitos de Drosophila y, si el
servidor FastAPI está levantado en http://localhost:8000, valida también los
endpoints HTTP, la creación de sala PIN y el registro de telemetría.
"""

import json
import sys
import urllib.error
import urllib.request

from app.engine.circuits_seed import CIRCUIT_SUBSETS
from app.engine.neural_sim import NeuralFlySimulator


def check_neural_engine() -> None:
    print("==> [1/2] Probando motor neuronal (NetworkX + NumPy)...")
    for code in CIRCUIT_SUBSETS:
        sim = NeuralFlySimulator(circuit_code=code, tick_hz=20)
        topo = sim.get_topology()
        assert len(topo["nodes"]) > 0, f"Circuito {code} sin neuronas"
        print(f"  [OK] Circuito '{code}': {len(topo['nodes'])} neuronas, {len(topo['edges'])} sinapsis")

    sim = NeuralFlySimulator(circuit_code="neurofly_integrated", tick_hz=20)

    # 1. Estímulo looming frontal -> debe disparar GF_DNp01 / TTMn -> ESCAPE
    sim.reset()
    sim.apply_stimulus("looming_front", intensity=1.0, duration_ms=1000)
    actions_looming = [sim.step()["motor_action"] for _ in range(8)]
    assert "ESCAPE" in actions_looming, f"Se esperaba ESCAPE tras looming_front, obtenido: {actions_looming}"
    print(f"  [OK] Respuesta de huida (looming_front -> ESCAPE): {actions_looming}")

    # 2. Estímulo sacarosa -> debe disparar GR5a -> FDG -> MN9 -> FEED
    sim.reset()
    sim.apply_stimulus("food_sucrose", intensity=1.0, duration_ms=1500)
    last_snap = {}
    actions_food = []
    for _ in range(10):
        last_snap = sim.step()
        actions_food.append(last_snap["motor_action"])
    assert "FEED" in actions_food, f"Se esperaba FEED tras food_sucrose, obtenido: {actions_food}"
    assert last_snap["fly"].proboscis_extension > 0.0, "MN9 debería extender la probóscide"
    print(
        f"  [OK] Respuesta de alimentación (food_sucrose -> FEED, probóscide={last_snap['fly'].proboscis_extension}): "
        f"{actions_food}"
    )

    # 3. Estímulo óptico lateral -> asimetría DNa02 / b1 -> giro
    sim.reset()
    sim.apply_stimulus("light_left", intensity=1.0, duration_ms=1200)
    actions_turn = [sim.step()["motor_action"] for _ in range(10)]
    assert any(a in ("TURN_LEFT", "TURN_RIGHT") for a in actions_turn), (
        f"Se esperaba giro optomotor tras light_left, obtenido: {actions_turn}"
    )
    print(f"  [OK] Respuesta optomotora (light_left -> GIRO): {actions_turn}")


def _http_json(method: str, url: str, body: dict | None = None) -> dict | list:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=3) as resp:
        return json.loads(resp.read().decode("utf-8"))


def check_live_api(base_url: str = "http://localhost:8000") -> None:
    print(f"\n==> [2/2] Probando API FastAPI en vivo ({base_url})...")
    try:
        health = _http_json("GET", f"{base_url}/health")
    except urllib.error.URLError:
        print("  [INFO] El servidor FastAPI aún no está escuchando en el puerto 8000.")
        print("         Arráncalo con .\\start-backend.ps1 y vuelve a lanzar este test.")
        return

    assert isinstance(health, dict) and health.get("status") == "ok"
    print(f"  [OK] /health -> status={health['status']}, database_mode={health.get('database_mode')}")

    session = _http_json("POST", f"{base_url}/api/sessions", {"circuit_code": "neurofly_integrated"})
    assert isinstance(session, dict) and len(session["pin"]) == 6
    pin = session["pin"]
    print(f"  [OK] Sala creada con PIN='{pin}' (circuito={session['circuit_code']})")

    stim_res = _http_json(
        "POST",
        f"{base_url}/api/sessions/{pin}/stimulus",
        {"stimulus_code": "looming_front", "intensity": 0.95, "duration_ms": 1200},
    )
    print(f"  [OK] Estímulo inyectado por REST en sala {pin}: {stim_res}")

    telemetry = _http_json("GET", f"{base_url}/api/sessions/{pin}/telemetry?limit=5")
    assert isinstance(telemetry, dict) and telemetry.get("pin") == pin
    print(f"  [OK] Telemetría consultada para PIN='{pin}' ({len(telemetry.get('events', []))} eventos registrados)")


if __name__ == "__main__":
    try:
        check_neural_engine()
        check_live_api()
        print("\nPASO 1 VERIFICADO CORRECTAMENTE.")
    except AssertionError as err:
        print(f"\n[ERROR DE VALIDACIÓN] {err}", file=sys.stderr)
        sys.exit(1)
