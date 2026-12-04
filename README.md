# NeuroFly XR

Proyecto Intermodular de 2º de DAM (curso 2026-2027).

**NeuroFly XR** es un simulador en 3D y Realidad Virtual (compatible con navegador de escritorio y gafas **Meta Quest 2** mediante WebXR) que conecta el cuerpo virtual de una mosca de la fruta (*Drosophila melanogaster*) con una simulación en tiempo real de varios subcircuitos de su cerebro.

La idea toma como referencia proyectos como *CyberFly* (`fly-brain-spectacles`) y los datos abiertos del conectoma publicados por **FlyWire**. En lugar de programar comportamientos con animaciones fijas o cadenas de `if/else`, la mosca se mueve según la actividad que se propaga por sus neuronas sensoriales, interneuronas, neuronas descendentes y motoras.

---

## Qué hace exactamente el proyecto

El sistema divide el trabajo en dos bloques separados que hablan en tiempo real:

1. **El cerebro (Backend en Python + FastAPI):** mantiene el grafo neuronal en memoria, recibe estímulos del entorno (una sombra acercándose rápido de frente, olor/contacto con sacarosa, cambios de luz a izquierda o derecha) y calcula cada 50 ms (20 Hz) qué neuronas disparan y cómo afecta eso al vuelo.
2. **El cuerpo y el visor (Frontend en TypeScript + Three.js + WebXR):** dibuja la arena 3D, el modelo articulado de la mosca y un panel 3D flotante donde se ve el circuito neuronal encendiéndose en directo. También incluye una interfaz lateral 2D para probar desde el ordenador sin gafas.

Ambos lados se emparejan mediante **salas con un código PIN de 6 caracteres**. Esto permite abrir la misma sesión en varios dispositivos a la vez: por ejemplo, una persona lleva puestas las Meta Quest 2 viendo la escena desde dentro (rol `vr`) mientras otra persona desde un portátil cambia de circuito o lanza estímulos (rol `controller`).

---

## Flujo del código (de principio a fin)

Para entender cómo viajan los datos desde que arranca el servidor hasta que la mosca gira o escapa en pantalla, este es el recorrido real por los archivos del proyecto:

```text
[Estímulo en UI o mando VR]
        |
        v  (WebSocket JSON: apply_stimulus)
[FastAPI: main.py -> session_manager.py]
        |
        v  (Tick a 20 Hz)
[Simulador: neural_sim.py (NetworkX + NumPy)]
   1. Inyecta señal en neuronas sensoriales (R1-R6, LC4, GR5a...)
   2. Propaga pesos excitatorios (ACh/Glut) e inhibitorios (GABA)
   3. Lee neuronas descendentes/motoras (GF_DNp01, DNa02, MN9...)
   4. Actualiza posición 3D, giro, aleteo y probóscide
        |
        +--> [db.py -> MariaDB] (guarda sesión y cambios de comportamiento)
        |
        v  (WebSocket JSON: state_update a 20 Hz)
[Frontend: wsClient.ts -> main.ts]
        |
        +--> [xrScene.ts + flyModel.ts] (interpola vuelo a 72-90 FPS y estela 3D)
        +--> [brainHud3d.ts]            (ilumina nodos del conectoma y botones VR)
        +--> [Panel 2D en index.html]   (barras de disparo, KPIs e historial)
```

### 1. Arranque y capa de datos (`database/init.sql` y `backend/app/services/db.py`)
Al iniciar el backend, `DatabaseRepository` comprueba si hay una instancia de **MariaDB** disponible:
- Si está levantada (por ejemplo con Docker), registra ahí las sesiones activas y los cambios de estado motor en la tabla `telemetry_events`. En `database/init.sql` están definidas las tablas relacionales (`circuits`, `neurons`, `synapses`, `stimuli_presets`, `sessions` y `telemetry_events`) junto con los datos semilla.
- Si estás desarrollando en local sin contenedor de base de datos, el repositorio pasa automáticamente a modo memoria (`in_memory_fallback`) apoyándose en el catálogo de `backend/app/engine/circuits_seed.py`, para poder levantar y probar todo sin bloqueos.

