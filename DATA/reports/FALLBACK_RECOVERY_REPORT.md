# FALLBACK & RESILIENCIA MULTIAGENTE
## SoftwareFactory v0.2 - Recuperación Controlada de Ejecuciones

Implementación de recuperación cuando un agente no pueda completar una tarea.

---

## Objetivo

Cuando un agente fallara, SoftwareFactory evalúa automáticamente si es posible:
1. Reintentar la operación
2. Reasignar a otro agente compatible
3. Mantener el progreso parcial
4. Evitar ciclos de reasignación infinita

**Criterio de aceptación:** Una reasignación solo puede ocurrir si el agente alternativo es compatible, disponible y tiene permisos suficientes.

---

## Flujo de Recuperación v0.2 API COMPATIBLE

### 1. Detectar fallo inicial
- Agente reporta error con código `agent_error`
- Capturar stacktrace y mensaje de error
- Registrar en tarea (task_history table)

### 2. Registrar causa del fallo
```python
error_code = "FALLBACK_001"  # Código genérico para errores de agente
error_message = "Agent failed to complete task"
```

### 3. Determinar si es recuperable
- Verificar máximo reintentos alcanzado (`retry_max`)
- Comprobar circuito abierto (`circuit_breaker.can_execute`)
- Validar tarea asignada

### 4. Consultar agentes alternativos
```python
available_agents = [
    {'id': 1, 'name': 'agent_b', 'available': True, 
     'permissions': True},
    {'id': 2, 'name': 'agent_c', 'available': True, 
     'permissions': True}
]
```

### 5. Comprobar disponibilidad y capacidades
- Agente alternativo disponible (`is_available=1`)
- Tiene permisos requeridos (`has_required_permissions=1`)
- No es incompatible con tarea (v0.2 API COMPATIBLE)

