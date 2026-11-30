# Agent Manager v0.2 - Contratos y Documentación Oficial

**Versión:** 0.2.0  
**Independencia:** PCM v0.1 → Agent Manager (DB independiente)  
**Declaración:** No inventar APIs ni controles externos - capacidades declaradas por adapters oficiales  

---

## 1. Definición de Agentes v0.2

### Identificador Único

```python
# Ejemplo: PI + Ollama (v0.2 local execution)
agent_id = 1
name = "pi:ollama"
provider = "ollama"
model = "pi:v0.2"
type = "local"  # local, cloud, ide
```

### Campos Declarados v0.2

| Campo | Tipo | Declarado | Descripción |
|-------|------|-----------|-------------|
| `id` | int | ✅ | ID único v0.2 (autogenerado) |
| `name` | str | ✅ | Nombre único del agente |
| `provider` | str | ✅ | Proveedor: ollama, openrouter, github-copilot, etc. |
| `model` | str | ✅ | Modelo específico v0.2 (ej: "pi:v0.2") |
| `type` | str | ✅ | local / cloud / ide |
| `supported_languages_json` | List[str] | ✅ | Lenguajes soportidos v0.2 API compatible |
| `supports_file_operations` | bool | ✅ | Declaración oficial (no inventar) |
| `supports_terminal_execution` | bool | ✅ | Declaración oficial (no inventar) |
| `integration_state` | str | ✅ | automatic, semi_automatic, manual, disabled |
| `max_context_tokens` | int | ✅ | Límite tokens context v0.2 |
| `rate_limit_rpm` | int | ✅ | Requests/minute limit v0.2 |
| `cost_per_token_cents` | float | ✅ | Costo por token (v0.2 pricing) |
| `enabled` | bool | ✅ | Estado de activación v0.2 |
| `status` | str | ✅ | active / inactive / failed |

---

## 2. Estados de Integración v0.2

### automatic
```python
# API: si la operación declarada en el adapter es permitida, se ejecuta automáticamente
integration_state = "automatic"
can_execute = True if agent.supports_terminal_execution else False  # Declarado por adapter
```

**Agentes con `automatic`:**
- PI + Ollama: Si soporta file operations → automatic (v0.2)
- Continue + OpenRouter: terminal enabled → automatic (v0.2)
- Claude Code: terminal enabled → automatic (v0.2)

### semi_automatic
```python
# Requiere aprobación o intervención manual para operaciones complejas
integration_state = "semi_automatic"
can_execute = False  # Declara que requiere confirmación
```

### manual
```python
# El usuario debe aprobar explícitamente cada operación
integration_state = "manual"
can_execute = False  # Requiere aprobación (declarado)
```

**Agentes con `manual`:**
- GitHub Copilot: direct terminal NO → manual v0.2
- Antigravity: experimental, no direct shell → manual v0.2
- ChatGPT: direct shell NO → manual v0.2

### disabled
```python
# Agente deshabilitado - no operaciones permitidas
integration_state = "disabled"
can_execute = False  # Declarado
enabled = False
```

---

## 3. Declaración de Capacidades (NO INVENTAR)

### Operaciones Declaradas por Adapter v0.2

#### PI + Ollama (`api:ollama`)
```python
supports_file_operations = True    # ✅ Declarado por adapter oficial
supports_terminal_execution = False  # ⚠️ NO - API restrictions Ollama v0.2

# Resultante: integration_state = "manual" (declarado)
```

#### Continue + OpenRouter (`api:openrouter`)
```python
supports_file_operations = True    # ✅ Declarado por adapter oficial
supports_terminal_execution = True  # ✅ Declarado por adapter oficial

# Resultante: integration_state = "automatic" (declarado)
```

#### GitHub Copilot (`github-copilot`)
```python
supports_file_operations = True    # ✅ Via IDE integration v0.1 API
supports_terminal_execution = False  # ⚠️ NO - direct terminal unavailable v0.2

# Resultante: integration_state = "manual" (declarado)
```

#### Claude Code (`claude-code:anthropic`)
```python
supports_file_operations = True    # ✅ Declarado por adapter oficial
supports_terminal_execution = True  # ✅ Declarado por adapter oficial

# Resultante: integration_state = "automatic" (declarado)
```

#### Antigravity v0.3 (`antigravity:v0.3`) - Experimental
```python
supports_file_operations = True    # ✅ Declarado experimental
supports_terminal_execution = False  # ⚠️ NO - v0.3 beta, no direct shell v0.2

# Resultante: integration_state = "manual" (experimental)
enabled = False  # Default disabled (v0.3 experimental flag)
```

#### ChatGPT + Codex (`chatgpt:gpt-4-turbo`)
```python
supports_file_operations = True    # ✅ Via GPT-4 API v0.2
supports_terminal_execution = False  # ⚠️ NO - direct shell NOT available v0.2

# Resultante: integration_state = "manual" (declarado)
```

---

## 4. APIs v0.1 Compatible → v0.2

