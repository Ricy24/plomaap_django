# 08 · Chuleta: Docker, migraciones automáticas y demo de pruebas

> Documento de apoyo para la sustentación. Responde tres preguntas concretas:
> 1. ¿Docker entra en control de versiones? ¿Cómo se despliega?
> 2. ¿Cómo explicar la automatización de migraciones?
> 3. ¿Qué pruebas mostrar, con qué comando y qué decir si preguntan por el código?

---

## 0. Antes de empezar: elige bien el plan de pruebas

En el proyecto hay **tres** archivos parecidos. No son lo mismo:

| Archivo | Qué contiene | ¿Sirve para la demo? |
|---|---|---|
| `docs/pruebas/Plan_de_Pruebas_PlomApp_SENA_entrega_equipo.xlsx` | 40 pruebas base + 4 de integración + E2E. Es el que **genera el CI** y el que tiene IDs reales. | ✅ Sí. Es el recomendado. |
| `docs/.interno/Plan_de_Pruebas_PlomApp_SENA.xlsx` | 470 casos de regresión (copia interna, ignorada por Git). | ✅ Como respaldo, no lo proyectes entero. |
| `Descargas/Plan De Pruebas - PlomApp.xlsx` (72 casos) | Matriz de **diseño** con nombres idealizados: `UsuarioSerializer`, `validar_password`, `/api/servicios/`, `/api/solicitudes/`. | ⚠️ Solo como diseño. **No coincide** con el código real. |

### La advertencia importante

El plan de 72 casos usa nombres que **no existen** en este repositorio:

- `UsuarioSerializer`, `validar_password`, `resolver_username`, `formatear_precio`,
  `filtrar_servicios_activos`, `calcular_calificacion_promedio`,
  `cambiar_disponibilidad`, `calcular_costo_total`.
- Endpoints `/api/servicios/`, `/api/tecnicos/`, `/api/solicitudes/` (los reales
  son `/api/services`, `/api/technicians`, `/api/appointments`).

Si en la sustentación dices “ejecutamos UNIT-01 y pasó” y el instructor te pide
abrir `UsuarioSerializer.validate_email`, no vas a poder: esa clase no existe.
**No inventes evidencias ni node IDs.**

**Ojo con el resumen del plan de 72:** dice “62 exitosas, 2 fallidas, 8
pendientes”. Esas 2 fallas (UNIT-06 y UNIT-08) no existen en la suite real: el
hash de contraseña y el login tienen pruebas que pasan. Si proyectas ese
resumen, el instructor puede pedirte los dos defectos y no vas a tenerlos.
Mejor muestra el resultado real: **517 unitarias aprobadas, 0 fallidas**, y las
pendientes reales (rondas avanzadas y E2E).

**Qué decir si te preguntan:**

> “Ese archivo es la matriz de diseño de casos. La suite automatizada implementa
> los comportamientos equivalentes con los nombres reales del código. Por eso la
> evidencia que muestro son los nodos de pytest y el reporte del CI, no el ID
> del diseño.”

Y si quieres ser totalmente transparente:

> “De los 72 casos diseñados, la suite cubre completamente los validadores,
> autenticación, agenda, transiciones de estado, subida de evidencias y
> pgvector. Los casos de CRUD de servicios/técnicos y el flujo de solicitudes
> tipo `/api/solicitudes` están planteados como diseño, pero el backend real
> trabaja con citas (`/api/appointments`).”

---

## 1. Docker y control de versiones

### 1.1 Qué se versiona y qué no

Git **no versiona** la imagen ni los datos. Versiona la **receta** y la
**configuración**:

| Sí se versiona | No se versiona | Por qué |
|---|---|---|
| `docker-compose.yml` | `.env` | Contiene contraseñas; está en `.gitignore`. |
| `requirements.txt`, `requirements-dev.txt` | `venv/` | Se reconstruye con `pip install`. |
| `Dockerfile` de producción (en el servidor) | La imagen `plomaap-api:latest` | Se reconstruye con `docker compose build`. |
| Migraciones (`api/migrations/0001..0003`) | `db.sqlite3`, `backups/`, `*.dump` | Datos locales o respaldos. |
| Workflows (`.github/workflows/`) | `static/uploads/evidence/*` | Fotos de usuarios. |
| Código y pruebas | `coverage.xml`, `htmlcov/`, `playwright-report/` | Artefactos que se regeneran. |

