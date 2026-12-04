-- ============================================================================
-- NeuroFly XR - Esquema Relacional y Datos Semilla (MariaDB / MySQL 8+)
-- Proyecto Intermodular 2º DAM (2026-2027)
-- Subcircuitos funcionales de Drosophila melanogaster (inspirados en FlyWire / Codex)
-- ============================================================================

SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

CREATE DATABASE IF NOT EXISTS neurofly_xr
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE neurofly_xr;

-- ----------------------------------------------------------------------------
-- 1. TABLA DE CIRCUITOS NEURONALES
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS circuits (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    description TEXT,
    source_dataset VARCHAR(120) DEFAULT 'FlyWire / Codex v783 (subcircuito funcional)',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. TABLA DE NEURONAS (NODOS DEL GRAFO)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS neurons (
    id INT AUTO_INCREMENT PRIMARY KEY,
    circuit_id INT NOT NULL,
    node_key VARCHAR(64) NOT NULL,
    display_name VARCHAR(120) NOT NULL,
    cell_type VARCHAR(64) NOT NULL,
    layer ENUM('sensory', 'interneuron', 'descending', 'motor') NOT NULL,
    hemisphere ENUM('left', 'right', 'bilateral') NOT NULL DEFAULT 'bilateral',
    neurotransmitter ENUM('ACh', 'GABA', 'Glut', 'DA', '5HT', 'Oct') NOT NULL DEFAULT 'ACh',
    baseline_activity FLOAT NOT NULL DEFAULT 0.05,
    decay_rate FLOAT NOT NULL DEFAULT 0.30,
    threshold FLOAT NOT NULL DEFAULT 0.25,
    -- Coordenadas 3D normalizadas [-1, 1] para posicionar el nodo en el HUD cerebral WebXR
    pos_x FLOAT NOT NULL DEFAULT 0.0,
    pos_y FLOAT NOT NULL DEFAULT 0.0,
    pos_z FLOAT NOT NULL DEFAULT 0.0,
    CONSTRAINT fk_neurons_circuit
        FOREIGN KEY (circuit_id) REFERENCES circuits(id) ON DELETE CASCADE,
    CONSTRAINT uq_circuit_node UNIQUE (circuit_id, node_key)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. TABLA DE SINAPSIS (ARISTAS DIRIGIDAS Y PONDERADAS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS synapses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    circuit_id INT NOT NULL,
    source_neuron_id INT NOT NULL,
    target_neuron_id INT NOT NULL,
    weight FLOAT NOT NULL COMMENT 'Peso efectivo: positivo=excitatorio, negativo=inhibitorio',
    synapse_count INT NOT NULL DEFAULT 10 COMMENT 'Recuento anatómico representativo (FlyWire/Codex)',
    neurotransmitter ENUM('ACh', 'GABA', 'Glut', 'DA', '5HT', 'Oct') NOT NULL DEFAULT 'ACh',
    CONSTRAINT fk_synapses_circuit
        FOREIGN KEY (circuit_id) REFERENCES circuits(id) ON DELETE CASCADE,
    CONSTRAINT fk_synapses_source
        FOREIGN KEY (source_neuron_id) REFERENCES neurons(id) ON DELETE CASCADE,
    CONSTRAINT fk_synapses_target
        FOREIGN KEY (target_neuron_id) REFERENCES neurons(id) ON DELETE CASCADE,
    CONSTRAINT uq_synapse_edge UNIQUE (circuit_id, source_neuron_id, target_neuron_id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. TABLA DE ESTÍMULOS PREDEFINIDOS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS stimuli_presets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    stimulus_type ENUM('visual', 'looming', 'gustatory', 'olfactory', 'mechanosensory') NOT NULL,
    default_intensity FLOAT NOT NULL DEFAULT 0.90,
    default_duration_ms INT NOT NULL DEFAULT 1500,
    target_nodes_json JSON NOT NULL,
    description TEXT
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 5. TABLA DE SESIONES (EMPAREJAMIENTO POR PIN VISOR <-> CONTROL/ESPECTADOR)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pin_code CHAR(6) NOT NULL UNIQUE,
    circuit_id INT NOT NULL,
    status ENUM('active', 'paused', 'closed') NOT NULL DEFAULT 'active',
    vr_client_connected BOOLEAN NOT NULL DEFAULT FALSE,
    controller_count INT NOT NULL DEFAULT 0,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP NULL DEFAULT NULL,
    CONSTRAINT fk_sessions_circuit
        FOREIGN KEY (circuit_id) REFERENCES circuits(id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 6. TABLA DE TELEMETRÍA HISTÓRICA (REGISTRO DE ESTADOS Y DISPAROS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS telemetry_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    tick INT NOT NULL,
    motor_action ENUM('CRUISE', 'TURN_LEFT', 'TURN_RIGHT', 'LAND', 'FEED', 'ESCAPE') NOT NULL,
    stimulus_code VARCHAR(64) NULL,
    fly_pos_x FLOAT NOT NULL,
    fly_pos_y FLOAT NOT NULL,
    fly_pos_z FLOAT NOT NULL,
    fly_yaw_deg FLOAT NOT NULL,
    activations_json JSON NOT NULL,
    recorded_at TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_telemetry_session
        FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
    INDEX idx_telemetry_session_time (session_id, recorded_at)
) ENGINE=InnoDB;

-- ============================================================================
-- DATOS SEMILLA: SUBCIRCUITOS FUNCIONALES DE DROSOPHILA MELANOGASTER
-- ============================================================================

INSERT INTO circuits (code, name, description, source_dataset) VALUES
('neurofly_integrated', 'Cerebro Integrado NeuroFly (Multi-comportamiento)',
 'Subcircuito unificado que combina vía visual, evasión looming, giro en vuelo (DNa02) y alimentación (GR5a -> MN9) para comportamiento autónomo completo en WebXR.',
 'FlyWire v783 / Codex (subcircuito integrado curado)'),
('visual_optomotor', 'Vía Visual y Respuesta Optomotora',
 'Detección de flujo óptico y estímulos luminosos laterales (R1-R6 -> L1/L2 -> T4/T5 -> HS -> DNa02) para estabilización y giro.',
 'FlyWire v783 / Optic Lobe Connectome'),
('escape_looming', 'Circuito de Evasión por Aproximación (Looming)',
 'Detección visual de objetos que crecen rápidamente en el campo visual (LC4 / LPLC2 -> Giant Fiber DNp01 -> TTMn) provocando despegue/huida rápida.',
 'FlyWire v783 / MaleCNS Escape Circuit'),
('flight_steering', 'Control de Giro en Vuelo (Brújula y Descendentes)',
 'Integración direccional izquierda/derecha desde complejo central (EPG -> PFL3 -> DNa02 -> músculo de dirección b1).',
 'FlyWire v783 / Central Complex & Steering'),
('feeding_proboscis', 'Circuito de Alimentación y Extensión de Probóscide (PER)',
 'Detección gustativa de sacarosa (GR5a -> IN1 -> Fdg -> DNp09 aterrizaje + MN9 extensión de probóscide).',
 'FlyWire v783 / SEZ Feeding Circuit')
ON DUPLICATE KEY UPDATE name = VALUES(name);

-- ----------------------------------------------------------------------------
-- NEURONAS DEL CIRCUITO INTEGRADO (circuit_id = 1)
-- ----------------------------------------------------------------------------
INSERT INTO neurons (circuit_id, node_key, display_name, cell_type, layer, hemisphere, neurotransmitter, baseline_activity, decay_rate, threshold, pos_x, pos_y, pos_z)
SELECT c.id, n.node_key, n.display_name, n.cell_type, n.layer, n.hemisphere, n.neurotransmitter, n.baseline_activity, n.decay_rate, n.threshold, n.pos_x, n.pos_y, n.pos_z
FROM circuits c
JOIN (
    -- Capa sensorial (entrada)
    SELECT 'R1_R6_L' AS node_key, 'Fotorreceptores Izq. (R1-R6)' AS display_name, 'R1-R6' AS cell_type, 'sensory' AS layer, 'left' AS hemisphere, 'ACh' AS neurotransmitter, 0.08 AS baseline_activity, 0.35 AS decay_rate, 0.20 AS threshold, -0.85 AS pos_x, 0.40 AS pos_y, 0.50 AS pos_z
    UNION ALL SELECT 'R1_R6_R', 'Fotorreceptores Der. (R1-R6)', 'R1-R6', 'sensory', 'right', 'ACh', 0.08, 0.35, 0.20, 0.85, 0.40, 0.50
    UNION ALL SELECT 'LC4_L', 'Detector Looming Izq. (LC4)', 'LC4', 'sensory', 'left', 'ACh', 0.02, 0.40, 0.25, -0.75, 0.60, 0.20
    UNION ALL SELECT 'LC4_R', 'Detector Looming Der. (LC4)', 'LC4', 'sensory', 'right', 'ACh', 0.02, 0.40, 0.25, 0.75, 0.60, 0.20
    UNION ALL SELECT 'LPLC2', 'Detector Expansión Radial (LPLC2)', 'LPLC2', 'sensory', 'bilateral', 'ACh', 0.02, 0.40, 0.25, 0.00, 0.75, 0.30
    UNION ALL SELECT 'GR5a', 'Receptor Gustativo Sacarosa (GR5a)', 'GR5a', 'sensory', 'bilateral', 'ACh', 0.02, 0.25, 0.20, 0.00, -0.70, 0.60

    -- Interneuronas (procesamiento)
    UNION ALL SELECT 'T4_T5_L', 'Detector Movimiento Izq. (T4/T5)', 'T4/T5', 'interneuron', 'left', 'ACh', 0.05, 0.30, 0.20, -0.60, 0.25, 0.20
    UNION ALL SELECT 'T4_T5_R', 'Detector Movimiento Der. (T4/T5)', 'T4/T5', 'interneuron', 'right', 'ACh', 0.05, 0.30, 0.20, 0.60, 0.25, 0.20
    UNION ALL SELECT 'HS_L', 'Célula Horizontal Izq. (HS)', 'HS', 'interneuron', 'left', 'ACh', 0.05, 0.28, 0.22, -0.45, 0.15, 0.00
    UNION ALL SELECT 'HS_R', 'Célula Horizontal Der. (HS)', 'HS', 'interneuron', 'right', 'ACh', 0.05, 0.28, 0.22, 0.45, 0.15, 0.00
    UNION ALL SELECT 'PFL3_L', 'Interneurona Brújula Izq. (PFL3)', 'PFL3', 'interneuron', 'left', 'ACh', 0.06, 0.25, 0.22, -0.30, 0.30, -0.15
    UNION ALL SELECT 'PFL3_R', 'Interneurona Brújula Der. (PFL3)', 'PFL3', 'interneuron', 'right', 'ACh', 0.06, 0.25, 0.22, 0.30, 0.30, -0.15
    UNION ALL SELECT 'Fdg', 'Interneurona Alimentación (Fdg)', 'Fdg', 'interneuron', 'bilateral', 'ACh', 0.02, 0.22, 0.22, 0.00, -0.40, 0.20
    UNION ALL SELECT 'GABA_INH', 'Inhibidora Motora de Alimentación', 'SEZ-GABA', 'interneuron', 'bilateral', 'GABA', 0.01, 0.30, 0.25, 0.00, -0.25, -0.10

    -- Neuronas descendentes (puente cerebro -> VNC)
    UNION ALL SELECT 'GF_DNp01', 'Fibra Gigante Huida (GF/DNp01)', 'DNp01', 'descending', 'bilateral', 'ACh', 0.01, 0.45, 0.45, 0.00, 0.45, -0.45
    UNION ALL SELECT 'DNa02_L', 'Descendente Giro Izq. (DNa02)', 'DNa02', 'descending', 'left', 'ACh', 0.08, 0.30, 0.25, -0.35, -0.05, -0.45
    UNION ALL SELECT 'DNa02_R', 'Descendente Giro Der. (DNa02)', 'DNa02', 'descending', 'right', 'ACh', 0.08, 0.30, 0.25, 0.35, -0.05, -0.45
    UNION ALL SELECT 'DNp09', 'Descendente Aterrizaje (DNp09)', 'DNp09', 'descending', 'bilateral', 'ACh', 0.02, 0.25, 0.30, 0.00, -0.45, -0.40

    -- Neuronas motoras (acción)
    UNION ALL SELECT 'TTMn', 'Motoneurona Salto/Huida (TTMn)', 'TTMn', 'motor', 'bilateral', 'Glut', 0.01, 0.45, 0.40, 0.00, 0.20, -0.85
    UNION ALL SELECT 'b1_L', 'Músculo Dirección Ala Izq. (b1)', 'b1-MN', 'motor', 'left', 'Glut', 0.10, 0.30, 0.22, -0.40, -0.15, -0.85
    UNION ALL SELECT 'b1_R', 'Músculo Dirección Ala Der. (b1)', 'b1-MN', 'motor', 'right', 'Glut', 0.10, 0.30, 0.22, 0.40, -0.15, -0.85
    UNION ALL SELECT 'MN9', 'Motoneurona Probóscide (MN9)', 'MN9', 'motor', 'bilateral', 'Glut', 0.01, 0.22, 0.30, 0.00, -0.70, -0.80
) n
WHERE c.code = 'neurofly_integrated'
ON DUPLICATE KEY UPDATE display_name = VALUES(display_name);

-- ----------------------------------------------------------------------------
-- SINAPSIS DEL CIRCUITO INTEGRADO
-- ----------------------------------------------------------------------------
INSERT INTO synapses (circuit_id, source_neuron_id, target_neuron_id, weight, synapse_count, neurotransmitter)
SELECT c.id, ns.id, nt.id, e.weight, e.synapse_count, e.nt
FROM circuits c
JOIN (
    -- Vía visual izquierda/derecha -> giro diferencial (DNa02)
    SELECT 'R1_R6_L' AS src, 'T4_T5_L' AS dst, 0.85 AS weight, 42 AS synapse_count, 'ACh' AS nt
    UNION ALL SELECT 'R1_R6_R', 'T4_T5_R', 0.85, 42, 'ACh'
    UNION ALL SELECT 'T4_T5_L', 'HS_L', 0.80, 36, 'ACh'
    UNION ALL SELECT 'T4_T5_R', 'HS_R', 0.80, 36, 'ACh'
    UNION ALL SELECT 'HS_L', 'PFL3_L', 0.65, 24, 'ACh'
    UNION ALL SELECT 'HS_R', 'PFL3_R', 0.65, 24, 'ACh'
    UNION ALL SELECT 'HS_L', 'DNa02_L', 0.70, 28, 'ACh'
    UNION ALL SELECT 'HS_R', 'DNa02_R', 0.70, 28, 'ACh'
    UNION ALL SELECT 'PFL3_L', 'DNa02_L', 0.75, 32, 'ACh'
    UNION ALL SELECT 'PFL3_R', 'DNa02_R', 0.75, 32, 'ACh'
    -- Inhibición cruzada para giro limpio (ganador se lleva el control)
    UNION ALL SELECT 'PFL3_L', 'DNa02_R', -0.40, 14, 'GABA'
    UNION ALL SELECT 'PFL3_R', 'DNa02_L', -0.40, 14, 'GABA'
    -- Descendentes de giro -> músculos de dirección alar
    UNION ALL SELECT 'DNa02_L', 'b1_L', 0.90, 50, 'ACh'
    UNION ALL SELECT 'DNa02_R', 'b1_R', 0.90, 50, 'ACh'

    -- Vía de evasión looming (LC4 + LPLC2 -> Giant Fiber -> TTMn)
    UNION ALL SELECT 'LC4_L', 'GF_DNp01', 0.80, 64, 'ACh'
    UNION ALL SELECT 'LC4_R', 'GF_DNp01', 0.80, 64, 'ACh'
    UNION ALL SELECT 'LPLC2', 'GF_DNp01', 0.90, 72, 'ACh'
    -- Looming lateral induce además giro de alejamiento hacia el lado opuesto
    UNION ALL SELECT 'LC4_L', 'DNa02_R', 0.65, 22, 'ACh'
    UNION ALL SELECT 'LC4_R', 'DNa02_L', 0.65, 22, 'ACh'
    UNION ALL SELECT 'GF_DNp01', 'TTMn', 1.00, 110, 'ACh'
    -- La huida inhibe inmediatamente la alimentación
    UNION ALL SELECT 'GF_DNp01', 'Fdg', -0.85, 20, 'GABA'
    UNION ALL SELECT 'GF_DNp01', 'MN9', -0.90, 25, 'GABA'

    -- Vía de alimentación (GR5a -> Fdg -> DNp09 + MN9 + supresión de vuelo)
    UNION ALL SELECT 'GR5a', 'Fdg', 0.95, 55, 'ACh'
    UNION ALL SELECT 'Fdg', 'DNp09', 0.80, 30, 'ACh'
    UNION ALL SELECT 'Fdg', 'MN9', 0.92, 48, 'ACh'
    UNION ALL SELECT 'Fdg', 'GABA_INH', 0.75, 26, 'ACh'
    UNION ALL SELECT 'GABA_INH', 'DNa02_L', -0.55, 18, 'GABA'
    UNION ALL SELECT 'GABA_INH', 'DNa02_R', -0.55, 18, 'GABA'
) e
JOIN neurons ns ON ns.circuit_id = c.id AND ns.node_key = e.src
JOIN neurons nt ON nt.circuit_id = c.id AND nt.node_key = e.dst
WHERE c.code = 'neurofly_integrated'
ON DUPLICATE KEY UPDATE weight = VALUES(weight);

-- ----------------------------------------------------------------------------
-- ESTÍMULOS PREDEFINIDOS PARA DISPARAR DESDE EL VISOR VR O PANEL DE CONTROL
-- ----------------------------------------------------------------------------
INSERT INTO stimuli_presets (code, name, stimulus_type, default_intensity, default_duration_ms, target_nodes_json, description) VALUES
('light_left', 'Luz / Flujo Óptico Izquierda', 'visual', 0.90, 1800, JSON_ARRAY('R1_R6_L'), 'Activa fotorreceptores del ojo izquierdo provocando giro hacia la izquierda.'),
('light_right', 'Luz / Flujo Óptico Derecha', 'visual', 0.90, 1800, JSON_ARRAY('R1_R6_R'), 'Activa fotorreceptores del ojo derecho provocando giro hacia la derecha.'),
('looming_front', 'Obstáculo / Depredador Frontal (Looming)', 'looming', 1.00, 1200, JSON_ARRAY('LC4_L', 'LC4_R', 'LPLC2'), 'Expansión visual rápida que dispara la Fibra Gigante (GF/DNp01) y ejecuta maniobra de huida.'),
('looming_left', 'Amenaza Lateral Izquierda', 'looming', 0.95, 1200, JSON_ARRAY('LC4_L', 'LPLC2'), 'Dispara evasión combinada con giro de alejamiento hacia la derecha.'),
('food_sucrose', 'Fuente de Alimento (Sacarosa)', 'gustatory', 0.95, 2500, JSON_ARRAY('GR5a'), 'Activa neuronas gustativas GR5a induciendo aterrizaje (DNp09) y extensión de probóscide (MN9).')
ON DUPLICATE KEY UPDATE name = VALUES(name);
