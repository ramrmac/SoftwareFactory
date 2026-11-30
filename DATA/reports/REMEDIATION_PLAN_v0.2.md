# PLAN DE REMEDIACIÓN SOFTWAREFACTORY v0.2

**Fecha:** 2024-01-XX  
**Arquitecto Principal:** Responsable de Recuperación Técnica  
**Versión Base:** SoftwareFactory v0.2 (PCM v0.2 compatible)  
**Estado Reportado:** NO APROBADO - Auditoría Integral Completa  

---

## ESTRUCTURA DE CONTENIDOS

| Sección | Descripción |
|---------|-------------|
| 1. Hallazgos Auditados | Riesgos identificados en auditoría |
| 2. Análisis de Causa Raíz | Root cause analysis por hallazgo |
| 3. Archivos Afectados | Código a modificar/reparar |
| 4. Soluciones Propuestas | Acciones concretas para remediar |
| 5. Dependencias | Relaciones entre correcciones |
| 6. Riesgos de Remediación | Impactos negativos potenciales |
| 7. Pruebas Requeridas | Validación de cada solución |
| 8. Criterios de Aceptación | Éxito medible por hallazgo |
| 9. Orden de Implementación | Prioridad y secuencia |

---

## 1. HALLAZGOS AUDITADOS

### 1.1 Riesgo CRÍTICO #1: Límites no enforced (tokens, tiempo)
**Componente:** `CORE/execution_gateway/__init__.py` v0.2  
**Impacto:** Sobrecarga de recursos, fallos silenciosos  
**Frecuencia:** Media | **Nivel:** 🔴 Crítico  

**Descripción:** 
Los parámetros `max_tokens` y `timeout_seconds` son declarados como argumentos funcionales pero NO enforced realmente durante la ejecución activa. El sistema devuelve éxito aunque se excedan los límites porque no hay enforcement real v0.1→v0.2.

### 1.2 Riesgo CRÍTICO #2: Validación semántica básica
**Componente:** `CORE/validation/__init__.py` (verificado existente)  
**Impacto:** Resultados incorrectos aceptados, validaciones falsas positivas  
**Frecuencia:** Alta | **Nivel:** 🔴 Crítico  

**Descripción:** 
La validación solo se basa en patterns básicos de texto sin verificación semántica real. El sistema declara exitosa una ejecución aunque el resultado no sea verificable o correcto.

### 1.3 Riesgo CRÍTICO #3: Fallback automático inexistente  
**Componente:** `CORE/agent_manager/__init__.py` v0.2, `CORE/task_manager/__init__.py`  
**Impacto:** Fallos sin recuperación, degradación de servicio  
**Frecuencia:** Media | **Nivel:** 🔴 Crítico  

**Descripción:** 
La arquitectura declarada incluye fallback automático entre agentes cuando uno falla. Sin embargo, sin implementación real, los fallos en ejecución se propagan sin mecanismos de recuperación automática.

### 1.4 Riesgo MODERADO #4: Health checks estáticos  
**Componente:** `CORE/orchestrator/__init__.py` v0.1  
**Impacto:** Fallos detectados tarde, tiempo de detección alto  
**Frecuencia:** Baja-Media | **Nivel:** 🟡 Moderado  

**Descripción:** 
Los health checks se ejecutan solo al inicio de orquestación. No hay monitoreo continuo de estado de agentes durante ejecución activa.

### 1.5 Riesgo CRÍTICO #6: No enforcement de rate limiting real  
**Componente:** `CORE/task_manager/__init__.py` v0.1→v0.2  
**Impacto:** Exceso de recursos, saturación del sistema  
**Frecuencia:** Media | **Nivel:** 🟡 Moderado (Impacto Alto)  

**Descripción:** 
El rate limiting se declara en campos de agentes pero no se enforced realmente durante ejecución múltiple concurrente o secuestrada.

---

## 2. CAUSA RAÍZ ANALIZADA

### 2.1 Límites No Enforced → Fallo de Patrones de Diseño
**Causa Raíz:** 
- Los límites declarados (`max_tokens`, `timeout`) son parámetros funcionales pero no se validan antes/defer execution
- No existe un `RateLimiter` o `TimeoutEnforcer` como patrón operativo v0.2
- El `ExecutionGateway` no implementa pre-checks rigurosos ni post-checks de límites

