# Informe Fase 1 — Infraestructura MySQL + Docker Compose

**Fecha:** 2026-12-02  
**Estado:** `IMPLEMENTACIÓN PREPARADA; VALIDACIÓN REAL BLOQUEADA`  
**Alcance:** exclusivamente infraestructura MySQL para las fases posteriores. No se integró React, Express ni Python Core.

## Estado Git y preservación

- Rama inicial/final: `feature/v022-phase-a-stabilization`.
- HEAD inicial/final: `e80a945707a5efb8249ac671113a84f29c6f1139`.
- Working tree al inicio: limpio. Los SQLite descritos por el baseline existían, pero estaban ignorados o ya versionados y no aparecían como cambios.
- Archivos añadidos: `.env.example`, `docker-compose.yml`, `database/migrations/001_create_migration_registry.sql`, `database/migrations/002_limit_app_privileges.sql`, este reporte.
- Archivo modificado: `.gitignore` para excluir `.env` local.
- Archivos eliminados: ninguno. Commits/cambio de rama: ninguno.
- El archivo `.env` real no existía y no se creó. Las credenciales del ejemplo son marcadores que deben reemplazarse; no son credenciales utilizables.
- No se escribieron ni migraron bases SQLite. No se descargaron imágenes ni modelos. El contenedor y el volumen no llegaron a crearse.

## Infraestructura preparada

`docker-compose.yml` define un solo servicio `mysql` basado en `mysql:8.4`, con:

- Base `softwarefactory`, usuario `sf_app` y credenciales recibidas desde `.env` (sin valores secretos en Compose).
- Zona horaria fijada a UTC y `--default-time-zone=+00:00`.
- Charset `utf8mb4` y collation `utf8mb4_0900_ai_ci`.
- Volumen exclusivo con nombre estable `softwarefactory_mysql_data`, montado en `/var/lib/mysql`.
- Red `softwarefactory_database_internal` con `internal: true`.
- Puerto opcional para diagnóstico en Windows, ligado exclusivamente a `127.0.0.1` (3307 por defecto).
- Healthcheck local de `mysqladmin ping`, reinicio `unless-stopped` y `no-new-privileges:true`.
- SQL de inicialización montado como solo lectura.

La imagen oficial inicializa los SQL de `/docker-entrypoint-initdb.d` solamente al crear un directorio de datos nuevo. El volumen debe preservarse para conservar los datos; no se debe usar `docker compose down -v`.

## Migración inicial y privilegios

La migración `001` crea `schema_migrations(version, migration_name, applied_at)` e inserta la versión inicial. No crea tablas operativas ni importa datos históricos.

La inicialización de la imagen oficial concede inicialmente privilegios amplios al usuario creado con `MYSQL_USER`; por eso `002` revoca los privilegios y concede únicamente `SELECT`, `INSERT`, `UPDATE`, `DELETE` en `softwarefactory.*`. En consecuencia, `sf_app` no puede gestionar DDL ni crear otras bases. La creación/aplicación de futuras migraciones requiere una identidad administrativa separada; todavía no se implementó un runner.

Tablas futuras sujetas a revisión de los modelos existentes: `projects`, `tasks`, `agents`, `agent_capabilities`, `task_assignments`, `executions`, `execution_events`, `validation_results`, `artifacts`, `audit_logs`. PCM mantendrá propiedad y persistencia separadas conforme al baseline.

## Secretos y operación

- `.env` está excluido de Git; `.env.example` contiene solo marcadores y el puerto.
- No se construyeron imágenes propias. El secreto de root no se usará como usuario de aplicación.
- El binding local y la red interna limitan exposición; la disponibilidad efectiva se debe comprobar en Docker real.
- No se configuraron permisos o servicios globales de Windows/Docker.

Preparación local después de disponer de Docker y generar secretos independientes:

```powershell
Copy-Item .env.example .env
# Editar .env y reemplazar ambos marcadores por secretos aleatorios distintos.
docker compose up -d mysql
docker compose ps
```

Diagnóstico y detención conservando volumen:

```powershell
docker compose logs --tail 100 mysql
docker compose exec mysql mysqladmin ping --protocol=TCP --host=127.0.0.1
docker compose stop mysql
```

No ejecutar `docker compose down -v`. Una vez activo, las pruebas restantes deben comprobar conexión autenticada, aislamiento de privilegios, fila temporal, reinicio y persistencia antes de aprobar la fase.

## Validaciones ejecutadas y resultados

| Validación | Resultado |
|---|---|
| Rama/HEAD y estado Git | rama esperada; HEAD estable; archivos iniciales preservados |
| Disponibilidad Compose | `Docker Compose version v5.7.1` disponible |
| Docker daemon (`docker info`) | BLOQUEADO: no se pudo abrir `npipe:////./pipe/docker_engine`; el pipe no existe |
| WSL (`wsl.exe --status`) | BLOQUEADO: `Wsl/E_ACCESSDENIED`; no se cambió configuración |
| Servicio Docker Desktop | No se pudo consultar desde esta sesión; `Get-Service com.docker.service` no devolvió estado |
| Compose estático (`docker compose --env-file .env.example config --quiet`) | código 0; configuración válida sin conexión al daemon. Docker emitió advertencia de acceso denegado a `C:\Users\DrRodMac\.docker\config.json` |
| `git diff --check` | sin errores; Git mostró solo aviso de conversión LF/CRLF en `.gitignore` |
| MVP aislado (`python -B -m pytest CORE/tests/test_mvp.py -q -p no:cacheprovider`) | **7 passed in 1.30s**; adaptador simulado y directorios temporales |
| MySQL healthcheck, conexión, permisos, registro y persistencia después de reinicio | NO EJECUTADOS: requieren daemon |
| `docker compose stop mysql` | NO APLICABLE: no se inició servicio |

El test del MVP confirma que su suite aislada sigue pasando, pero no valida MySQL ni inferencia real de Ollama. La validación de configuración Compose es estática; no demuestra que la imagen se descargue, que MySQL inicie ni que el SQL de inicialización sea aceptado por el servidor.

## Criterios de aceptación

La fase **no se aprueba** mientras Docker no esté disponible y se ejecuten realmente conexión, verificación de privilegios y persistencia tras reinicio. No se declara funcional MySQL en esta sesión.

## Referencias de comportamiento

- Imagen oficial MySQL y variables/init scripts: [Docker Hub — MySQL Official Image](https://hub.docker.com/_/mysql/).
- `env_file` e interpolación Compose: [Docker Docs — Compose env_file](https://docs.docker.com/reference/compose-file/services/#env_file).
- Red interna: [Docker Docs — Networks](https://docs.docker.com/reference/compose-file/networks/).

## SHA-256

Calcular el SHA-256 de este informe después de guardarlo con:

```powershell
Get-FileHash -Algorithm SHA256 DATA/reports/SF_MYSQL_DOCKER_REPORT.md
```

El hash final se entrega junto con el resultado; no se incrusta dentro del mismo archivo porque cambiaría el hash del informe.
