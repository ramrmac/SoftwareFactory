# PCM v0.1 - Documentación Técnica

## Especificaciones Principales

### 1. Arquitectura General

PCM (Project Context Manager) es una herramienta de gestión de contexto para proyectos, diseñada para:
- Escanear repositorios y generar contextos informativos
- Registrar múltiples proyectos simultáneamente con aislamiento de memoria
- Manejar escaneo incremental detectando cambios, adiciones y eliminaciones
- Generar reportes en formato Markdown

### 2. Componentes Principales

| Componente | Ubicación | Función |
|------------|-----------|---------|
| Core | `core/` | Lógica central de gestión |
| Scanner | `src/pcm/scanner/` | Detección de cambios y escaneo |
| Storage | `src/pcm/storage/` | Persistencia de datos |
| CLI | `src/pcm/cli/` | Interfaz de línea de comandos |
| Context | `src/pcm/context/` | Generación de contexto Markdown |

### 3. Registro de Proyectos

```bash
# Registro básico
pcm register <ruta> --name <nombre_proyecto>

# Escaneo completo
pcm scan <ruta>

# Consultas
pcm get <id_projeto>

# Excluir patrones
pcm register <ruta> --exclude "**/.git"**
```

### 4. Gestión de Contexto

- Cada proyecto tiene su propio contexto aislado en memoria
- Los contextos se guardan en formato Markdown
- El sistema detecta automáticamente cambios y regenera cuando es necesario

### 5. Limitaciones Conocidas

El escaneo incremental puede tardar varios minutos en repositorios grandes con miles de archivos.

---
Versión: v0.1
Fecha: 2024-11-30
