# Planes de operación — Instalación, respaldo, migración y capacitación

> **Proyecto:** PlomApp Backend (Django 6.1.2, PostgreSQL + pgvector)
> **Versión del documento:** 1.0 — diciembre 2026
> **Alcance:** entorno local, AWS, Oracle Cloud, Vercel y base Neon.
>
> Este documento reúne los cuatro planes que exige la rúbrica. Cada plan tiene
> objetivo, alcance, responsables, pasos, verificación y plan de reversa.

---

## 0. Resumen ejecutivo

| Plan | Objetivo | Duración estimada | Responsable | Evidencia de éxito |
|---|---|---|---|---|
| **Instalación** | Reproducir el backend desde cero | 15-20 min | Backend | `GET /api/health` con `database: connected` y suite en verde |
| **Respaldo** | Recuperar datos ante pérdida | 10 min/diario | DevOps | Restauración en base nueva con conteos iguales |
| **Migración** | Pasar de Flask/SQLite a Django/PostgreSQL sin perder datos | 2-4 h (ventana) | Backend + DBA | Contrato de API idéntico y 0 filas perdidas |
| **Capacitación** | Formar a equipo y usuarios | 3 sesiones de 90 min | Líder + Backend | Evaluación ≥ 80 % y manual entregado |

---

## 1. Plan de instalación

### 1.1 Objetivo

Que cualquier persona con acceso al repositorio pueda ejecutar el backend en su
máquina o en un servidor nuevo, sin conocimiento previo del proyecto.

### 1.2 Requisitos

| Componente | Versión mínima | Verificación |
|---|---|---|
| Python | 3.12 | `python --version` |
| Pip | 23+ | `python -m pip --version` |
| Docker Desktop | 4.x | `docker --version` |
| PostgreSQL + pgvector | 17 / 0.8.6 | `docker ps` (contenedor `plomapp-postgres-pgvector`) |
| Git | 2.40+ | `git --version` |

### 1.3 Procedimiento (entorno local, Windows/PowerShell)

```powershell
# 1) Clonar
git clone https://github.com/Ricy24/plomaap_django.git
cd plomaap_django

# 2) Entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3) Dependencias
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt   # solo para pruebas

# 4) Variables de entorno
Copy-Item .env.example .env
# Editar .env con credenciales locales (NO subir .env a Git)

# 5) Base de datos (contenedor pgvector)
docker start plomapp-postgres-pgvector
# Si no existe, crearlo una vez:
# docker compose up -d

# 6) Migraciones y datos iniciales
python manage.py migrate
python manage.py seed          # servicios + catálogos + admin + técnicos

# 7) Verificación
python manage.py check
python manage.py migrate --check
python manage.py runserver 0.0.0.0:5000
```

En otra terminal:

```powershell
curl.exe -s http://localhost:5000/api/health
```

Respuesta esperada:

```json
{"status": "healthy", "timestamp": "...", "database": "connected"}
```

### 1.4 Instalación en servidor (resumen)

| Destino | Procedimiento | Guía detallada |
|---|---|---|
| **AWS EC2** | Ubuntu 24.04, `venv`, `.env` con `chmod 600`, systemd (`plomaap.service`, `plomaap2.service`), nginx + certbot | `docs/despliegue/DESPLIEGUE_COMPLETO.md` §5 |
| **Oracle Cloud** | Docker Engine, `docker compose` (api + haproxy), Caddy compartido, volúmenes `uploads/` y `media/` | `DESPLIEGUE_COMPLETO.md` §7.5 |
| **Vercel** | `index.py` + `vercel.json` + `.vercelignore`; variables de entorno cifradas; `DATABASE_URL` con host `-pooler` | `DESPLIEGUE_COMPLETO.md` §7.2 |

### 1.5 Verificación de la instalación

| Comprobación | Comando | Criterio |
|---|---|---|
| Django | `python manage.py check` | `System check identified no issues` |
| Migraciones | `python manage.py migrate --check` | Sin salida / código 0 |
| Base | `python manage.py shell -c "from django.db import connection; connection.ensure_connection(); print('ok')"` | `ok` |
| API | `curl /api/health` | `database: connected` |
| Pruebas | `pytest -m unit -q` | `517 passed` |