Esto está en `.gitignore` (raíz del repo). La idea es: **si mañana clonas en
otro PC, con el repo + `.env` + Docker reconstruyes todo**.

### 1.2 El `docker-compose.yml` del repositorio

Este repo **solo dockeriza la base de datos de desarrollo**. No hay `Dockerfile`
aquí porque el backend en local corre con `python manage.py runserver`.

`docker-compose.yml` líneas 25-47:

```yaml
services:
  db:
    image: pgvector/pgvector:pg17
    container_name: plomapp-postgres-pgvector
    restart: unless-stopped
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-postgres}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-change-me}
      POSTGRES_DB: ${POSTGRES_DB:-plomapp}
    ports:
      - "5434:5432"
    volumes:
      - plomaap_pgvector_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-postgres} -d ${POSTGRES_DB:-plomapp}"]
```

Qué explicar de cada línea:

- `image: pgvector/pgvector:pg17`: la versión queda **fijada por tag**. No se
  versiona la imagen, se versiona el tag; el build es reproducible.
- `5434:5432`: el host usa 5434 para no chocar con otro PostgreSQL. Por eso el
  `.env` apunta a `localhost:5434`.
- `volumes: plomaap_pgvector_data`: el volumen es **externo**. Los datos viven
  fuera del contenedor y fuera de Git; borrar el contenedor no borra la base.
- `healthcheck`: el contenedor se marca `healthy` solo cuando PostgreSQL
  responde. Eso permite que los jobs esperen a la base.

Comandos de demo:

```powershell
docker ps
docker start plomapp-postgres-pgvector
docker ps
docker exec -it plomapp-postgres-pgvector pg_isready -U postgres -d plomapp
```

Si el contenedor no existe:

```powershell
docker volume create plomaap_pgvector_data
docker compose up -d
```

> Ojo: el `docker-compose.yml` declara el volumen como `external: true`. Si el
> volumen no existe, `docker compose up` falla. Primero `docker volume create`.

### 1.3 Docker en producción (Oracle Cloud)

En producción **sí hay Dockerfile y docker-compose con la API**, pero viven en
el servidor, no en este repositorio. Están documentados en
`docs/despliegue/DESPLIEGUE_COMPLETO.md` líneas 828-877:

```text
/home/ubuntu/plomaap/
├── docker-compose.yml   # db (pgvector) + api (gunicorn)
├── Dockerfile           # python:3.12-slim, pip install, gunicorn
├── .env                 # variables de producción (Oracle)
├── uploads/             # evidencias (volumen bind)
├── media/               # media (volumen bind)
└── backend/             # código Django (git clone de plomaap_django)
```

El `Dockerfile` (documentado en las líneas 842-853) es:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y build-essential libpq-dev
COPY backend/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt gunicorn==23.0.0
COPY backend/ ./
RUN mkdir -p static/uploads/evidence media
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000",
     "--workers", "3", "--timeout", "120", "--access-logfile", "-"]