### 2. Creación de sesión y salas por PIN (`backend/app/main.py` y `session_manager.py`)
1. Cuando cargas la web, el navegador pide el listado de circuitos (`GET /api/circuits`) y crea una sala nueva con `POST /api/sessions`.
2. `SessionManager` genera un PIN de 6 caracteres (usando un alfabeto sin `O`/`0` ni `I`/`1` para no confundirse al teclearlo con el visor puesto) y crea un objeto `SimulationRoom` con su propia instancia de `NeuralFlySimulator`.
3. A continuación, el cliente abre el WebSocket contra `/ws/{pin}?role=vr` (o `controller` / `spectator`). Nada más conectar, el servidor le manda un primer paquete `topology` con las neuronas, sus coordenadas 3D para el panel flotante y las sinapsis del circuito activo.

### 3. Motor neuronal y física de vuelo (`backend/app/engine/neural_sim.py`)
Mientras haya al menos un cliente conectado en la sala, `SessionManager._room_loop` ejecuta `simulator.step()` 20 veces por segundo:
1. **Entrada sensorial:** toma los estímulos activos (cada uno dura un número determinado de ticks) y suma su intensidad en las neuronas receptoras correspondientes (`LC4` y `LPLC2` ante un objeto que se echa encima, `GR5a` al detectar azúcar, `R1-R6` con luz lateral).
2. **Propagación matricial:** construye el grafo en NetworkX al cargar el circuito y vuelca los pesos a una matriz de NumPy (`self.weights`). En cada paso calcula la entrada sináptica con `self.weights.T @ firing`. Las conexiones colinérgicas/glutamatérgicas suman activación y las GABAérgicas restan. Gracias a esas conexiones inhibitorias, cuando se dispara la fibra gigante de escape (`GF_DNp01`), ella misma frena a la neurona de alimentación (`Fdg`), haciendo que la mosca deje de comer y salga huyendo sin programar esa prioridad a mano.
3. **Salida motora y cinemática:** lee cuánto están disparando las neuronas de salida (`DNa02_L`, `DNa02_R`, `DNp09`, `TTMn`, `b1_L`, `b1_R`, `MN9`) y decide el estado motor (`CRUISE`, `TURN_LEFT`, `TURN_RIGHT`, `LAND`, `FEED` o `ESCAPE`), además de recalcular las coordenadas `(x, y, z)`, el ángulo `yaw`, la frecuencia de batido de alas (`wing_beat_hz`) y la extensión de la probóscide. Si la mosca se acerca al borde de la arena circular (2.6 m de radio), corrige suavemente el rumbo hacia el centro.

### 4. Cliente Web, escena 3D y modo VR (`frontend/src/`)
En la parte del navegador todo arranca en `frontend/src/main.ts`:
- **Red (`net/wsClient.ts`):** gestiona las llamadas REST iniciales y el socket en tiempo real. Si el backend se está reiniciando en local, `main.ts` reintenta la conexión automáticamente cada 2 segundos.
- **Escena y mandos WebXR (`xr/xrScene.ts`):** configura el renderizador de Three.js con soporte WebXR, luces, suelo con rejilla polar, marcadores visuales en la arena y el botón `ENTER VR`. También calcula la intersección (`Raycaster`) de los punteros láser de los mandos de Meta Quest 2 para poder hacer clic en el panel 3D con el gatillo.
- **Modelo de la mosca (`xr/flyModel.ts`):** monta la geometría articulada de la *Drosophila* (tórax, abdomen, cabeza, ojos compuestos rojos, seis patas, alas translúcidas y probóscide). Como los paquetes del servidor llegan a 20 Hz pero el visor VR necesita dibujar a 72 o 90 FPS, interpola posición y orientación en cada frame para que el movimiento sea suave, anima el batido de las alas y dibuja detrás una estela 3D que cambia de color según la acción motora.
- **HUD cerebral 3D (`xr/brainHud3d.ts`):** pinta flotando junto a la arena los nodos del conectoma agrupados por capas (`sensory`, `interneuron`, `descending`, `motor`) unidos por sus sinapsis. Cada esfera cambia de brillo y tamaño cuando la neurona dispara, e incluye botones 3D interactivos para lanzar estímulos o reiniciar sin salir de la realidad virtual.

Más detalles sobre tablas SQL y formato de los mensajes WebSocket en [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md).

---

## Estructura de carpetas

