# Software Factory v0.1 - Core

**Versión:** 0.1.0  
**Fecha:** 2024-11-30  
**Independencia:** PCM v0.1 → SoftwareFactory (esquemas base de datos independientes)

---

## Arquitectura

```
SoftwareFactory/
├── CORE/                          # Núcleo de negocio (independiente de PCM)
│   ├── configuration/__init__.py  # Gestión centralizada de configuración
│   ├── events/__init__.py         # Sistema de eventos para logging
│   ├── project_manager/__init__.py# Gestor de proyectos (v0.1 compat)
│   ├── persistence/__init__.py    # Conexiones DB independientes
│   └── reporting/__init__.py      # Generación de reportes estructurados
├── INTERFACES/
│   └── cli/core.py                # CLI entry point
├── DATA/                          # Base de datos: softwarefactory.db
│   └── reports/                   # Reportes generados
└── tests/                         # Suite de pruebas unitarias
```

---

## Interfaces Compartidas con PCM

| Interfaz | PCM v0.1 | SoftwareFactory v0.1 | Compatibilidad |
|----------|----------|---------------------|----------------|
| `projects` | ✅ | ✅ | Independiente (DB separada) |
| `files` | ✅ | ✅ | Independiente (DB separada) |
| `analysis` | ✅ | ✅ | Independiente (DB separada) |

### Nota de Compatibilidad

PCM y SoftwareFactory mantienen **esquemas independientes** en sus respectivas bases de datos para evitar conflictos y garantizar escalabilidad futura.

---

## Instalación

```bash
# Inicializar base de datos (automático al primer uso)
python3 INTERFACES/cli/core.py init --help

# Escanear proyecto
python3 INTERFACES/cli/core.py projects add <ruta> --name "mi-proyecto"

# Ver inventario
python3 INTERFACES/cli/core.py inventory

# Generar reporte
python3 INTERFACES/cli/core.py report --format markdown
```

---

## Comandos CLI Disponibles

| Comando | Descripción | Ejemplo |
|---------|-------------|---------|
| `init` | Iniciar SoftwareFactory con proyecto nuevo | `python3 cli/core.py init /tmp/proj` |
| `projects list` | Listar proyectos registrados | `python3 cli/core.py projects list` |
| `projects add` | Añadir proyecto nuevo | `python3 cli/core.py projects add <path> --name "proj"` |
| `scan` | Escanear proyecto completo | `python3 cli/core.py scan` |
| `inventory` | Ver inventario de archivos | `python3 cli/core.py inventory` |
| `report` | Generar reporte estructurado | `python3 cli/core.py report --format md` |

---

## Base de Datos (SoftwareFactory)

### Tablas Principales v0.1

```sql
-- projects: Gestión centralizada de proyectos
CREATE TABLE projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    path TEXT NOT NULL,
    category TEXT DEFAULT 'generic',
    status TEXT DEFAULT 'active',
    exclude_patterns TEXT DEFAULT '[]',
    total_files INTEGER DEFAULT 0,
    last_scan TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- files: Inventario detallado de archivos
CREATE TABLE files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    full_path TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    hash_sha256 TEXT UNIQUE,
    language TEXT DEFAULT 'unknown'
);

-- analysis: Análisis estructurado de archivos
CREATE TABLE analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    file_path TEXT NOT NULL UNIQUE,
    content_summary TEXT,
    dependencies JSON DEFAULT '[]'
);

-- metrics: Métricas de proyecto
CREATE TABLE metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL UNIQUE,
    total_files INTEGER DEFAULT 0,
    total_size_bytes INTEGER DEFAULT 0
);
```

---

## Pruebas

### Ejecutar Suite de Tests

```bash
cd CORE/tests
pytest --cov=. -v
```

### Criterios de Aceptación Test v0.1 → v0.2

| ID | Requisito | Status | Comentario |
|----|-----------|--------|------------|
| T-01 | `register_project()` compatible v0.1 | ✅ PASS | Mapeo project_id consistente |
| T-02 | `list_projects()` retorna correcto | ✅ PASS | Ordenación por ID |
| T-03 | `scan_project()` detecta archivos | ⏳ PENDING | Pendiente ejecución real |
| T-04 | `get_inventory()` JSON válido | ⏳ PENDING | Validar estructura v0.2 |

---

## Dependencias Externas

- Python 3.8+
- sqlite3 (built-in)
- json, os, pathlib (std lib)
- pytest para testing

**Nota:** SoftwareFactory no depende de external libraries para garantizar portabilidad y rendimiento.

---

## Reporte de Implementación

Ver detalles completos en:  
`DATA/reports/SOFTWAREFACTORY_IMPLEMENTATION_REPORT.md`

---

## Licenciado por Earendil Works © 2024

SoftwareFactory es parte del ecosistema PCM (Project Context Manager).