```

**¿Por qué no está en el repo?** Porque el compose de producción orquesta
también Caddy, HAProxy, la red externa de LifeOS y los volúmenes del servidor;
se mantiene junto al resto de la infraestructura del VPS. El repo versiona el
código y el compose de desarrollo. Si el instructor insiste en verlo, muestra
`docs/despliegue/DESPLIEGUE_COMPLETO.md` y el job `desplegar-oracle`.

### 1.4 Cómo se despliega (flujo real)

`.github/workflows/despliegue.yml` se dispara con cada push a `main` (o manual).
Hace tres destinos en paralelo:

| Destino | Cómo despliega | Líneas |
|---|---|---|
| **AWS** | SSH + `git reset --hard`, `pip install`, `migrate`, `collectstatic`, `systemctl restart plomaap plomaap2`, `nginx reload` | 184-206 |
| **Oracle** | SSH + `git reset --hard`, `docker compose build api`, `docker compose up -d api`, `migrate` con reintentos dentro del contenedor, `collectstatic` | 300-322 |
| **Vercel** | `migrate` contra Neon (si hay `PRODUCTION_DATABASE_URL`) y `vercel deploy --prod` | 413-443 |

Después de cada destino, el workflow llama `GET /api/health` con reintentos.
Si no responde, falla. El job `despliegue-ok` (445-471) resume y es el gate.

**Frase de 20 segundos:**

> “Docker no se versiona como imagen: se versiona la receta. En desarrollo el
> compose levanta PostgreSQL 17 con pgvector en el puerto 5434 y los datos van a
> un volumen externo. En Oracle, el `Dockerfile` y el compose de producción viven
> en el servidor; el pipeline entra por SSH, reconstruye la imagen, levanta el
> contenedor, migra y verifica `/api/health`. En AWS es systemd y en Vercel es
> serverless. Lo mismo que corre en local es lo que corre en producción.”

---

## 2. Automatización de migraciones

### 2.1 Por qué las migraciones son código

Las migraciones están en `api/migrations/`:

- `0001_initial.py`: esquema inicial.
- `0002_new_tables_and_appointment_fields.py`: tablas y campos nuevos.
- `0003_normalize_evidence_photos_jsonb.py`: convierte
  `appointments.evidence_photos` de `json` a `jsonb` en PostgreSQL.

La `0003` es el mejor ejemplo para explicar por qué una migración no es un
trámite. El docstring (líneas 1-12) dice que la base original de Flask creó la
columna como `json`, pero Django/psycopg2 solo registra el decodificador nativo
para `jsonb`; al leer una fila, psycopg2 devuelve una lista y `JSONField` intenta
`json.loads(lista)` → `TypeError` → HTTP 500. La migración lo corrige con
`ALTER TABLE ... TYPE jsonb USING ...` y es idempotente.

**Qué decir:** “Una migración no es solo crear tablas: también corrige
incompatibilidades de tipos entre el motor viejo y el nuevo. Esta migración
evita un 500 real en `/api/appointments`.”

### 2.2 Workflow `Migraciones` (`.github/workflows/migraciones.yml`)

Se ejecuta en cada PR a `main`, push a `main`/`dev_Andres` y manual. No toca la
base real: los PostgreSQL/MySQL son contenedores efímeros del runner.

| Job | Qué ejecuta | Qué demuestra | Líneas |
|---|---|---|---|
| `migraciones-pendientes` | `manage.py check`, `makemigrations --check --dry-run`, `showmigrations api`, `migrate --plan` | No hay modelos cambiados sin migración | 29-54 |
| `migrar-sqlite` | `migrate`, `migrate --check`, `migrate api zero`, `migrate` | Aplica desde cero y es reversible | 56-81 |
| `migrar-postgres` | Servicio `pgvector/pgvector:pg17`, `migrate`, `migrate --check`, verifica `evidence_photos` como `jsonb`, reversibilidad | El esquema funciona en PostgreSQL real | 83-125 |
| `migrar-mysql` | Servicio `mysql:8.4`, `migrate`, `migrate --check` | El mismo código funciona en MySQL | 127-162 |
| `migraciones-ok` | `test` de los 4 resultados | Gate único para la rama | 164-180 |

La verificación de `jsonb` (líneas 118-120) es una consulta real a
`information_schema.columns`; no es un `echo`:

```bash
python manage.py shell -c "from django.db import connection; cur = connection.cursor(); cur.execute(\"SELECT data_type FROM information_schema.columns WHERE table_name='appointments' AND column_name='evidence_photos'\"); row = cur.fetchone(); assert row and row[0] == 'jsonb', row; print('OK: appointments.evidence_photos es', row[0])"
```

### 2.3 Migraciones durante el despliegue

- **AWS** (`despliegue.yml` 200-203): `migrate --noinput` y `migrate --check`
  antes de reiniciar los servicios.
- **Oracle** (309-321): `docker compose exec -T api python manage.py migrate`
  dentro de un bucle de hasta 12 intentos, esperando a que la base del
  contenedor esté lista. Luego `migrate --check`.
- **Vercel** (413-423): si existe `PRODUCTION_DATABASE_URL`, migra Neon **antes**
  de publicar el frontend. Si no existe, avisa y despliega sin migrar.

**Por qué el bucle en Oracle:** el contenedor de la API puede arrancar antes que
PostgreSQL. Si migras de inmediato, falla por conexión. El `until` reintenta
cada 10 s hasta 12 veces; si no, falla el job. Eso evita despliegues a medias.

### 2.4 Cómo demostrarlo en vivo

**En GitHub (30 segundos):**

1. Repo → **Actions** → **Migraciones**.
2. Abre la última ejecución.
3. Muestra los 5 jobs en verde y entra a `migrar-postgres`.
4. Abre el paso “Verificar que evidence_photos quedó como jsonb”.

**En local (si no hay internet):**

```powershell
# ¿Hay modelos sin migración? Debe salir "No changes detected"
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run

