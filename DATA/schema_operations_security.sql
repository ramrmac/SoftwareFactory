-- Schema Operations Security - SoftwareFactory v0.2
-- Control real de acceso, auditoría y monitoreo operativo

-- Roles definidos: ADMIN (administrador), OPERATOR (operador), OBSERVER (observador)
CREATE TABLE IF NOT EXISTS user_roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_type TEXT NOT NULL CHECK(role_type IN ('ADMIN', 'OPERATOR', 'OBSERVER')),
    user_id INTEGER NOT NULL UNIQUE CHECK(user_id >= 1),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de permisos por rol (Control real en servidor/núcleo)
CREATE TABLE IF NOT EXISTS role_permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_type TEXT NOT NULL CHECK(role_type IN ('ADMIN', 'OPERATOR', 'OBSERVER')),
    permission_group TEXT NOT NULL CHECK(permission_group IN ('agent_execution', 'task_management', 'health_monitoring', 'audit_view', 'system_config'))
);

-- Tabla de registros de auditoría completa (Reglas #11, #12 v0.2 API COMPATIBLE)
CREATE TABLE IF NOT EXISTS operation_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER NOT NULL,
    agent_id TEXT NOT NULL CHECK(agent_id IN ('agent_a', 'agent_b', 'agent_c')),
    model_name TEXT NOT NULL DEFAULT 'model_default',
    project_id INTEGER NOT NULL REFERENCES tasks(project_id),
    task_id INTEGER REFERENCES tasks(id),
    operation_type TEXT NOT NULL CHECK(operation_type IN ('start', 'stop', 'state_change', 'recovery', 'approval', 'result', 'error')),
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP DEFAULT NULL,
    decision_made BOOLEAN DEFAULT 0 CHECK(decision_made IN (0, 1)),
    state_change_description TEXT DEFAULT NULL,
    retry_count INTEGER DEFAULT 0 CHECK(retry_count >= 0),
    approval_given BOOLEAN DEFAULT 0 CHECK(approval_given IN (0, 1)),
    result_status TEXT DEFAULT 'pending' CHECK(result_status IN ('pending', 'success', 'failure')),
    error_message TEXT DEFAULT NULL,
    authenticated_user INTEGER NOT NULL CHECK(user_id >= 1),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Monitor de agentes (Health Check) v0.2 API COMPATIBLE
CREATE TABLE IF NOT EXISTS agent_health_monitor (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL CHECK(agent_id IN ('agent_a', 'agent_b', 'agent_c')),
    status TEXT NOT NULL CHECK(status IN ('available', 'unavailable', 'degraded', 'disconnected')),
    last_connection_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    detected_disconnect_at TIMESTAMP DEFAULT NULL,
    latency_ms INTEGER DEFAULT 0,
    last_error_message TEXT DEFAULT NULL,
    last_execution_status TEXT DEFAULT 'idle' CHECK(last_execution_status IN ('idle', 'running', 'completed', 'error')),
    check_interval_seconds INTEGER DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Historial de reinicios y recuperación operativa (v0.2 API COMPATIBLE)
CREATE TABLE IF NOT EXISTS system_recovery_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recovery_type TEXT NOT NULL CHECK(recovery_type IN ('system_restart', 'execution_resume', 'process_cleanup', 'sqlite_integrity_check')),
    triggered_by TEXT DEFAULT 'automatic' CHECK(triggered_by IN ('automatic', 'manual', 'scheduled')),
    process_id INTEGER NOT NULL,
    task_ids_affected TEXT DEFAULT NULL,
    integrity_status TEXT DEFAULT 'verified' CHECK(integrity_status IN ('verified', 'corrupted', 'needs_recovery')),
    backup_restored BOOLEAN DEFAULT 0 CHECK(backup_restored IN (0, 1)),
    restored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Cache de estado para detección de desconexiones v0.2 API COMPATIBLE
CREATE TABLE IF NOT EXISTS agent_connection_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL CHECK(agent_id IN ('agent_a', 'agent_b', 'agent_c')),
    last_check_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    connection_active BOOLEAN DEFAULT 1 CHECK(connection_active IN (0, 1)),
    heartbeat_received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

