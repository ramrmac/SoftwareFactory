# Diagnóstico de validación MySQL + Docker

**Estado:** `BLOCKED` — diagnóstico de Fase A; ejecución detenida antes de la preparación.  
**Fecha:** 2026-12-02  
**Alcance:** diagnóstico de disponibilidad de Docker. No se ejecutaron operaciones sobre contenedores, imágenes, volúmenes, credenciales ni bases de datos.

## Resultado de Fase A

| Dato | Resultado observado |
|---|---|
| Rama | `feature/v022-phase-a-stabilization` (esperada) |
| HEAD | `e80a945707a5efb8249ac671113a84f29c6f1139` |
| Contexto Docker | `default` |
| Docker CLI | 29.9.3 |
| Docker Engine | No disponible al cliente: acceso denegado al named pipe `npipe:////./pipe/docker_engine` |
| Docker Compose | v5.7.1 |
| Imagen `mysql:8.4` | No verificada: requiere acceso al daemon; no se intentó descargar |
| Estado del daemon | El cliente recibió `permission denied while trying to connect to the docker API` |

Docker además muestra `Access is denied` al leer `C:\Users\DrRodMac\.docker\config.json`. No se cambiaron permisos o configuración global. La comprobación `docker version` mostró versión del cliente, pero no pudo obtener versión del servidor. La consulta `docker info` tampoco pudo conectar.

## Git y preservación

Estado inicial observado:

```text
 M .gitignore
?? .env.example
?? DATA/reports/SF_MYSQL_DOCKER_REPORT.md
?? database/migrations/001_create_migration_registry.sql
?? database/migrations/002_limit_app_privileges.sql
?? docker-compose.yml
?? docker_checks.ps1
```

Rama y HEAD permanecen como arriba. Estos cambios ya existían antes de esta validación; no fueron modificados ni eliminados. `docker_checks.ps1` se preservó intacto. El único archivo creado por esta ejecución es este reporte.

No se accedió a `.env`, no se leyeron valores de credenciales, no se ejecutaron scripts SQL, y no se modificaron SQLite, PCM o módulos Core. No se inició servicio; por tanto, no se creó ni se alteró el volumen `softwarefactory_mysql_data`. No hubo commits ni cambio de rama.

## Fases pendientes

Las Fases B–F no se iniciaron. No se revisó la configuración Compose ni la existencia de `.env`, no se ejecutó `docker compose up`, no se consultó healthcheck o privilegios, y no se realizó prueba de persistencia. Por lo tanto, MySQL no está validado y los criterios de aprobación no se cumplen.

Para continuar, el usuario debe hacer disponible el Docker daemon en su entorno. No se recomienda cambiar permisos/configuración desde esta ejecución. Después deberá volver a ejecutarse esta validación empezando por la Fase A; si el daemon está disponible, se comprobará `.env` sin exponerlo antes de arrancar.

## SHA-256

El hash de este informe se calculó tras guardarlo y se entrega en el resultado de la ejecución. No se incrusta en este archivo porque eso cambiaría su propio hash.