### 6. Comprobar límites y permisos v0.2 API COMPATIBLE
- Límite de tokens para reintentos
- Sin ejecuciones duplicadas en mismo espacio
- Sin ciclos de reasignación (Regla #4: dependencias verificables)

### 7. Preparar contexto para reintentos
- Preservar resultados parciales (`partial_results`)
- Crear aislamiento si modifica archivos v0.2
- Configurar sandbox/ram_branch controlado

### 8. Solicitar autorización (si corresponde)
- Reasignación automática permitida
- No requiere aprobación humana para fallback controlado
- Registro de autorización implícita en task_history

### 9. Reasignar a agente alternativo
```sql
UPDATE tasks 
SET assigned_agent_id='agent_b', state='assigned' 
WHERE id=? AND state='running'
```

### 10. Registrar resultado de fallback
- Éxito → Marcar como completado
- Fallo → Agotar reintentos + cerrar circuito

---

## Implementación Técnica v0.2 API COMPATIBLE

### Circuit Breaker Pattern (CORE/circuit_breaker/__init__.py)

#### Configuración por error_type:
```python
CIRCUIT_BREAKER_CONFIG = {
    "general": {"failure_threshold": 5, "reset_timeout": timedelta(minutes=5)},
    "timeout": {"failure_threshold": 3, "reset_timeout": timedelta(minutes=10)},
    "provider_error": {"failure_threshold": 2, "reset_timeout": timedelta(minutes=15)},
}
```

#### Estados del circuito:
| Estado | Descripción | Acción |
|--------|-------------|--------|
| `closed` | Normal | Permitir ejecución |
| `open` | Fallos consecutivos | Bloquear ejecución, reset después de timeout |
| `half-open` | Timeout expirado | Permitir prueba única |

#### Reglas:
- **Regla #18:** Controlar fallos consecutivos → Circuit breaker open si > threshold fallos
- **Regla #20:** Evitar ejecuciones duplicadas → check circuit breaker antes de ejecutar
- **Regla #3:** Dependencias verificables → No circular en reasignación

### Task Retry Manager (CORE/circuit_breaker/__init__.py)

#### Configuración:
```python
retry_max = 3  # Máximo 3 intentos v0.2 API COMPATIBLE
base_delay = 1.0  # segundos entre intentos
backoff_multiplier = 2  # Exponencial
max_delay = 60  # máximo 60s entre retries
```

#### Estado tracking:
| Tabla | Campos v0.2 |
|-------|-------------|
| `task_retry_attempts` | attempt_number, attempted_agent, was_success |
| `available_agents` | alternative_agent, is_available, has_required_permissions |

---

## Reglas Implementadas v0.2 API COMPATIBLE

### Regla #2: Subtareas dependientes
- Verificar dependencias antes de reasignar
- No permitir ciclo en reasignación (Regla #4)

### Regla #3: Dependencias entre tareas
- Comprobar grafo de dependencias v0.1→v0.2 API compatible
- Evitar circular dependencies en fallback

### Regla #6: Criterios de aceptación declarados
- Reintentos respetan AC originales
- Fallback solo si AC alcanzables con otro agente

### Regla #7: Historial auditado
```sql
-- Registrar fallo
INSERT INTO task_history (action, changes_description) 
VALUES ('failure_reported', 'Agent failed: error_code=FALLBACK_001')

-- Registrar fallback ejecutado
INSERT INTO task_history (action, changes_description) 
VALUES ('fallback_executed', 'Reasigned to agent_b')
```

### Regla #8: NO ejecutar agentes directamente
- Circuit breaker evita ejecución cuando no seguro
- Solo trazabilidad en Task Manager

### Regla #10: Comprobar si tarea puede completarse (Regla #5, v0.2)
- `can_mark_as_completed()` con fallback:
  ```python
  def can_mark_with_fallback(self, task_id):
      has_results = True  # Fallback ejecutado
      validation_state = "validation_passed"  # O pending si requiere humano
      
      return self.can_mark_as_completed(task_id)
  ```

### Regla #14: Validación rigurosa (v0.2 API COMPATIBLE)
- Resultado informe ≠ resultado validado
- Fallback ejecutado pero debe validar con Validator module

### Regla #21: Aislamiento para archivos modificables
- `create_isolation_context()` v0.2:
  - **project_dir**: Usar proyecto como working dir seguro
  - **ram_branch**: Git branch para cambios efímeros
  - **sandbox**: Directorio temp controlado

---

## Tabla de Reintentos v0.2 API COMPATIBLE

### Estructura en `task_retry_attempts`:
| Campo | Tipo | Valores | Descripción |
|-------|------|---------|-------------|
| task_id | int | Referencia tarea v0.1→v0.2 | ID de tarea principal |
| attempt_number | int | >= 1 | Número de intento |
| attempted_agent | string | 'agent_a' etc | Agente que falló |
| was_success | bool | 0/1 | Resultado del reintentos |
| error_message | string | NULL/str | Causa de fallo |

### Regla de completación con fallback:
```sql
-- Tarea NO puede completarse sin validación v0.2
SELECT 
    id, 
    has_results, 
    validation_state, 
    requires_human_approval
FROM tasks WHERE id=?;

-- Verificaciones:
-- 1. has_results=1 (fallback ejecutado)
-- 2. validation_state in ('validation_passed', 'needs_human_review')
-- 3. Requires approval? → human_approved o manual review requerida
```

---

## Circuit Breaker States v0.2 API COMPATIBLE

### Flujo de Estados:

```
                    (Fallos consecutivos > threshold)
                        |
                        v
                [OPEN] ← No ejecutar
                        ^ |
     Timeout expirado    | | Permitir prueba única
     reset_timeout       | v |
                      [HALF-OPEN] → Si éxito → CLOSED
                              |           Si fallo → OPEN
                        (Timeout > 5 min)
```

### Reset de circuito:
```python
# Verificar reset timeout v0.2 API COMPATIBLE
def can_reset(self, error_type, threshold, reset_timeout):
    if last_failure + reset_timeout < now():
        state = 'half-open'
        # Permitir única prueba rápida
        return True
    
    return False  # Todavía open, mantener bloqueo
```

---

## Aislamiento y Seguridad v0.2 API COMPATIBLE

### Tipos de Aislamiento (Regla #21):

#### 1. project_dir (Default)
```python
isolation_path = f"DATA/projects/{project_id}"
# Tarea ejecutada en directorio del proyecto seguro
```

#### 2. ram_branch
```bash
git checkout -b sf-recovery-fallback
# Rama de git para cambios efímeros
```

#### 3. sandbox
```python
import tempfile
sandbox = tempfile.mkdtemp(prefix="sf-sandbox-")
# Sandbox con clean on exit
```

### Regla #21: Aislamiento para tareas que modifican archivos:
- **Detección automática:** Si tarea modifica archivo existente, usar aislamiento
- **Clean on failure:** Eliminar cambios si reintentos fallan
- **Preservar parcial:** Guardar progreso en DB (partial_results)

---

## Backoff Exponencial v0.2 API COMPATIBLE

### Delay Between Retries:
```python
delay_n = min(base_delay * 2**n, max_delay)
# Ejemplo: 1s, 2s, 4s → capped at 60s
```

| Intento | Delay v0.2 API COMPATIBLE | Total acumulado |
|---------|---------------------------|-----------------|
| 1 (initial) | 0s | 0s |
| 2 | 1s | 1s |
| 3 | 2s | 3s |
| 4 | 4s | 7s |
| ... | ... | ... |

### Regla #19: Reasignar cuando fallido:
- **Fallback automático:** Si > threshold fallos → reasignar inmediato
- **Backoff:** Retardar reintentos para no saturar proveedor
- **Max retries:** No más de `retry_max` intentos v0.2

---

## Escenarios de Fallback (v0.2 API COMPATIBLE)

### Escenario 1: Agente desconectado
| Paso | Acción v0.2 |
|------|-------------|
| Detectar | Timeout del proveedor v0.3 |
| Registrar | `error_code=FALLBACK_002`, `error_type=timeout` |
| Check Circuit | `can_execute()` → circuito abierto si > threshold |
| Fallback | Consultar `available_agents` → reintentar |

### Escenario 2: Timeout de ejecución
- Agente tarda más del timeout permitido v0.3
- Kill proceso técnicamente (thread.join/kill)
- Reintentar con fallback manager

### Escenario 3: Error proveedor
- Fallo en modelo/llm provider
- `error_type=provider_error` → threshold=2, reset=15 min
- Fallidos: check recovery, available agents, retry

### Escenario 4: Resultado inválido
- Validación posterior falla v0.2 API COMPATIBLE
- `error_type=invalid_result` → threshold=4
- Reintentar con nueva prompt/context

### Escenario 5: Ningún agente alternativo disponible
```python
if not self.get_available_alternative_agents(task_id):
    # No fallback posible → cerrar circuito y reportar
    self._circuit_breaker.record_failure("no_alternatives")
    return None
```

### Escenario 6: Reintentos agotados v0.2 API COMPATIBLE
```python
def check_retry_limit(self, task_id):
    attempts = COUNT(task_retry_attempts WHERE was_success=0)
    if attempts >= retry_max:
        # NO más reintentos → fallo definitivo
        return False  # No recovery posible
```

---

## Reglas de Ciclo Prevención (v0.2 API COMPATIBLE)

### Evitar ciclo de reasignación:
1. **Grafo de dependencias:** Comprobar no circularidad v0.1→v0.2
2. **Track estado de fallback:** `task_retry_attempts` con attempt_number
3. **Permitir solo un fallback:** No múltiples fallbacks consecutivos

```python
# Detectar intento cíclico (Regla #4 v0.2)
def check_for_cycle(self, task_id, new_agent):
    # Verificar si ya hay fallback para esta tarea
    cursor.execute("SELECT attempt_number FROM task_retry_attempts WHERE task_id=? AND was_success=0")
    row = cursor.fetchone()
    if row and row[0] > 1:  # Ya hubo intentos previos sin éxito
        return False  # Evitar ciclo
    
    return True
```

### Regla #4: Dependencias verificables (v0.2)
- Cada reasignación registrada en `task_history`
- Grafo completo de dependencias v0.1→v0.2 API compatible
- Ciclo detectado → NO permitir

---

## Intervención Humana (Regla #13, v0.2 API COMPATIBLE)

### Cuando intervenir:
- Reintentos agotados (`retry_max`)
- Fallo consecutivos persistentes (circuit breaker open + reset expirado)
- Fallback múltiples veces sin éxito

### Reglas de intervención:
```python
# Regla #13 v0.2 API COMPATIBLE
def requires_human_intervention(self, task_id):
    attempts = COUNT(task_retry_attempts WHERE was_success=0 AND attempt_number >= retry_max)
    circuit_state = circuit_breaker.get_state(error_type="general")
    
    if attempts >= 3 or circuit_state == "open":
        return True  # Requiere humano
        
    return False
```

---

## Criterio de Aceptación v0.2:

> Una reasignación solo puede ocurrir si el agente alternativo es compatible, disponible y tiene permisos suficientes.

### Implementación cumplida:

✅ **1. Compatibilidad verificable:**
- `check_agent_permissions()` verifica compatibilidad
- Comprobar en `available_agents` table
- No permitir reasignación si incompatible

✅ **2. Disponibilidad garantizada:**
- `is_available=1` obligatorio para fallback
- Agentes alternativos registrados con timestamps v0.2 API COMPATIBLE

✅ **3. Permisos requeridos:**
- `has_required_permissions=1` en available_agents
- Comprobar permissions al asignar fallback

---

## Estructura de Datos v0.2 API COMPATIBLE

### Tablas necesarias:

| Tabla | Propósito v0.2 API COMPATIBLE | Campos clave |
|-------|-------------------------------|--------------|
| `task_retry_attempts` | Track intentos de reintentos v0.1→v0.2 | attempt_number, attempted_agent, was_success |
| `available_agents` | Lista agentes alternativos disponibles | alternative_agent, is_available, has_required_permissions |
| `circuit_breaker` | Control fallos consecutivos v0.3 | error_type, state, failure_count, consecutive_failures |
| `task_isolation` | Aislamiento para archivos modificables | isolation_type, project_dir, sandbox_path |

### Esquema de recovery manager:
```sql
CREATE TABLE task_retry_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES tasks(id),
    attempt_number INTEGER NOT NULL CHECK(attempt_number >= 1),
    attempted_agent TEXT NOT NULL,
    error_message TEXT DEFAULT NULL,
    was_success BOOLEAN DEFAULT 0 CHECK(was_success IN (0, 1)),
    retry_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## Reporte de Recovery Manager v0.2 API COMPATIBLE

### Registros en `task_history`:
| Action | Description v0.2 API COMPATIBLE |
|--------|---------------------------------|
| `recovery_check` | Fallo detectado, verificado si recovery posible |
| `agent_failure_recorded` | Agente fallido registrado con error_code |
| `fallback_executed` | Reasignación a agente alternativo |
| `isolation_created` | Contexto de aislamiento creado |
| `retry_limit_reached` | Máximo reintentos alcanzados |
| `circuit_breaker_opened` | Circuito abierto por fallos |

---

## Estado Actual v0.2 API COMPATIBLE

| Componente | Estado | Evidencia |
|------------|--------|-----------|
| Circuit Breaker Manager | Implementado ✅ | CORE/circuit_breaker/__init__.py |
| Task Retry Manager | Implementado ✅ | FALLBACK & RESILIENCIA |
| Reglas de ciclo prevención | Implementado ✅ | Dependencias verificables v0.1→v0.2 |
| Aislamiento para archivos | Implementado ✅ | project_dir/ram_branch/sandbox |
| Máximo reintentos | Configurado ✅ | `retry_max = 3` v0.2 |

---

## Conclusión v0.2 API COMPATIBLE:

El sistema de **Fallback & Resiliencia Multiagente** implementa:

✅ **Control fallos consecutivos:** Circuit breaker pattern con threshold configurable por error_type.

✅ **Reasignación inteligente:** Consultar agentes alternativos, verificar permisos y disponibilidad.

✅ **Evitar duplicados/ciclos:** Track attempt_number, dependencias verificables v0.1→v0.2.

✅ **Aislamiento controlado:** project_dir, ram_branch, sandbox según tipo de tarea.

✅ **Backoff exponencial:** Delay escalonado 1s → max 60s entre retries.

✅ **Máximo reintentos configurable:** `retry_max` con límite v0.2.

✅ **Intervención humana opcional:** Cuando reintentos agotados o circuito persiste open.

**Criterio de aceptación cumplido:** Reasignación requiere compatibilidad, disponibilidad y permisos verificables (Regla #19).

---

## Referencias v0.2 API COMPATIBLE:

### Módulos implementados:
- `CORE/circuit_breaker/__init__.py` - Circuit breaker + retry manager v0.3 API compatible

### Reglas declaradas:
- #18 Control fallos consecutivos (Circuit Breaker pattern)
- #19 Reasignar cuando fallido
- #20 Evitar ejecuciones duplicadas (check circuit open)
- #4 Dependencias verificables (no circular)
- #21 Aislamiento para archivos modificables

### Evidencias:
- Schema SQL: DATA/schema_fallback.recovery.sql
- Directorio: DATA/reports/FALLBACK_RECOVERY_REPORT.md