### 1.6 Plan de reversa

- Si falla la instalación local: borrar `venv`, recrear y repetir.
- Si falla la base: `docker rm -f plomapp-postgres-pgvector` y recrear con
  `docker compose up -d` (los datos viven en el volumen
  `plomapp_pgvector_data`; no se pierden salvo `docker volume rm`).
- Si falla un servidor: volver a la versión anterior con
  `git reset --hard <commit>` y reiniciar el servicio.

---

## 2. Plan de respaldo (backup) y recuperación

### 2.1 Objetivo y alcance

Proteger la base de datos PostgreSQL/Neon, los archivos de evidencia y la
configuración. **RPO ≤ 24 h, RTO ≤ 2 h.**

### 2.2 Qué se respalda

| Activo | Ubicación | Frecuencia | Retención | Método |
|---|---|---|---|---|
| Base de datos | Neon (producción) y PostgreSQL local | Diaria | 30 días | Backups gestionados de Neon + `pg_dump -Fc` |
| Evidencias | AWS `static/uploads/evidence/`, Oracle `uploads/` | Diaria | 30 días | `tar`/`rsync` a almacenamiento externo |
| Configuración | `.env` de cada servidor | En cada cambio | 90 días | Gestor de secretos (nunca en Git) |
| Código | GitHub | Cada push | Histórico | Git + releases/tags |
| Diagramas y manuales | Repositorio | Cada cambio | Histórico | Git |

### 2.3 Respaldo de la base (local o AWS)

```powershell
$env:PGPASSWORD='<password>'
& 'C:\Program Files\PostgreSQL\17\bin\pg_dump.exe' `
    -h localhost -p 5434 -U postgres -d plomapp `
    -Fc -f "backups\plomapp_$(Get-Date -Format yyyyMMdd_HHmmss).dump"
Remove-Item Env:PGPASSWORD
```

En Linux (AWS/Oracle):

```bash
PGPASSWORD="$PGPASSWORD" pg_dump -h "$DB_HOST" -p 5432 -U "$DB_USER" -d "$DB_NAME" \
  -Fc -f "/var/backups/plomapp_$(date +%Y%m%d_%H%M%S).dump"
```

### 2.4 Restauración en base nueva (no toca la actual)

```powershell
& 'C:\Program Files\PostgreSQL\17\bin\createdb.exe' -h localhost -p 5434 -U postgres plomapp_restore
& 'C:\Program Files\PostgreSQL\17\bin\pg_restore.exe' -h localhost -p 5434 -U postgres `
    -d plomapp_restore --no-owner backups\plomapp_20261210_120000.dump
```

Verificación:

```sql
-- Conteos antes y después
SELECT 'users' AS tabla, count(*) FROM users
UNION ALL SELECT 'appointments', count(*) FROM appointments
UNION ALL SELECT 'services', count(*) FROM services;
```

### 2.5 Respaldo de evidencias

```bash
# AWS
tar -czf /var/backups/evidence_$(date +%Y%m%d).tar.gz -C /opt/plomaap/backend static/uploads/evidence