### register_agent() / register_all_agents()
```python
from CORE.agent_manager import register_agent_v0_2, register_all_agents

# v0.1 API compatible - retorna ID único
agent_id = register_agent_v0_2(
    name="my-custom-agent",
    provider="custom-provider",
    model="v0.2-model",
    supported_languages_json=["python", "javascript"],
    max_context_tokens=32000,  # v0.2 field
    rate_limit_rpm=15,         # v0.2 field
    cost_per_token_cents=0.25, # v0.2 field
    integration_state="automatic"  # v0.2 field
)

# Returns: int (agent_id) or -1 on error
```

### list_agents() / get_agent()
```python
from CORE.agent_manager import list_agents_v0_2, get_agent_v0_2

# Listar todos los agentes v0.2 API compatible
all_agents = list_agents_v0_2()

# Obtener agente por ID v0.2
agent = get_agent_v0_2(1)  # Returns: Dict or None
```

### activate_deactivate_agent()
```python
from CORE.agent_manager import activate_deactivate_agent_v0_2

# Activar/Desactivar según estado v0.2
state = "automatic"  # automatic, semi_automatic, manual, disabled
result = activate_deactivate_agent_v0_2(agent_id=1, state=state)

# Returns: bool (True/False)
```

### get_capabilities() / verify_availability()
```python
from CORE.agent_manager import get_capabilities, verify_availability

# Capacidades reales declaradas v0.2 (no inventar)
capabilities = get_capabilities(agent_id=1)  # Returns: Dict or None

# Disponibilidad según límites v0.2
availability = verify_availability(agent_id=1)  # Returns: Dict or None
```

---

## 5. Capas v0.1 → v0.2 (Independencia PCM)

| Capa | PCM v0.1 | SoftwareFactory v0.1 | Agent Manager v0.2 | Dependencia |
|------|----------|---------------------|-------------------|-------------|
| Configuración | ✅ Projects DB | ✅ Config JSON | ✅ Agents config DB | Independiente |
| Gestión proyectos | ✅ register_project() | ✅ list_projects() | ✅ No requiere | Independiente |
| Agentes/IA | ❌ N/A v0.1 | ❌ N/A v0.1 | ✅ v0.2 nuevo | Nueva capa |
| Terminal | ✅ CLI local | ✅ Scripts directos | ⚠️ v0.2 - depende adapter | No inventar |
| File Ops | ✅ Inventario | ✅ Escaneo | ⚠️ v0.2 - depende adapter | Declarado |

---

## 6. Pruebas v0.2 (No Inventar Capabilidades)

### Test Case: Agentes Iniciales v0.2
```python
from CORE.adapters import INITIAL_AGENTS, AGENT_STATES

# Verificar agentes declarados v0.2 API compatible
for agent in INITIAL_AGENTS:
    assert "id" in agent
    assert "name" in agent
    assert "provider" in agent
    assert "model" in agent
    assert agent["id"] > 0
    
# Verificar estados declarados (no inventar)
assert AGENT_STATES["pi:ollama"] == "automatic"  # Declarado
assert AGENT_STATES["continue:openrouter"] == "automatic"  # Declarado
assert AGENT_STATES["github-copilot"] == "manual"  # Declarado
```

### Test Case: Adapter Capabilities (NO INVENTAR)
```python
from CORE.adapters import register_all_agents, get_agent_by_id
import sqlite3

# Registrar todos los agentes v0.2 API compatible
registered = register_all_agents()

# Verificar capacidades declaradas por adapter oficial (no inventar)
agent = get_agent_by_id(1)  # PI + Ollama
assert agent["supports_file_operations"] == True   # Declarado
assert agent["supports_terminal_execution"] == False  # Declarado - Ollama API

# Verificar tokens v0.2
assert agent["max_context_tokens"] == 15000       # Declarado

# Costo por token v0.2
assert agent["cost_per_token_cents"] == 0.15      # Declarado
```

---

## 7. Limitaciones y No-Inventar

### Capa v0.2 - Lo que se declara como "NO":

⚠️ **NO INVENTAR:**

- Operaciones de terminal directas para `pi:ollama`, `github-copilot`, `antigravity:v0.3`, `chatgpt:gpt-4-turbo`
- APIs adicionales no documentadas oficialmente
- Capacidades más allá de lo declarado por adapters v0.2

✅ **Siempre Declarar:**

```python
# Para PI + Ollama: NO terminal execution (v0.2 API restriction)
supports_terminal_execution = False  # Declarado, NO INVENTAR

# Para GitHub Copilot: direct terminal NO v0.2
supports_terminal_execution = False  # Declarado, NO INVENTAR

# Costos reales de providers externos (no inventar)
# OpenAI/GPT-4: ~$0.30/million tokens → 0.30 cents per token (v0.2 pricing)
```

---

## 8. Implementación Reporte v0.2

Ver detalles completos en:  
`DATA/reports/AGENT_MANAGER_REPORT.md`

**Estado:** Fase Alpha Ready - Test suite pendiente ejecución real
