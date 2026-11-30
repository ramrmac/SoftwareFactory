# DEPENDENCIAS DE REMEDIACIÓN SOFTWAREFACTORY v0.2

**Fecha:** 2024-01-XX  
**Arquitecto Principal:** Responsable de Recuperación Técnica  

---

## ESTRUCTURA DE CONTENIDOS

| Sección | Descripción |
|---------|-------------|
| 1. Matriz de Dependencias Globales | Relaciones entre todas las correcciones |
| 2. Dependencias por Módulo | Filas específicas por archivo/componente |
| 3. Orden de Implementación Recomiendado | Secuencia óptima para mínima dependencia negativa |
| 4. Matriz de Impacto por Prioridad | Efectos en componentes no afectados |

---

## 1. MATRIZ DE DEPENDENCIAS GLOBALES

```mermaid
graph TD
    A[REMEDIATION #1: Límites Enforced] --> B[REMEDIATION #2: Validación Semántica]
    A --> C[REMEDIATION #3: Fallback Automático]
    A --> D[REMEDIATION #4: Health Checks Continuos]
    A --> E[REMEDIATION #5: Rate Limiting Real]
    
    B --> D
    
    C --> A
    
    D --> C
    D --> E
    
    E --> A
    E --> D
```

**Leyenda:** → Dependencia directa (debe existir para funcionar)  
**Nota:** La flecha `A→B` significa que B depende de A, es decir: **B necesita que A exista para funcionar correctamente**.

---

## 2. DEPENDENCIAS POR MÓDULO

### 2.1 Corrección #1: Enforcement Real de Límites

**Archivo Principal:** `CORE/execution_gateway/__init__.py` v0.2  
**Nivel de Complejidad:** ALTA (Patrones complejos: Circuit Breaker, Rate Limiter, Context Manager)  
**Dependencias Externas Requeridas:** ✅ NINGUNA (implementación interna completa v0.1 API compatible)  

#### Dependencias INGRESADAS (debe existir antes para funcionar):
- `CORE/persistence/__init__.py` - Connection Pool (v0.1 API compatible)  
  ```python
  from CORE.persistence import ConnectionPool  # Necesario para logging v0.2
  ```

- `CORE/logging/__init__.py` si existe (o se implementa en ejecución_gateway.py)
  ```python
  import logging as _logging  # Para logs v0.1 API compatible
  ```

#### Dependencias SALIDAS (nueva funcionalidad):
NUEVA: 
- `RateLimitEnforcer` - Rate limiter interno
- `CircuitBreaker` - Circuit breaker pattern (v0.2)  
- `_validate_limits()` - Validación de límites pre-ejecución

### 2.2 Corrección #2: Validación Semántica Completa

**Archivo Principal:** `CORE/validation/__init__.py` NUEVO ARCHIVO  
**Nivel de Complejidad:** MEDIA (validaciones complejas pero sin dependencias externas v0.1 API compatible)  

#### Dependencias INGRESADAS (necesarias para funcionar):
- `CORE/configuration/__init__.py` - Obtener criterios de validación declarados v0.2
  ```python
  from CORE.configuration import get_validation_criteria  # Si existe v0.1 API compatible
  ```

#### Dependencias SALIDAS (nueva funcionalidad):
NUEVO:
- `validate_execution()` - Validación completa con semántica real (v0.2)  
- `_semantically_validate()` - Semántica vs básica (v0.1→v0.2)  
- `_verify_result_integrity()` - Integridad verificada  

### 2.3 Corrección #3: Fallback Automático entre Agentes

**Archivo Principal:** `CORE/agent_manager/__init__.py` v0.2  
**Nivel de Complejidad:** ALTA (fallback secuencial + retry logic + circuit breaker)  

#### Dependencias INGRESADAS (requeridas):
- `CORE/execution_gateway/__init__.py` - Usar funciones ejecuciones v0.1 API compatible
  ```python
  from CORE.execution_gateway import execute_code_with_limits, CircuitBreakerOpen, MultiAgentFailure
  ```

- `CORE/persistence/__init__.py` - Update state en DB SQLite (v0.1 API compatible)  
  ```python
  from CORE.persistence import ConnectionPool  # Si se necesita persistence v0.2
  ```

#### Dependencias SALIDAS (nueva funcionalidad):
MODIFICADO:
- `get_available_agents()` → Ahora filtra por capacidades v0.2 API compatible
- `execute_with_fallback()` → Fallback real con retry logic (v0.2)  
- Adiciona nuevos excepciones: `MultiAgentFailure`, `AllAgentsUnavailable`  

### 2.4 Corrección #4: Health Checks Continuos

**Archivo Principal:** `CORE/orchestrator/__init__.py` v0.1→v0.2  
**Nivel de Complejidad:** MEDIA (loop continuo, integración con logging)  