# Oracle
tar -czf /home/ubuntu/backups/evidence_$(date +%Y%m%d).tar.gz -C /home/ubuntu/plomaap uploads
```

### 2.6 Automatización sugerida (cron)

```cron
# Todos los días a las 02:00
0 2 * * * /opt/plomaap/scripts/backup.sh >> /var/log/plomaap-backup.log 2>&1
```

`backup.sh` debe: ejecutar `pg_dump`, comprimir evidencias, borrar respaldos de
más de 30 días y enviar un correo/aviso si falla.

### 2.7 Prueba de restauración (obligatoria)

| Paso | Acción | Criterio |
|---|---|---|
| 1 | Restaurar el último dump en `plomapp_restore` | `pg_restore` sin errores |
| 2 | Comparar conteos de `users`, `appointments`, `services` | Iguales al origen |
| 3 | Ejecutar `python manage.py migrate --check` contra la restaurada | Sin pendientes |
| 4 | Levantar el backend apuntando a la restaurada y llamar `/api/health` | `connected` |
| 5 | Documentar fecha, responsable y resultado | Registro firmado |

> Se recomienda una **prueba de restauración mensual**. Un respaldo que nunca se
> restaura no es un respaldo: es una esperanza.

### 2.8 Plan de reversa / contingencia

- Si el respaldo diario falla: reintentar, revisar espacio en disco y credenciales;
  usar el respaldo de Neon del día anterior.
- Si la base de producción se corrompe: restaurar en una base nueva, cambiar
  `DATABASE_URL`, reiniciar servicios y verificar health checks.
- Si se pierden evidencias: restaurar el `tar` del día anterior; las rutas son
  relativas, no requieren cambios de código.

---

## 3. Plan de migración

### 3.1 Contexto

El backend original estaba en **Flask + SQLAlchemy** con una base PostgreSQL
cuyas tablas ya existían. La migración a Django conservó el **mismo esquema y
contrato**. Por eso las migraciones `0001` y `0002` se marcaron como aplicadas
(`--fake`) y solo la `0003` se ejecutó (conversión de `json` a `jsonb`).

### 3.2 Estrategia elegida

| Enfoque | Descripción | ¿Se usó? |
|---|---|---|
| Big bang con ventana | Parar tráfico, migrar, validar, volver | ✅ Sí (proyecto académico) |
| Blue-green | Dos entornos, cambiar DNS al nuevo | ❌ No (complejidad innecesaria) |
| Migración incremental | Convivencia Flask/Django | ❌ No (contrato idéntico) |

### 3.3 Fases

| Fase | Actividad | Entregable | Responsable |
|---|---|---|---|
| 0. Preparación | Inventario de tablas, columnas, tipos y datos | Documento de esquema | Backend |
| 1. Respaldo | `pg_dump -Fc` completo + evidencias | Dump verificado | DevOps |
| 2. Esquema | `migrate api 0001 --fake`, `0002 --fake`, luego `migrate` (0003) | Base con `jsonb` | Backend |
| 3. Datos | Restaurar/validar datos; `seed` solo si es base nueva | Conteos iguales | DBA |
| 4. Aplicación | Desplegar Django; apuntar `DATABASE_URL` | Backend arriba | DevOps |
| 5. Validación | Health check, login, citas, embeddings, contrato | Acta de validación | QA |
| 6. Corte | Cambiar DNS/tráfico al nuevo backend | Tráfico 100 % Django | DevOps |
| 7. Cierre | Monitoreo 48 h; conservar Flask en modo lectura | Informe | Líder |

### 3.4 Comandos clave

```powershell
# Respaldo previo (obligatorio)
pg_dump -h localhost -p 5434 -U postgres -d plomapp -Fc -f backups\pre_migracion.dump

# Esquema heredado de Flask
python manage.py migrate api 0001 --fake
python manage.py migrate api 0002 --fake
python manage.py migrate                 # ejecuta 0003 (json -> jsonb) + contenttypes
python manage.py migrate --check