```text
neurofly-xr/
├── backend/
│   ├── app/
│   │   ├── engine/
│   │   │   ├── circuits_seed.py     # Subcircuitos de Drosophila y presets de estímulos
│   │   │   └── neural_sim.py        # Simulación neuronal (NetworkX + NumPy) y cinemática 3D
│   │   ├── models/
│   │   │   └── schemas.py           # Esquemas Pydantic (REST y mensajes WebSocket)
│   │   ├── services/
│   │   │   ├── db.py                # Persistencia en MariaDB con respaldo en memoria
│   │   │   └── session_manager.py   # Salas por PIN de 6 caracteres y bucle a 20 Hz
│   │   ├── config.py                # Variables de configuración
│   │   └── main.py                  # Endpoints FastAPI y ruta WebSocket /ws/{pin}
│   ├── verify_step1.py              # Script de comprobación rápida de los subcircuitos
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── net/wsClient.ts          # Cliente REST + WebSocket tipado
│   │   ├── xr/
│   │   │   ├── xrScene.ts           # Escena Three.js, cámara orbital y soporte WebXR
│   │   │   ├── flyModel.ts          # Mosca 3D articulada, interpolación y estela
│   │   │   └── brainHud3d.ts        # Grafo 3D del conectoma y botonera para VR
│   │   ├── main.ts                  # Punto de entrada y enlace con la UI 2D
│   │   ├── types.ts                 # Tipos compartidos con el backend
│   │   └── style.css
│   ├── index.html
│   ├── vite.config.ts               # Proxy local (/api y /ws) y soporte HTTPS
│   ├── package.json
│   └── Dockerfile
├── database/
│   └── init.sql                     # Esquema MariaDB 11.4 y carga inicial de neuronas/sinapsis
├── docs/
│   └── ARQUITECTURA.md              # Detalle técnico para la memoria del proyecto
├── docker-compose.yml               # Despliegue completo (MariaDB + Backend + Frontend)
├── start-backend.ps1                # Arranque rápido del backend en Windows
├── start-frontend.ps1               # Arranque rápido del frontend en Windows (soporta -Https)
└── start-dev.ps1                    # Lanza backend y frontend a la vez en dos terminales
```

---

## Cómo ponerlo en marcha

### Requisitos en local
- **Python 3.11+**
- **Node.js 20+**
- **Docker Desktop** (opcional si quieres levantar MariaDB o lanzar todo contenedorizado)

### Opción A: En Windows con los scripts incluidos (la más cómoda para desarrollar)

Desde PowerShell en la raíz del proyecto, puedes abrir todo de golpe:

```powershell
.\start-dev.ps1
```

O levantarlo paso a paso en dos terminales separadas para ver los logs con calma:

```powershell
# Terminal 1 (crea .venv si no existe, instala dependencias, pasa el test base y levanta el puerto 8000)
.\start-backend.ps1

# Terminal 2 (instala paquetes npm si faltan y abre el navegador en http://localhost:5173)
.\start-frontend.ps1
```

### Opción B: Probarlo en unas gafas Meta Quest 2

Por seguridad del estándar WebXR, el navegador de las Meta Quest bloquea el modo VR si entras por `http://` desde una IP de red local (solo permite `http://` en `localhost`). Para solucionarlo, Vite incluye certificado autofirmado y redirige tanto `/api` como `/ws` por el mismo puerto seguro:

```powershell
# Con el backend ya corriendo en el PC:
.\start-frontend.ps1 -Https
```

1. Mira en la consola la dirección de red local que muestra Vite (por ejemplo `https://192.168.1.40:5173`).
2. Ábrela en el navegador de las Meta Quest 2 (conectadas al mismo Wi-Fi que el PC) y acepta el aviso del certificado local.
3. Pulsa **ENTER VR**. Si quieres, apunta el **PIN** que sale arriba a la derecha, escríbelo en el navegador del PC eligiendo rol `Controlador` y podrás mandarle estímulos a la mosca desde el ordenador mientras otra persona tiene el visor puesto.

### Opción C: Todo con Docker Compose (incluyendo MariaDB)

```powershell
docker compose up --build
```

Una vez levantados los tres contenedores:
- **Simulador Web / VR:** http://localhost:5173
- **Documentación interactiva de la API (Swagger):** http://localhost:8000/docs
- **Estado del servidor y modo de base de datos:** http://localhost:8000/health