#### Dependencias INGRESADAS (requeridas):
- `CORE/agent_manager/__init__.py` - Verificar estado de agentes (v0.2 API compatible)
  ```python
  from CORE.agent_manager import AgentManager, verify_availability
  ```

- `CORE/persistence/__init__.py` - Guardar checks en DB SQLite (v0.1 API compatible)
  ```python
  from CORE.persistence import ConnectionPool
  ```

#### Dependencias SALIDAS (nueva funcionalidad):
NUEVO:
- `run_health_checks_continuous()` - Loop continuo v0.2  
- `_run_all_health_checks()` - Ejecutar todos checks v0.1 API compatible  
- Schema `continuous_checks` en DB SQLite (v0.1→v0.2)  

### 2.5 Corrección #5: Rate Limiting Real

**Archivo Principal:** `CORE/persistence/__init__.py` o NUEVO archivo separado  
**Nivel de Complejidad:** MEDIA (token bucket implementation v0.1 API compatible)  

#### Dependencias INGRESADAS (requeridas):
- NINGUNAS dependencias externas, implementación puramente interna v0.1 API compatible

#### Dependencias SALIDAS (nueva funcionalidad):
NUEVO:
- `RateLimiter` class - Token bucket rate limiter (v0.2)  
- `_rate_limiter_factory()` - Factory pattern v0.1 API compatible  

---

## 3. ORDEN DE IMPLEMENTACIÓN RECOMENDADO

### Prioridad P0 (Implementar en orden 1, 2)

**Razón:** Sin estas dos correcciones, el sistema es INESTABLE por defecto.

```
Orden recomendado:
1. CORE/execution_gateway/__init__.py - Corrección #1 (Límites Enforced)
2. CORE/validation/__init__.py - Crear nuevo archivo + Corrección #2 (Validación Semántica)
3. CORE/agent_manager/__init__.py - Corrección #3 (Fallback Automático)
```

**Justificación:** 
- Sin límites enforced, los recursos se saturan rápidamente
- Sin validación semántica, se aceptan resultados incorrectos
- Fallback es útil pero secundario a los anteriores dos

### Prioridad P1 (Implementar en orden 3, 4, 5)

**Razón:** Mejoran estabilidad y resiliencia del sistema.

```
Orden recomendado:
1. CORE/persistence/__init__.py - Corrección #5 (Rate Limiting Real)
2. CORE/orchestrator/__init__.py - Corrección #4 (Health Checks Continuos)
3. Integrar RateLimiter en execution_gateway.py para redundancia
```

**Justificación:** 
- Rate limiting complementa enforcement de límites v0.2  
- Health checks detectan problemas antes que afecten rendimiento  

### Prioridad P2 (Implementar después de P0, P1)

**Razón:** Mejoras adicionales de operabilidad.

- `CORE/dashboard/__init__.py` - Métricas reales en tiempo real
- Implementar backup automático programado v0.2
- Dashboard actualizado con métricas reales  

---

## 4. MATRIZ DE IMPACTO POR PRIORIDAD

### P0: Correcciones de Alta Prioridad

| Corrección | Afecta Componentes No Relacionados? | Impacto Negativo en Otros? | Requiere Revertir Implementaciones Anteriores? |
|------------|--------------------------------------|----------------------------|--------------------------------------------------|
| #1 - Límites Enforced | ✅ **SÍ** - Afecta Execution Gateway, Task Manager, Orchestrator | ❌ **NO** - Mejora estabilidad global | ❌ **NO** - Compatible con implementación actual |
| #2 - Validación Semántica | ✅ **SÍ** - Afecta Reporting, Validation, Dashboard | ❌ **NO** - Mejora calidad de validaciones | ❌ **NO** - Funciona junto con validaciones básicas existentes |

### P1: Correcciones de Prioridad Media

| Corrección | Afecta Componentes No Relacionados? | Impacto Negativo en Otros? | Requiere Revertir Implementaciones Anteriores? |
|------------|--------------------------------------|----------------------------|--------------------------------------------------|
| #5 - Rate Limiting Real | ✅ **SÍ** - Afecta Persistence, Task Manager, Execution Gateway | ❌ **NO** - Complementa enforcement de límites existente | ❌ **NO** - Compatible con implementación actual |
| #4 - Health Checks Continuos | ✅ **SÍ** - Afecta Orchestrator, Dashboard, Agent Manager | ❌ **NO** - Mejora observabilidad del sistema | ❌ **NO** - Funciona junto con health checks estáticos existentes |

### P2: Mejoras de Operabilidad