# Ver el plan sin tocar la base
.\venv\Scripts\python.exe manage.py migrate --plan

# Aplicar y comprobar que no queda nada pendiente
.\venv\Scripts\python.exe manage.py migrate --noinput
.\venv\Scripts\python.exe manage.py migrate --check
```

> No ejecutes `migrate api zero` en la base real de desarrollo. Eso se hace en
> los contenedores efímeros del CI. Si quieres demostrar reversibilidad, usa
> SQLite o una base de pruebas.

---

## 3. Demo de pruebas: qué mostrar y con qué comando

### 3.1 Qué es real y qué está pendiente

| Nivel | Qué hay | Comando | Resultado real |
|---|---|---|---|
| Unitarias | 517 casos (390 funciones, varias parametrizadas) | `pytest -m unit -q` | `517 passed, 34 deselected` |
| Entregas del equipo | 40 casos base (10 por integrante) | `pytest api\tests\unit\equipo -q` | `40 passed` |
| Cobertura | `api/utils` + `api/services` | `coverage run ...` + `coverage report -m` | `TOTAL 1278 0 100%` |
| Integración (sin Docker) | 8 casos; 2 requieren PostgreSQL | `pytest -m integration -q` | `6 passed, 2 skipped` |
| Integración (PostgreSQL) | 8 casos reales | `pytest -m integration -q --create-db` | `8 passed` |
| Integración + contrato | 34 casos (8 + 26 de contrato) | `pytest api\tests\integration -q --create-db` | `34 passed` |
| Mutación | Roturas inyectadas | `mutar_entrega.py --integrante sebastian --ronda base` | `27/30` (90 %) |
| E2E | Specs Playwright aislados; flujo completo pendiente | `npm run test:e2e` en el frontend | **No ejecutado** |

**Regla de oro:** no digas “E2E pasó” si no lo ejecutaste. Di “E2E está
pendiente; el flujo lo demuestro manualmente en el navegador”.

### 3.2 Comandos copy-paste (PowerShell)

```powershell
# 1) Suite unitaria completa (sin Docker, ~8 s)
.\venv\Scripts\python.exe -m pytest -m unit -q

# 2) Entregas del equipo (las 20 base)
.\venv\Scripts\python.exe -m pytest api\tests\unit\equipo -q

# 3) Una entrega concreta, con nombres (para mostrar evidencia)
.\venv\Scripts\python.exe -m pytest api\tests\unit\equipo\integrante_1_validaciones -v
.\venv\Scripts\python.exe -m pytest api\tests\unit\equipo\integrante_2_seguridad -v

# 4) Cobertura
.\venv\Scripts\python.exe -m coverage erase
.\venv\Scripts\python.exe -m coverage run --source=api/utils,api/services -m pytest -m unit -q
.\venv\Scripts\python.exe -m coverage report -m

# 5) Integración sin Docker (2 se omiten)
.\venv\Scripts\python.exe -m pytest -m integration -q

