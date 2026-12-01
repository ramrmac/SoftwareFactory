-- Schema para FALLBACK & RESILIENCIA MULTIAGENTE - SoftwareFactory v0.2

-- Tabla de circuit breaker por agente/error_type
CREATE TABLE IF NOT EXISTS circuit_breaker (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    error_type TEXT NOT NULL DEFAULT 'general',
    agent_id INTEGER DEFAULT NULL,
    failure_count INTEGER DEFAULT 3 CHECK(failure_count >= 0 AND failure_count <= 10),
    consecutive_failures INTEGER DEFAULT 3 CHECK(consecutive_failures >= 0),
    state TEXT DEFAULT 'closed' CHECK(state IN ('open', 'half-open', 'closed')),
    last_failure_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reset_at TIMESTAMP DEFAULT NULL
);

-- Tabla de reintentos por tarea
CREATE TABLE IF NOT EXISTS task_retry_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES tasks(id),
    attempt_number INTEGER NOT NULL CHECK(attempt_number >= 1),
    attempted_agent TEXT NOT NULL,
    error_message TEXT DEFAULT NULL,
    error_code TEXT DEFAULT 'FALLBACK_001',
    is_recovery BOOLEAN DEFAULT 0 CHECK(is_recovery IN (0, 1)),
    partial_progress TEXT DEFAULT NULL,
    was_success BOOLEAN DEFAULT 0 CHECK(was_success IN (0, 1)),
    retry_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de agentes alternativos disponibles
CREATE TABLE IF NOT EXISTS available_agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES tasks(id),
    alternative_agent TEXT NOT NULL CHECK(alternative_agent IN ('agent_b', 'agent_c', 'agent_alt')),
    is_available BOOLEAN DEFAULT 1 CHECK(is_available IN (0, 1)),
    has_required_permissions BOOLEAN DEFAULT 1 CHECK(has_required_permissions IN (0, 1)),
    reason TEXT DEFAULT 'compatible_by_design',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de aislamiento por tarea (para archivos que se modifican)
CREATE TABLE IF NOT EXISTS task_isolation (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES tasks(id),
    isolation_type TEXT DEFAULT 'project_dir' CHECK(isolation_type IN ('project_dir', 'ram_branch', 'sandbox')),
    project_dir TEXT DEFAULT NULL,
    ram_branch TEXT DEFAULT NULL,
    sandbox_path TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1 CHECK(is_active IN (0, 1)),
    expires_at TIMESTAMP DEFAULT NULL
);