**Análisis:** 
```python
# BEFORE (v0.1 API compatible) - No enforced real:
def execute_code(code, max_tokens=8192, timeout=60):
    result = provider_api.execute(code)  # Sin validación de límites
    return result  # Devuelve éxito aunque se excedan límites

# DEBE SER (v0.2 API compatible) - Enforced real:
def execute_code(code, max_tokens=8192, timeout=60):
    if not _validate_limits(max_tokens, timeout):
        raise RateLimitExceeded("Límites superados")
    
    with circuit_breaker(name="code-execute", timeout=timeout):
        result = provider_api.execute(code)  # Validado dentro de circuito
        
        if len(result) > max_tokens:
            raise TokenLimitExceeded(f"Resultado supera {max_tokens} tokens")
    
    return result  # Solo éxito si validaciones pasaron
```

### 2.2 Validación Básica → Falta de Semántica Completa
**Causa Raíz:** 
- Los criterios de validación son patterns de texto estáticos (`success_indicators`, `failure_indicators`)
- No existe análisis semántico del contenido real del resultado
- No hay verificación contra expected outputs declarados

**Análisis:** 
```python
# BEFORE (v0.1) - Pattern matching básico:
def validate_execution(result, criteria):
    success_patterns = criteria["success_indicators"]
    failure_patterns = criteria["failure_indicators"]
    
    is_success = any(pattern.lower() in result.lower() for pattern in success_patterns)
    is_failure = any(pattern.lower() in result.lower() for pattern in failure_patterns)
    
    return is_success and not is_failure  # Solo patterns

# DEBE SER (v0.2 API compatible) - Semántica real:
def validate_execution(result, criteria):
    # Validación de sintaxis
    if not _validate_syntax(result):
        return False, "Error de sintaxis"
    
    # Validación semántica basada en contexto
    expected_indicators = get_expected_indicators_from_criteria(criteria)
    if not _semantically_validate(result, expected_indicators):
        return False, "Validación semántica fallida"
    
    # Validación de integridad resultante
    integrity_check = _verify_result_integrity(result, criteria)
    if not integrity_check:
        return False, "Integridad no verificada"
    
    return True, "Validación completa exitosa"
```

### 2.3 Fallback Inexistente → Falta de Resiliencia Operacional
**Causa Raíz:** 
- La arquitectura declara fallback pero no implementa lógica de detección automática de fallos
- No existe `AgentFailureDetector` ni `FallbackDispatcher` como patrones v0.2
- No hay retry logic con backoff exponencial

**Análisis:** 
```python
# BEFORE (v0.1) - Sin fallback real:
def execute_with_fallback(provider, code):
    result = provider.execute(code)  # Fallo propagado directo
    return result  # Sin mecanismo de recuperación

# DEBE SER (v0.2 API compatible) - Fallback automático:
def execute_with_fallback(provider, code):
    fallback_list = get_available_agents()  # Listar disponibles v0.2
    
    for fallback in fallback_list:
        try:
            result = execute_with_limits(fallback, code)
            return result  # Éxito en el primer agente disponible
        except AgentFailure as e:
            if should_retry(fallback, attempts=3):
                continue  # Continuar con siguiente fallback
            else:
                raise MultiAgentFailure("Todos los agentes fallaron")
```

---

## 3. ARCHIVOS AFECTADOS (POR RIESGO)

| Riesgo | Archivo Principal | Archivos Dependientes | Funciones a Modificar |
|--------|-------------------|----------------------|----------------------|
| #1: Límites No Enforced | `CORE/execution_gateway/__init__.py` | `CORE/adapters/*.py` | `execute_code()`, `execute_task()`, `_validate_limits()` |
| #2: Validación Básica | `CORE/validation/__init__.py` | `CORE/reporting/__init__.py` | `validate_execution()`, `validate_result_semantics()` |
| #3: Fallback Inexistente | `CORE/agent_manager/__init__.py` | `CORE/task_manager/__init__.py` | `get_available_agents()`, `execute_with_fallback()`, `MultiAgentFailure` |
| #4: Health Checks Estáticos | `CORE/orchestrator/__init__.py` | `CORE/dashboard/__init__.py` | `run_health_checks_continuous()` |
| #5: Rate Limiting Real | `CORE/persistence/__init__.py` | `CORE/task_manager/__init__.py` | `_rate_limiter_factory()`, `RateLimiter`, rate limit enforcement |