# 6) Integración real con PostgreSQL (requiere Docker encendido)
docker start plomapp-postgres-pgvector
$env:TEST_USE_CONFIGURED_DB = '1'
.\venv\Scripts\python.exe -m pytest -m integration -q --create-db
Remove-Item Env:TEST_USE_CONFIGURED_DB

# 7) Integración + contrato (lo que corre el CI)
$env:TEST_USE_CONFIGURED_DB = '1'
.\venv\Scripts\python.exe -m pytest api\tests\integration -q --create-db
Remove-Item Env:TEST_USE_CONFIGURED_DB

# 8) Mutación de una entrega
.\venv\Scripts\python.exe scripts\mutar_entrega.py --integrante sebastian --ronda base

# 9) Contrato y duplicados
.\venv\Scripts\python.exe scripts\check_test_duplicates.py
.\venv\Scripts\python.exe scripts\check_entrega_equipo.py --integrante sebastian
```

Si quieres guardar la evidencia en un archivo:

```powershell
.\venv\Scripts\python.exe -m pytest -m unit -q 2>&1 | Tee-Object -FilePath evidencia_unitarias.txt
```

### 3.3 Qué abrir si te preguntan por el código

| Si preguntan por… | Abre… | Qué señalar |
|---|---|---|
| Validación de email | `api/tests/unit/utils/test_validators_email.py` | `parametrize` con válidos e inválidos; `assert ... is True/False` |
| Validación de contraseña | `api/tests/unit/utils/test_validators_password.py` | límite de 8 caracteres |
| Validación de teléfono | `api/tests/unit/utils/test_validators_phone.py` | válidos con `+57`, inválidos con letras |
| Una prueba con AAA y docstring | `api/tests/unit/equipo/integrante_1_validaciones/test_integrante_1_validaciones.py` | `Caso/Entrada/Esperado/Cubre`, Arrange-Act-Assert |
| JWT y decoradores | `api/tests/unit/equipo/integrante_2_seguridad/test_integrante_2_seguridad.py` | token, firma alterada, 401/403 |
| Registro/login/perfil | `api/tests/integration/test_int_01_auth_api.py` | 201, 200, 401 y que no se devuelve el password |
| Doble reserva | `api/tests/integration/test_int_02_appointments_api.py` | 201, luego 409 `SLOT_UNAVAILABLE` |
| pgvector | `api/tests/integration/test_int_03_pgvector.py` | `vector(512)`, índice HNSW, similitud 1.0 |
| Subida de evidencias | `api/tests/integration/test_int_04_uploads_jsonb.py` | PNG real 201; falso 400; >10 MB 400; JSONB como lista |
| Transiciones de estado | `api/tests/unit/services/test_appointment_service.py` | `pending→scheduled`, `completed` no se reabre |
| Contrato de API | `api/tests/integration/test_contract_api.py` | login, registro, `/api/services`, health, 405 |

### 3.4 Cómo explicar una prueba por dentro (60 segundos)

Abre `test_integrante_1_validaciones.py` y di:

> “Seguimos el patrón AAA. **Arrange**: preparo el dato (`email =
> 'carlos@plomaap.com'`). **Act**: llamo a la función real
> `validate_email(email)`. **Assert**: comparo con el oráculo, `is True`. No
> hay mocks ni `sleep`; si la función cambia, la prueba falla. El docstring
> declara `Cubre: api/utils/validators.py::validate_email`, y el script
> `check_entrega_equipo.py` verifica que ese símbolo exista y que se llame de
> verdad. La mutación va un paso más allá: rompe el símbolo a propósito y
> comprueba que la prueba lo detecte.”

Para una prueba de integración:

> “Aquí no pruebo una función aislada: uso el `client` de Django, hago un POST
> real a `/api/auth/register`, verifico 201, que el password no venga en la
> respuesta y que el token funcione en `/api/auth/profile`. La base la crea y
> la destruye pytest-django; no toco la base real.”

Para la doble reserva:

> “La vista abre una transacción y bloquea la fila con `select_for_update`
> (`api/views/appointment_views.py` 178-225). La segunda petición entra después
> del primer commit, ve el slot ocupado y responde 409. La prueba lo demuestra
> con dos POST idénticos y luego cuenta las filas: solo queda una.”

### 3.5 E2E: cómo manejarlo sin mentir

En este repo hay dos specs aislados en `andres/e2e/` (no versionados):

- `e2e_andres_01_homes.spec.js`
- `e2e_andres_02_addresses.spec.js`

Usan `@playwright/test` y leen `E2E_CLIENT_EMAIL` / `E2E_CLIENT_PASSWORD`. Si
faltan, el spec se **omite**. El flujo E2E-01..E2E-08 del plan versionado
(login, agendar, técnico, admin) **no está automatizado**.

**Opción recomendada:** haz la demo manual en el navegador y dilo así:

> “El E2E automatizado está pendiente: tengo los specs base de Playwright, pero
> el flujo completo requiere sembrar la base E2E y las credenciales. Lo que sí
> puedo demostrar es el flujo manual: inicio sesión, consulto el catálogo,
> agendo y verifico la cita en ‘Mis citas’.”

Pasos de la demo manual:

1. Abre el frontend (`https://plomaap-react.vercel.app` o `localhost:5173`).
2. Inicia sesión con el usuario sembrado.
3. Muestra el catálogo (`/servicios`) y el detalle.
4. Agenda una cita en una fecha futura y hora libre.
5. Ve a “Mis citas” y muestra la tarjeta con estado `Pendiente`.
6. Si hay tiempo, entra como técnico y cambia el estado.