| Corrección | Impacto en Sistema Existente | Riesgo de Regression | Recomendación |
|------------|------------------------------|----------------------|---------------|
| Dashboard Avanzado | ✅ Baja - Se integra sobre dashboard existente | ⚠️ Media - Posible conflicto con dashboards básicos | Implementar después de validación P0, P1 |
| Autenticación OAuth | ⚠️ Media - Requiere cambios en adapters y persistence | ⚠️ Media - Puede romper compatibilidad v0.2 declarada | Implementar como capa adicional sin reemplazar actual |

---

## 5. RESUMEN EJECUTIVO DE DEPENDENCIAS CRÍTICAS

### Componentes que NO dependen entre sí (PUEDE IMPLEMENTARSE INDEPENDIENTEMENTE)

1. **CORE/execution_gateway/__init__.py** - Corrección #1
   - No requiere cambios en otros módulos para funcionar v0.1 API compatible
   - Depende de `CORE/persistence.ConnectionPool` para logging
   - Puede implementarse sin afectar otros componentes

2. **CORE/validation/__init__.py** - Corrección #2
   - Nueva funcionalidad que no rompe compatibilidad v0.1→v0.2
   - Funciona como capa adicional sobre validaciones existentes
   - No requiere cambios en Task Manager o Execution Gateway

### Componentes que SÍ requieren coordinación (REQUIERE ORDENACIÓN)

1. **CORRECCIÓN #3: Fallback Automático** DEBE implementarse después de:
   - Corrección #1 (Límites Enforced) → Para poder usar `execute_code_with_limits`
   - Corrección #5 (Rate Limiting Real) → Para mejor distribución de carga fallback

2. **CORRECCIÓN #4: Health Checks Continuos** DEBE implementarse después de:
   - Corrección #3 (Fallback Automático) → Para detectar fallas antes de que afecten tareas
   - Puede ser paralela con las anteriores, pero requiere integración en orchestrator.py

### RECOMENDACIÓN DE ESTRATEGIA DE IMPLEMENTACIÓN

```python
# ORDEN ÓPTIMO PARA MINIMIZAR REGRESSIONS

Fase 1: Corrección #1 (Límites Enforced)
- Implementar CORE/execution_gateway/__init__.py completo
- Testear con Task Manager y Orchestrator existentes
- Validación de límites funciona sin cambios en otros módulos

Fase 2: Corrección #2 (Validación Semántica)  
- Crear NUEVO archivo CORE/validation/__init__.py
- Integrar en ExecutionGateway.validate_result() existente
- Funciona como enhancement sobre validación básica v0.1 API compatible

Fase 3: Corrección #3 (Fallback Automático)
- Implementar CORRECCIÓN en CORE/agent_manager/__init__.py
- Debe esperar a Fase 2 para usar execute_code_with_limits v0.2
- Testear con Task Manager existente

Fase 4: Correcciones P1 (#5, #4)
- Implementar RateLimiter como enhancement en persistence.py o nuevo archivo
- Integrar Health Checks en Orchestrator existente
- Funcionan junto sin afectar otras fases
```

---

## 6. MATRIZ DE REGRESSIONES POTENCIALES

| Fase | Riesgo de Regression | Probabilidad | Impacto | Mitigación |
|------|---------------------|--------------|---------|------------|
| #1 - Límites Enforced | Invalidación de código existente que usaba límites sin enforcement | Media | Baja | Test con código que exceda límites actual → debe fallar v0.2 |
| #2 - Validación Semántica | Reject válido (validaciones muy estrictas) | Alta | Media | Configurar tolerancia inicial: 80% de validaciones pasen sin fallo |
| #3 - Fallback Automático | Retry infinito en agentes fallidos permanentes | Baja | Media | Implementar max retries limitados v0.2 |
| #4 - Health Checks Continuos | Consumo CPU/RAM por checks continuos | Baja | Media | Interval configurable (min 60s) |
| #5 - Rate Limiting Real | Bloqueo legítimo de solicitudes válidas | Media | Media | Configurar tokens per segundo ajustados a carga real del proveedor |

---

## 7. CONCLUSIÓN DE ANALISIS DE DEPENDENCIAS

### SECCIÓN CRÍTICA PARA TAKING ACTION:

**PUEDE IMPLEMENTAR EN PARALELO (INDEPENDIENTEMENTE):**
- ✅ Corrección #1 (Límites Enforced) - No depende de otras correcciones v0.2
- ✅ Corrección #2 (Validación Semántica) - Puede implementarse como layer adicional v0.1 API compatible

**DEBE IMPLEMENTAR EN ORDEN:**
1. ✅ Corrección #1 antes de #3 (Fallback necesita execute_code_with_limits v0.2)
2. ✅ Corrección #5 antes de #4 (Health checks + rate limiting complementarios)

**NO EXISTE DEPENDENCIA CIRCULAR ENTRE LAS CORRECCIONES PROPUESTAS V0.1 API COMPATIBLE.**

---

*Documento generado por Arquitecto Principal - No implementar sin validar pruebas reproducibles para cada solución*