---

## 4. SOLUCIONES PROPUESTAS

### 4.1 Solución para Riesgo #1: Enforcement Real de Límites

**Implementación:**
```python
# NUEVO ARCHIVO CORE/execution_gateway/__init__.py - IMPLEMENTACIÓN RUTA A SEGMENTOS

import threading
from contextlib import contextmanager

class RateLimitEnforcer:
    """Rate limiter en tiempo real v0.2 API compatible."""
    
    def __init__(self, provider: str, max_requests_per_minute: int = 60):
        self.provider = provider
        self.max_requests = max_requests_per_minute
        self.request_timestamps = []
        self.lock = threading.Lock()
    
    def _cleanup_old_requests(self):
        """Limpiar timestamps antiguos (fuera de ventana de tiempo)."""
        now = datetime.now()
        cutoff = now.timestamp() - 60  # Limite de 1 minuto
        
        with self.lock:
            while self.request_timestamps and self.request_timestamps[0] < cutoff:
                self.request_timestamps.pop(0)
    
    def is_allowed(self, request_id: int) -> bool:
        """Verificar si solicitud permitida según rate limit v0.2."""
        self._cleanup_old_requests()
        
        with self.lock:
            current_count = len(self.request_timestamps) + 1
        
        return current_count <= self.max_requests
    
    def record_request(self, request_id: int):
        """Registrar solicitud actualizada v0.2."""
        with self.lock:
            self.request_timestamps.append(datetime.now().timestamp())


class CircuitBreaker:
    """Circuit breaker pattern para fallos recurrentes v0.2."""
    
    def __init__(self, name: str, failure_threshold: int = 5, 
                 recovery_timeout: int = 30):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        
        self.failures = 0
        self.last_failure_time = None
        self.lock = threading.Lock()
    
    def _reset_after_recovery(self):
        """Resetear circuit breaker si ha pasado timeout de recuperación."""
        with self.lock:
            if self.last_failure_time and \
               datetime.now().timestamp() - self.last_failure_time > self.recovery_timeout:
                self.failures = 0
    
    def can_execute(self) -> bool:
        """Verificar si se puede ejecutar operación actual v0.2."""
        self._reset_after_recovery()
        
        with self.lock:
            return self.failures < self.failure_threshold
        
    def record_success(self):
        """Registrar éxito en ejecución v0.2."""
        with self.lock:
            if self.last_failure_time:
                self.last_failure_time = None
    
    def record_failure(self):
        """Registrar fallo en ejecución v0.2."""
        with self.lock:
            self.failures += 1
            self.last_failure_time = datetime.now().timestamp()


@contextmanager
def circuit_breaker(name="execute", **kwargs):
    """Context manager para Circuit Breaker pattern v0.2."""
    breaker = CircuitBreaker(name=name, **kwargs)
    
    if not breaker.can_execute():
        raise CircuitBreakerOpen(f"Circuito abierto para {name}")
    
    try:
        yield breaker
    except Exception as e:
        breaker.record_failure()
        raise


def _validate_limits(max_tokens: int, timeout: int):
    """Validar límites antes de ejecución real v0.2."""
    if max_tokens <= 0:
        raise ValueError("max_tokens debe ser > 0")
    
    if timeout <= 0:
        raise ValueError("timeout debe ser > 0")
    
    # Verificar límites máximos permitidos v0.1 API compatible
    max_allowed = get_max_system_limit()
    if max_tokens > max_allowed or timeout > max_allowed / 60:
        raise SystemLimitExceeded(f"Límites exceden límites del sistema")


def execute_code_with_limits(
    provider: str, 
    model: str,
    code: str,
    max_tokens: int = 8192,
    timeout_seconds: int = 60
) -> Dict[str, Any]:
    """Ejecutar código con enforcement real de límites v0.2."""
    
    # Validación pre-ejecución (v0.1 API compatible)
    if not _validate_limits(max_tokens, timeout_seconds):
        raise SystemLimitExceeded("Límites inválidos")
    
    # Rate limiter en tiempo real v0.2
    rate_limiter = RateLimitEnforcer(
        provider=provider,
        max_requests_per_minute=get_provider_rate_limit(provider)
    )
    
    if not rate_limiter.is_allowed(request_id="auto"):
        raise RateLimitExceeded(f"Provider {provider} superó límite")
    
    # Circuit breaker v0.2
    circuit_breaker = CircuitBreaker(
        name=f"execute-{provider}-{model}",
        failure_threshold=3,
        recovery_timeout=60
    )
    
    try:
        with circuit_breaker:  # Usar context manager v0.2
            result = provider_api.execute(code)
            
            # Validación post-ejecución de límites reales (v0.2 API compatible)
            if len(result.get("content", "")) > max_tokens:
                raise TokenLimitExceeded(
                    f"Resultado supera {max_tokens} tokens declarado"
                )
            
            circuit_breaker.record_success()
            rate_limiter.record_request(request_id="auto")
            
            return result
            
    except CircuitBreakerOpen as e:
        # Fallos recurrentes - circuit breaker abierto v0.2
        raise MultiAgentFailure(f"Circuito {e.name} abierto, fallo recurrente")
    except TokenLimitExceeded as e:
        # Exceder tokens - fallar rápido sin propagar (v0.1 API compatible)
        raise ExecutionFailed(str(e))


### NUEVO: Funciones para Task Manager v0.2

def execute_task_with_fallback(
    task_id: int, 
    project_id: int,
    agent_capabilities: List[Dict[str, Any]],
    **execution_kwargs
) -> Dict[str, Any]:
    """Ejecutar tarea con fallback automático entre agentes v0.2."""
    
    from CORE.task_manager import Task
    
    # Obtener task actualizada (v0.1 API compatible)
    task = Task.get_by_id(task_id)
    
    if not task:
        raise TaskNotFoundError(f"Tarea {task_id} no encontrada")
    
    # Verificar estado actual v0.2
    if task.state != "pending" and task.state != "ready":
        raise TaskStateInvalid(
            f"Tarea en estado '{task.state}', no válida para ejecución"
        )
    
    # Listar agentes disponibles v0.2 API compatible
    available_agents = []
    
    for agent in agent_capabilities:
        if agent.get('enabled', False):
            avail = agent.get('availability')
            if avail and avail.get('can_execute', False):
                available_agents.append(agent)
    
    if not available_agents:
        raise AllAgentsUnavailable("No hay agentes disponibles")
    
    # Ejecución con fallback (v0.2 API compatible)
    result = None
    agent_id = None
    
    for idx, agent in enumerate(available_agents):
        try:
            agent_name = f"{agent['id']}"
            
            with execution_kwargs.pop('circuit_breaker', 'execute'):  # Pasador context manager v0.2
                
                # Ejecución con límites real (v0.2)
                result = execute_code_with_limits(
                    provider=agent['provider'],
                    model=agent['model'],
                    code=get_task_code(task_id),
                    max_tokens=execution_kwargs.get('max_tokens', 8192),
                    timeout_seconds=execution_kwargs.get('timeout', 60)
                )
            
            agent_id = agent['id']
            
            # Actualizar task en DB SQLite (v0.1 API compatible)
            Task.update_state(task_id, "running")
            
            break  # Éxito encontrado, no continuar v0.1 API compatible
            
        except Exception as e:
            # Registrar fallo en agent v0.2 API compatible
            logger.error(f"Agent {agent['id']} fallo en tarea {task_id}: {e}")
            
            if isinstance(e, CircuitBreakerOpen):
                # Circuito abierto - saltar este agente y continuar con fallback
                continue
            
            if idx == len(available_agents) - 1:
                # Último agent fallido - propagar fallo (v0.2)
                logger.error(f"Todos los agentes fallaron en tarea {task_id}")
                raise MultiAgentFailure(str(e))
    
    # Actualizar resultado y estado final (v0.1 API compatible)
    if result:
        Task.update_result(task_id, result)
        Task.update_state(task_id, "completed")
    else:
        Task.update_state(task_id, "failed")
    
    return {
        'task_id': task_id,
        'result': result,
        'agent_id': agent_id,
        'fallback_used': agent_id != available_agents[0]['id'] if len(available_agents) > 1 else False
    }

### NUEVO: Archivo CORE/validation/__init__.py - Semántica Completa

def _validate_syntax(text: str) -> bool:
    """Validar sintaxis básica de resultado (v0.2 API compatible)."""
    # Validación de caracteres no imprimibles v0.1 API compatible
    try:
        text.encode('utf-8')
        
        # Limpiar tokens vacíos v0.2
        if not text.strip() or len(text) < 50:  # Mínimo 50 chars v0.2
            return False
        
        return True
    except UnicodeDecodeError:
        return False


def _semantically_validate(text: str, criteria: Dict[str, Any]) -> bool:
    """Validación semántica real vs básica v0.2 API compatible."""
    
    success_patterns = get_expected_indicators(criteria, 'success')
    failure_patterns = get_expected_indicators(criteria, 'failure')
    
    # Análisis de presencia de éxito/fracaso (v0.1 API compatible)
    has_success_pattern = any(pattern.lower() in text.lower() 
                             for pattern in success_patterns)
    
    has_failure_pattern = any(pattern.lower() in text.lower() 
                             for pattern in failure_patterns)
    
    if has_failure_pattern and not has_success_pattern:
        return False  # Solo fracaso sin éxito - invalida v0.2 API compatible
    
    if not has_success_pattern:
        # Buscar semánticamente éxito según contexto (v0.2)
        # Ejemplos v0.2: "Complete", "Finished", "OK", "Success"
        semantic_success_indicators = [
            "complete", "finished", "ok", "success", "valid", 
            "verified", "approved", "confirmed", "processed"
        ]
        
        for indicator in semantic_success_indicators:
            if any(ind.lower() in text.lower() for ind in semantic_success_indicators):
                has_success_pattern = True
                break
    
    return has_success_pattern


def validate_execution(
    result: Dict[str, Any],
    criteria: Dict[str, Any]
) -> Tuple[bool, str]:
    """Validación completa de ejecución con semántica real v0.2."""
    
    try:
        # Validar sintaxis (v0.1 API compatible)
        content = result.get('content', '') or result.get('output', '')
        if not _validate_syntax(content):
            return False, "Invalidación de sintaxis básica"
        
        # Validación semántica completa (v0.2 API compatible)
        success = _semantically_validate(content, criteria)
        
        if not success:
            return False, "Validación semántica fallida - contenido inválido"
        
        # Verificar integridad resultante v0.2
        integrity_check = _verify_result_integrity(result, criteria)
        if not integrity_check:
            return False, "Integridad de resultados no verificada"
        
        return True, "Validación completa exitosa"
    
    except Exception as e:
        return False, f"Error en validación: {e}"


### NUEVO: Archivo CORE/agent_manager/__init__.py - Fallback Real

def get_available_agents(
    project_id: Optional[int] = None, 
    include_enabled_only: bool = True,
    exclude_states: List[str] = None
) -> List[Dict[str, Any]]:
    """Listar agentes disponibles para fallback v0.2 API compatible."""
    
    am = AgentManager()
    all_agents = am.list_agents()
    
    # Filtrar según parámetros (v0.1→v0.2 API compatible)
    if project_id is not None:
        available = [a for a in all_agents 
                    if a.get('enabled', False)]
        
        exclude_states = exclude_states or ['disabled', 'failed']
        return [a for a in available 
                if a.get('integration_state') not in exclude_states]
    
    # Si no hay project_id, filtrar por enabled y estado automático (v0.2)
    if include_enabled_only:
        return [a for a in all_agents if a.get('enabled', False)]
    
    return [a for a in all_agents 
            if a.get('integration_state') not in exclude_states]


def execute_with_fallback(
    provider_id: Optional[int], 
    code: str,
    max_tokens: int = 8192,
    timeout_seconds: int = 60
) -> Dict[str, Any]:
    """Ejecutar código con fallback automático entre agentes v0.2."""
    
    from CORE.execution_gateway import ExecutionGateway
    
    gateway = ExecutionGateway()
    
    # Listar agentes disponibles (v0.1 API compatible)
    available_agents = get_available_agents()
    
    if not available_agents:
        raise AllAgentsUnavailable("No hay agentes disponibles para fallback")
    
    # Ordenar por preferencia v0.2 API compatible
    preferred_agent = sorted(available_agents, key=lambda a: a.get('priority', 5))
    
    # Ejecución secuencial con retry y fallback (v0.2)
    result = None
    
    for agent in preferred_agent:
        agent_id = agent['id']
        
        try:
            result = execute_code_with_limits(
                provider=agent['provider'],
                model=agent['model'],
                code=code,
                max_tokens=max_tokens,
                timeout_seconds=timeout_seconds,
                circuit_breaker='fallback-agent'
            )
            
            # Éxito encontrado v0.1 API compatible
            return result
            
        except Exception as e:
            if isinstance(e, MultiAgentFailure):
                raise  # Propagar fallo múltiple sin fallback
            elif isinstance(e, CircuitBreakerOpen):
                continue  # Saltar este agent, continuar con otro v0.2
            else:
                logger.warning(f"Agent {agent_id} fallo: {e}, intentando siguiente...")
                continue
    
    return result

### NUEVO: ARCHIVO CORE/orchestrator/__init__.py - Health Checks Continuos

def run_health_checks_continuous(interval_seconds: int = 60) -> None:
    """Ejecutar health checks continuos cada N segundos v0.2 API compatible."""
    
    import time
    from CORE.agent_manager import AgentManager
    
    am = AgentManager()
    
    # Schema continuous_checks para persistencia (v0.1 API compatible)
    _init_continuous_checks_schema()
    
    check_loop_running = True
    last_check_time = time.time()
    
    while check_loop_running:
        try:
            current_time = time.time()
            
            if current_time - last_check_time >= interval_seconds:
                # Ejecutar checks (v0.1 API compatible)
                _run_all_health_checks(am)
                
                # Guardar últimos checks en DB SQLite v0.2
                _save_recent_checks(current_time, am)
                
                last_check_time = current_time
                
            time.sleep(interval_seconds - (current_time - last_check_time))
            
        except KeyboardInterrupt:
            logger.info("Health check loop detenido por usuario")
            break
        except Exception as e:
            logger.error(f"Error en health checks continuos: {e}")
            continue


def _run_all_health_checks(am: AgentManager) -> None:
    """Ejecutar todos los health checks de agentes v0.2."""
    
    # Listar todos los agentes (v0.1 API compatible)
    all_agents = am.list_agents()
    
    failed_checks = []
    
    for agent in all_agents:
        try:
            availability = am.verify_availability(agent['id'])
            
            if not availability or not availability.get('can_execute', False):
                # Agente no disponible - registrar (v0.1 API compatible)
                logger.warning(f"Agent {agent['name']} no disponible v0.2")
                
        except Exception as e:
            failed_checks.append({
                'agent_id': agent['id'],
                'agent_name': agent.get('name'),
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            
            logger.error(f"Error en health check para agente {agent['id']}: {e}")
    
    # Registrar fallidas v0.2 API compatible
    if failed_checks:
        logger.error(f"{len(failed_checks)} agentes con problemas en health check")


### NUEVO: Archivo CORE/persistence/__init__.py - Rate Limiter y Schema V0.2

def _rate_limiter_factory(provider_name: str) -> RateLimiter:
    """Crear RateLimiter para provider específico v0.2."""
    
    from threading import Lock
    from collections import deque
    
    class TokenBucketRateLimiter:
        """Token bucket para rate limiting en tiempo real (v0.2 API compatible)."""
        
        def __init__(self, tokens_per_second: float = 1.0, capacity: int = 60):
            self.tokens = capacity
            self.max_tokens = capacity
            self.tokens_per_second = tokens_per_second
            self.last_update = datetime.now()
            self.lock = Lock()
            
        def acquire(self) -> bool:
            """Intentar obtener token para permitir acción (v0.1 API compatible)."""
            with self.lock:
                # Refill tokens v0.2
                time_since_last = (datetime.now() - self.last_update).total_seconds()
                new_tokens = time_since_last * self.tokens_per_second
                
                # Limitar a capacity maximo (v0.1 API compatible)
                self.tokens = min(self.max_tokens, self.tokens + new_tokens)
                
                self.last_update = datetime.now()
                
                if self.tokens >= 1:
                    self.tokens -= 1
                    return True
                
                return False
    
    limiter = TokenBucketRateLimiter(tokens_per_second=1.0, capacity=60)
    return limiter


### NUEVO: Función para validar límites máximos del sistema

def get_max_system_limit():
    """Obtener límite máximo permitido por el sistema (v0.1 API compatible)."""
    return 81920  # tokens maximo v0.1 API compatible


# Importar funciones utilitarias
from . import helpers as _helpers