**No digas** “8/8 E2E aprobadas”. Di “0/8 automatizadas; flujo manual
demostrado”.

### 3.6 El plan de 72 casos: mapa honesto

| Bloque del plan | Qué existe realmente | Estado |
|---|---|---|
| UNIT-01..05 email/password | `test_validators_email.py`, `test_validators_password.py`, `ValidatorUnitTests` | ✅ Equivalente |
| UNIT-06 hash de contraseña | `DomainUnitTests::test_password_hash_verifies_without_storing_plaintext` | ✅ Equivalente |
| UNIT-07..08 `resolver_username` | No existe esa función; el login se cubre en INT-01 y contrato | ⚠️ Equivalente distinto |
| UNIT-09..10 rol por defecto/choices | No hay test de `full_clean()` de rol; los roles se usan en integración/equipo | ⚠️ Parcial |
| UNIT-11..20 modelo `Servicio`, precio, formato, filtro | No hay unit tests del modelo `Service`; el listado se cubre en `test_services_listing_matches_contract` | ⚠️ Parcial |
| UNIT-21..30 técnico/disponibilidad | `test_appointment_service.py` y `AppointmentServiceUnitTests` | ✅ Equivalente |
| UNIT-31..40 solicitud/estado/costos | `validate_appointment_transition` y transiciones; no existe `calcular_costo_total` | ⚠️ Parcial |
| INT-01..06 auth | `test_int_01_auth_api.py` + contrato | ✅ Equivalente |
| INT-07..12 CRUD de servicios | Solo listado; no hay POST/PATCH de admin | ⚠️ Parcial |
| INT-13..18 endpoints de técnicos | Sin tests de endpoints; sí servicios de disponibilidad | ⚠️ Parcial |
| INT-19..24 `/api/solicitudes` | No existe esa ruta; el equivalente es `/api/appointments` (INT-02) | ⚠️ Equivalente distinto |
| E2E-01..08 | No automatizados | ❌ Pendiente |

**Cómo responder si te piden un caso que no existe:**

> “Ese caso está en la matriz de diseño, pero el backend implementa el
> equivalente con otro nombre. Te muestro la prueba real que cubre el mismo
> comportamiento.”

Y si no hay equivalente:

> “Ese caso está pendiente de automatizar; lo tengo identificado en el plan,
> pero no lo presento como ejecutado.”

### 3.7 Guion de 3 minutos para la demo de pruebas

1. **Minuto 0:00-0:40** — `pytest -m unit -q` → “517 pruebas, 100 % de
   cobertura en utils/services, sin Docker”.
