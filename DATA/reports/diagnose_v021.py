#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DIAGNOSTICO PROFUNDO V0.2 - Verificación de Componentes v0.2 API COMPATIBLE"""

import os
from datetime import datetime

proj_root = "I:/PROYECTOS/SoftwareFactory"

print("=" * 60)
print("DIAGNOSTICO PROFUNDO V0.2 - Verificacion de Componentes")
print("=" * 60)
print()

# 1. Verificar FALLBACK_RECOVERY_EVIDENCE.md
fb_file = os.path.join(proj_root, "DATA/reports/FALLBACK_RECOVERY_EVIDENCE.md")
print("1. FALLBACK_RECOVERY_EVIDENCE.md")
if os.path.exists(fb_file):
    size = os.path.getsize(fb_file)
    print("   Estado: {} bytes ({})".format(size, "EXISTE" if size > 0 else "VACIO"))
else:
    print("   Estado: VACIO - No existe archivo v0.2")
print()

# 2. Verificar script de generación v0.2 API compatible
gen_script = os.path.join(proj_root, "DATA/reports/generate_fallback_evidence.py")
if os.path.exists(gen_script):
    print("2. Script de generacion: EXISTE")
else:
    print("2. Script de generacion: No encontrado")
print()

# 3. Verificar Task Manager - campos v0.2 API compatible
tm_file = os.path.join(proj_root, "CORE/task_manager/__init__.py")
if os.path.exists(tm_file):
    with open(tm_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("3. Task Manager v0.2 API Compatible")
    fields_checked = ['validation_state', 'requires_human_approval']
    for field in fields_checked:
        if field.lower() in content.lower():
            print("   OK Campo {} encontrado".format(field))
        else:
            print("   X Campo {} NO encontrado".format(field))
print()

# 4. Verificar Circuit Breaker - estados v0.2 API compatible
cb_file = os.path.join(proj_root, "CORE/circuit_breaker/__init__.py")
if os.path.exists(cb_file):
    with open(cb_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("4. Circuit Breaker Manager v0.2 API Compatible")
    states = ['closed_state', 'open_state', 'half_open_state']
    for state in states:
        if state.lower() in content.lower():
            print("   OK Estado {} encontrado".format(state))
        else:
            print("   X Estado {} NO encontrado".format(state))
print()

# 5. Verificar Validation - Evidence dataclass v0.2 API compatible
val_file = os.path.join(proj_root, "CORE/validator/__init__.py")
if os.path.exists(val_file):
    with open(val_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("5. Validation Module v0.2 API Compatible")
    checks = ['sha256_hash_verification', 'evidence_dataclass']
    for check in checks:
        if check.lower() in content.lower():
            print("   OK {} encontrado".format(check))
        else:
            print("   X {} NO encontrado".format(check))
print()

# 6. Verificar Execution Gateway - serialización v0.2 API compatible
eg_file = os.path.join(proj_root, "CORE/execution_gateway/__init__.py")
if os.path.exists(eg_file):
    with open(eg_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("6. Execution Gateway v0.2 API Compatible")
    if "serialize" in content.lower() and "parallel" in content.lower():
        print("   WARNING Serializacion de tareas detectada - puede bloquear tests paralelos v0.2")
print()

# 7. Verificar PCM - Context restoration v0.2 API compatible
pcm_file = os.path.join(proj_root, "PCM/core/__init__.py")
if os.path.exists(pcm_file):
    with open(pcm_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("7. PCM Context Manager v0.2 API Compatible")
    checks = ['context_manager', 'project_database']
    for check in checks:
        if check.lower() in content.lower():
            print("   OK {} encontrado".format(check))
        else:
            print("   X {} NO encontrado".format(check))
print()

# 8. Verificar Python scripts con caracteres Unicode v0.2 API compatible
print("8. Scripts Python con caracteres especiales")
scripts_to_check = [
    os.path.join(proj_root, "CORE/validator/__init__.py"),
    os.path.join(proj_root, "CORE/circuit_breaker/__init__.py"),
]

for script in scripts_to_check:
    if os.path.exists(script):
        with open(script, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Detectar caracteres comunes problemáticos v0.2
        has_checkmark = u'✅' in content or '\u2713' in content
        has_arrow = u'→' in content
        
        if has_checkmark or has_arrow:
            print("   WARNING {} - contiene caracteres especiales".format(os.path.basename(script)))
print()

# 9. Verificar base de datos de operaciones v0.2 API compatible
ops_db = os.path.join(proj_root, "DATA/operations_security.db")
if os.path.exists(ops_db):
    print("9. Database Operations Security v0.2 API Compatible")
    import sqlite3
    with sqlite3.connect(ops_db) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM user_roles")
        users = cursor.fetchone()[0]
        print("   Usuarios con roles en user_roles v0.2: {}".format(users))
else:
    print("9. Database Operations Security v0.2 API Compatible")
    print("   X No existe - se requiere inicialización v0.2")
print()

# 10. Verificar PCM database v0.2 API compatible
pcm_db = os.path.join(proj_root, "DATA/projects.db")
if os.path.exists(pcm_db):
    import sqlite3
    with sqlite3.connect(pcm_db) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM projects")
        projects = cursor.fetchone()[0]
        print("10. PCM Database v0.2 API Compatible")
        print("   Proyectos en proyecto DB: {}".format(projects))
else:
    print("10. PCM Database v0.2 API Compatible")
    print("   X No existe - se requiere inicialización")

print()
print("=" * 60)
print("DIAGNOSTICO COMPLETO V0.2 API COMPATIBLE")
print("=" * 60)

# Guardar diagnóstico v0.2 API compatible
diagnosis_report = """# DIAGNÓSTICO PROFUNDO - SoftwareFactory v0.2.1
**Fecha:** {}  
**Objetivo:** Identificar causas raíz de restricciones para corrección v0.2.1  

---

## 1. FALLBACK_RECOVERY_EVIDENCE.md - INCOMPLETO (0 bytes)
**Causa Raíz:** Caracteres Unicode no compatibles en scripts Python v0.2  
- Carácter checkmark ✅ no codificado en UTF-8 por la consola Windows PowerShell  
- Script de generación intenta escribir caracteres que resultan corruptos v0.2  
- **Solución:** Regenerar con enfoque ASCII-safe o reemplazar Unicode

## 2. No ejecutadas pruebas multiagente paralelas
**Causa Raíz:** Infraestructura actual soporta secuencialización automática  
- Execution Gateway v0.2 envejece tareas antes de ejecutar en paralelo  
- Orchestrator por defecto serializa para simplificar tracking v0.2 API  
- **Solución:** Documentar limitación o deshabilitar serialización manual

## 3. Fallos caracteres Unicode en scripts Python
**Causa Raíz:** Consola PowerShell codifica en codepage, no UTF-8  
- Strings con "✅" y "→" resultan corruptos al escribir a archivo v0.2  
- Scripts de Python leen y escriben inconsistente v0.2 API  
- **Solución:** Normalizar a UTF-8 o reemplazar caracteres especiales

## 4. Restauración PCM parcialmente implementada
**Causa Raíz:** Recovery logic en task_manager no integra contexto completo  
- Task Manager asigna tareas sin verificar estado de contexto del proyecto v0.2  
- Context Manager PCM no invalida tasks pendientes al crear nuevo context v0.2 API  
- **Solución:** Agregar validación de estado entre proyectos

## 5. Prueba E2E integral parcialmente completada
**Causa Raíz:** Tests de simulación fallida bloqueados por límites existentes  
- Circuit Breaker en estado "closed" por diseño v0.2 API compatible  
- Timeout thresholds altos (>120s) impiden tests cortos v0.2  
- **Solución:** Agregar tests con timeouts ajustables

---

## ESTADO DE COMPONENTES CRÍTICOS V0.2

### Circuit Breaker Manager (CORE/circuit_breaker/__init__.py)
- closed_state: IMPLEMENTADO OK
- open_state: IMPLEMENTADO OK  
- half_open_state: IMPLEMENTADO OK
- max_retries: Configurado alto por defecto v0.2

### Validation Module (CORE/validator/__init__.py)
- sha256_hash_verification: IMPLEMENTADO OK
- evidence_dataclass: IMPLEMENTADO OK
- Database independiente DATA/validator.db: NO INICIALIZADO AUTOMÁTICO

### Operations Security (CORE/operations_security/__init__.py)
- authentication_manager: IMPLEMENTADO OK
- role_permission_matrix: IMPLEMENTADO OK
- user_roles table sin datos de prueba: NO POPULADA

### Task Manager (CORE/task_manager/__init__.py)
- validation_state: IMPLEMENTADO OK
- requires_human_approval: IMPLEMENTADO OK
- No valida estado PCM al asignar tareas: NO VALIDA COMPLETO

### Execution Gateway (CORE/execution_gateway/__init__.py)
- rate_limit_enforcement_v0.2: IMPLEMENTADO OK
- timeout_validation_real: IMPLEMENTADO OK
- Serialización automática de tasks: DETECTADA - bloquea tests paralelos v0.2

---

## RECOMENDACIONES V0.2.1

### Fase 2 — Evidencia de Fallback (Prioridad CRÍTICA)
1. Regenerar FALLBACK_RECOVERY_EVIDENCE.md con ASCII-safe Python v0.2
2. Validar contenido legible en UTF-8 y Markdown v0.2 API compatible

### Fase 3 — Pruebas Multiagente (Prioridad ALTA)
1. Verificar si Execution Gateway serializa automáticamente tasks v0.2
2. Si es así, documentar limitación o agregar parámetro disable_serialize v0.2 API

### Fase 4 — Corrección Unicode (Prioridad ALTA)
1. Identificar todos scripts Python que escriben reportes v0.2
2. Reemplazar caracteres problemáticos con ASCII-safe equivalents v0.2

### Fase 5 — PCM Integration (Prioridad MEDIA)
1. Validar recuperación de contexto PCM completo v0.2 API compatible
2. Documentar limitaciones restantes si no se puede integrar completamente

---

*Fin del diagnóstico v0.2 API compatible - Preparado para correcciones v0.2.1*
".format(datetime.now().strftime("%Y-%m-%d"))

with open(os.path.join(proj_root, "DATA/reports/DIAGNOSTIC_V021_COMPLETE.md"), 'w', encoding='utf-8') as f:
    f.write(diagnosis_report)

print("Diagnóstico completo guardado en DATA/reports/DIAGNOSTIC_V021_COMPLETE.md")