# Datos iniciales solo en base nueva
python manage.py seed
```

### 3.5 Validación posterior

| Prueba | Comando | Criterio |
|---|---|---|
| Salud | `curl /api/health` | `database: connected` |
| Login | `POST /api/auth/login` | 200 + token |
| Citas | `POST /api/appointments` | 201/200; segunda → 409 |
| Embeddings | `POST /api/embeddings/sync` | 200; `vector(512)` |
| Contrato | `pytest api/tests/integration -q --create-db` | 34 passed |
| Esquema | `SELECT data_type ... evidence_photos` | `jsonb` |

### 3.6 Plan de reversa

1. **Antes del corte:** detener Django, restaurar el dump en la base original,
   levantar Flask. Tiempo estimado: 30 min.
2. **Después del corte:** cambiar DNS/`DATABASE_URL` a Flask (que sigue
   desplegado en modo lectura), reiniciar y verificar health check.
3. **Datos creados en Django durante la ventana:** exportar las filas nuevas
   (`appointments`, `users`) e importarlas en Flask antes de volver.
4. **Criterio de aborto:** más de 2 h sin validar, pérdida de filas, o error
   500 reproducible en login/citas.

### 3.7 Lecciones aprendidas

- Marcar migraciones como `--fake` solo si el esquema ya existe y coincide 1:1.
- `json` vs `jsonb` importa: psycopg2/Django solo decodifican `jsonb` nativo.
- Probar la reversibilidad (`migrate api zero` → `migrate`) antes del corte.
- Mantener el backend anterior disponible hasta 48 h después del corte.

---

## 4. Plan de capacitación

### 4.1 Objetivo

Que el equipo técnico pueda mantener y desplegar el proyecto, y que los usuarios
finales (clientes, técnicos y administradores) sepan usar la aplicación.

### 4.2 Audiencias y contenidos

| Sesión | Audiencia | Duración | Contenido | Material |
|---|---|---|---|---|
| **S1. Técnica** | Equipo backend/DevOps | 90 min | Arquitectura, módulos, endpoints, migraciones, CI/CD, despliegue, rollback | `04_MANUAL_TECNICO.md`, `06_CONTROL_DE_VERSIONES.md`, diagrama UML |
| **S2. Pruebas y calidad** | Equipo QA/backend | 90 min | Pirámide de pruebas, pytest, cobertura, mutación, contrato, gates | `TESTING.md`, `07_TECNICAS_DE_PRUEBA.md` |
| **S3. Usuarios** | Clientes, técnicos, admin | 60-90 min | Registro, login, agendar cita, evidencia, panel admin | `05_MANUAL_USUARIO.md` |

### 4.3 Cronograma sugerido

| Semana | Actividad | Responsable |
|---|---|---|
| 1 | S1 técnica + entrega de manuales | Líder |
| 2 | S2 pruebas + taller práctico | QA |
| 3 | S3 usuarios + simulación de flujos | Producto |
| 4 | Evaluación y refuerzo | Líder |

### 4.4 Metodología

- **Demo guiada** (30 %): el instructor muestra el flujo en vivo.
- **Práctica** (50 %): cada asistente ejecuta los comandos o completa un flujo.
- **Evaluación** (20 %): cuestionario de 10 preguntas + un ejercicio práctico.

### 4.5 Evaluación

| Instrumento | Criterio de aprobación |
|---|---|
| Cuestionario técnico | ≥ 80 % de respuestas correctas |
| Ejercicio: levantar el backend y correr la suite | `517 passed` y `/api/health` OK |
| Ejercicio: crear una cita y provocar 409 | Respuesta 409 documentada |
| Cuestionario de usuarios | ≥ 80 %; completar una cita de principio a fin |

### 4.6 Materiales de apoyo

- `README.md` (visión general y comandos).
- `03_MANUAL_INSTALACION.md` (paso a paso).
- `04_MANUAL_TECNICO.md` (arquitectura y operación).
- `05_MANUAL_USUARIO.md` (flujos de usuario).
- `07_TECNICAS_DE_PRUEBA.md` (pruebas).
- Diagrama de despliegue (`diagrama_despliegue.svg`).
- Video corto (opcional) de 5 min con la demo.

### 4.7 Registro de capacitación

| Fecha | Sesión | Asistentes | Instructor | Resultado | Observaciones |
|---|---|---|---|---|---|
| | S1 | | | | |
| | S2 | | | | |
| | S3 | | | | |

> Guardar lista de asistencia y resultados de evaluación como evidencia.

---

## 5. Matriz RACI

| Actividad | Líder | Backend | QA | DevOps | DBA |
|---|---|---|---|---|---|
| Instalación local | A | R | C | I | I |
| Instalación servidores | A | C | I | R | C |
| Respaldo diario | A | I | I | R | C |
| Prueba de restauración | A | I | C | R | C |
| Migración de datos | A | R | C | R | R |
| Validación post-migración | A | C | R | C | C |
| Capacitación técnica | A/R | R | C | C | I |
| Capacitación usuarios | A/R | C | I | I | I |

**R** = responsable de ejecutar, **A** = aprueba, **C** = consultado, **I** = informado.

---

## 6. Anexos

- Comandos de respaldo y restauración: `README.md` líneas 211-228.
- Migraciones y seeds: `README.md` líneas 246-269.
- Despliegue completo: `docs/despliegue/DESPLIEGUE_COMPLETO.md`.
- Diagrama de despliegue: `docs/despliegue/DIAGRAMA_DESPLIEGUE.md`.
- Manuales: `03_MANUAL_INSTALACION.md`, `04_MANUAL_TECNICO.md`,
  `05_MANUAL_USUARIO.md`.