2. **Minuto 0:40-1:10** — `pytest api\tests\unit\equipo -q` → “40 pruebas base
   del equipo; cada una con contrato y mutación”.
3. **Minuto 1:10-1:40** — abre una prueba y explica AAA + `Cubre:`.
4. **Minuto 1:40-2:20** — `pytest -m integration -q` → “6 pasan y 2 se omiten
   sin PostgreSQL; con Docker son 8”.
5. **Minuto 2:20-2:50** — `pytest api\tests\integration -q --create-db` →
   “34: 8 de integración + 26 de contrato”.
6. **Minuto 2:50-3:00** — “E2E pendiente; lo demuestro manual”.

---

## 4. Preguntas trampa y respuestas cortas

**¿Dónde está el Dockerfile?**
> “El de producción está en el servidor Oracle, en `/home/ubuntu/plomaap/`, y
> está documentado en `docs/despliegue/DESPLIEGUE_COMPLETO.md` 828-877. El repo
> versiona el compose de la base de desarrollo y el código; la imagen de la API
> se reconstruye con `docker compose build api` en el despliegue.”

**¿Por qué no versionan la imagen?**
> “Porque la imagen se reconstruye desde el `Dockerfile` y el tag
> `pgvector/pgvector:pg17`. Versionar binarios de imagen infla el repo y no
> garantiza reproducibilidad; el tag y el Dockerfile sí.”

**¿Las migraciones se ejecutan solas?**
> “Sí. En cada PR corre `Migraciones` con `makemigrations --check` y migración
> desde cero en SQLite/PostgreSQL/MySQL, incluida reversibilidad. En el
> despliegue, AWS y Oracle ejecutan `migrate --noinput` + `migrate --check`;
> Vercel migra Neon antes de publicar.”

**¿Qué pasa si una migración falla?**
> “El job `migraciones-ok` falla y el PR no se puede mergear. En Oracle el
> `migrate` reintenta 12 veces por si la base aún no está lista; si no, el
> despliegue falla y no reinicia la API. Después se valida `/api/health`.”

**¿Por qué 517 pruebas y el plan de 72 casos dice 40/72?**
> “El plan es la matriz de diseño; 517 es la suite de regresión completa. El
> plan de entrega del equipo tiene 40 casos base; los 517 incluyen regresión,
> validadores, servicios, integración y contrato.”

**¿Cobertura 100 % de todo el backend?**
> “No. Es 100 % sobre `api/utils` y `api/services`, que es la capa unitaria. Las
> vistas y controladores se cubren con integración y contrato, no con
> cobertura de líneas.”

**¿Los E2E pasaron?**
> “No. Están pendientes de automatizar; tengo specs base de Playwright y hago
> la demostración manual. No los presento como aprobados.”

**¿Por qué usan PostgreSQL y MySQL si producen en PostgreSQL?**
> “Porque el mismo código debe funcionar en los tres motores que soporta el
> proyecto y porque el CI detecta diferencias de tipos (por ejemplo, `jsonb` vs
> `json`). Es una prueba de portabilidad, no solo de producción.”

---

## 5. Enlaces rápidos

- Guion principal: `docs/sustentacion/00_GUION_SUSTENTACION.md`
- Técnicas de prueba: `docs/sustentacion/07_TECNICAS_DE_PRUEBA.md`
- Workflow de pruebas: `.github/workflows/pruebas.yml`
- Workflow de migraciones: `.github/workflows/migraciones.yml`
- Workflow de despliegue: `.github/workflows/despliegue.yml`
- Despliegue Oracle: `docs/despliegue/DESPLIEGUE_COMPLETO.md` 786-888
- Diagrama de despliegue: `docs/despliegue/DIAGRAMA_DESPLIEGUE.md`
- Plan versionado: `docs/pruebas/Plan_de_Pruebas_PlomApp_SENA_entrega_equipo.xlsx`
- Contrato de entregas: `docs/pruebas/CONTRATO_PRUEBAS_PENDIENTES.md`
