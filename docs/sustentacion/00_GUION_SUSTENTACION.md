# Guion de sustentación — PlomApp Backend (Django)

> **Para quién es este documento:** para ti, que vas a exponer el proyecto hoy.
> Léelo de arriba a abajo una vez, marca lo que vas a mostrar y ensaya la demo.
> Todo lo que aparece aquí existe en el repositorio y está referenciado con
> **archivo + línea** para que lo abras en vivo sin buscar.

---

## 0. Resumen en 60 segundos (memorízalo)

> "PlomApp es una API REST headless construida en Django que migra 1:1 un backend
> Flask. Atiende autenticación JWT, passkeys, agenda de citas con bloqueo de
> doble reserva, hogares, favoritos, embeddings con pgvector y búsqueda híbrida.
> Está desplegada en tres plataformas (Vercel serverless, AWS EC2 con nginx y dos
> Gunicorn, y Oracle Cloud con Docker + Caddy), todas contra la misma base Neon
> PostgreSQL con pgvector. Tiene 517 pruebas unitarias, 100 % de cobertura en la
> capa de servicios/utilidades, pruebas de integración reales, mutación de código
> y un pipeline de GitHub Actions que valida calidad, migraciones y despliegue.
> La documentación incluye diagrama UML de despliegue, modelo de calidad ISO
> 25010, planes de instalación/respaldo/migración/capacitación y tres manuales."

**Palabras que debes decir sí o sí:** *contrato de API, JWT, pgvector, CI/CD,
despliegue multi-nube, pruebas unitarias/integración/mutación, cobertura, UML.*

---

## 1. Checklist oficial → dónde está la evidencia → qué muestras

| Ítem que evalúan | Evidencia en el repositorio | Qué abres en vivo |
|---|---|---|
| **VI. Técnica de pruebas de software** | `TESTING.md`; `pytest.ini`; `api/tests/unit/`; `api/tests/integration/`; `scripts/mutar_entrega.py`; `.github/workflows/pruebas.yml` | Terminal con `pytest -m unit -q` y cobertura; luego `TESTING.md` y el job `calidad`/`mutacion` |
| **VI. Plan de instalación, respaldo, migración y capacitación** | `docs/sustentacion/02_PLANES_OPERACION.md`; `README.md` (instalación y respaldos); `docs/despliegue/DESPLIEGUE_COMPLETO.md` | El plan de operación y el comando de `pg_dump`/`pg_restore` del README |
| **VI. Modelo de calidad** | `docs/sustentacion/01_MODELO_DE_CALIDAD.md` | La tabla ISO/IEC 25010 y sus métricas (cobertura, mutación, latencia, disponibilidad) |
| **VI. Manuales de instalación, técnico y de usuario** | `docs/sustentacion/03_MANUAL_INSTALACION.md`, `04_MANUAL_TECNICO.md`, `05_MANUAL_USUARIO.md` | El índice de los tres manuales y una página de cada uno |
| **VI. Despliegue según UML (diagrama de despliegue)** | `docs/despliegue/diagrama_despliegue.svg`; `diagrama_despliegue.mmd`; `DIAGRAMA_DESPLIEGUE.md`; `README.md` líneas 22-112 | El SVG en el navegador y el archivo Mermaid editable |
| **VI. Control de versiones** | `.git/`; ramas `main`, `dev_Andres`, `Dairon`, `Kevin`, `Sebastian`; `.github/CODEOWNERS`; `pull_request_template.md`; `docs/sustentacion/06_CONTROL_DE_VERSIONES.md` | `git log --oneline --graph`, una PR en GitHub y la protección de `main` |

> **Truco:** ten esta tabla impresa. Cuando el evaluador pregunte por un ítem,
> di "está en la fila X, lo evidencio con este archivo y esta demo".

---

## 2. Preparación 30 minutos antes (checklist técnico)

### 2.1 Enciende el entorno local

```powershell
cd C:\Users\Anrid\backend_plomaap

# 1) Base de datos de desarrollo (Docker Desktop debe estar abierto)
docker start plomapp-postgres-pgvector
docker ps

# 2) Dependencias y migraciones
.\venv\Scripts\Activate.ps1
python manage.py migrate --check
python manage.py check

# 3) Servidor local en el puerto 5000 (déjalo en una terminal aparte)
python manage.py runserver 0.0.0.0:5000
```

Comprueba en otra terminal:

```powershell
curl.exe -s http://localhost:5000/api/health
```

Debe responder `{"status": "healthy", ..., "database": "connected"}`.
Si dice `disconnected`, el contenedor no está arriba: vuelve a `docker start`.

### 2.2 Deja estas pestañas abiertas en el navegador (en este orden)

1. `https://plomaap-react.vercel.app` — frontend en vivo.
2. `https://plomaap-api.vercel.app/api/health` — API Vercel.
3. `https://plomaap.duckdns.org/api/health` — API AWS.
4. `https://lifeosandres.duckdns.org/plomaap-api/api/health` — API Oracle.
5. `https://plomaaplb.158-247-126-81.nip.io/stats` — dashboard HAProxy (admin / plomaap2026).
6. `https://github.com/Ricy24/plomaap_django` — repositorio.
7. `https://github.com/Ricy24/plomaap_django/actions` — pipelines.
8. `https://github.com/Ricy24/plomaap_django/blob/main/docs/despliegue/diagrama_despliegue.svg` — diagrama UML.
9. Tu editor con estos archivos listos: `README.md`, `TESTING.md`, `api/urls.py`, `api/views/appointment_views.py`, `.github/workflows/pruebas.yml`, `.github/workflows/despliegue.yml`.

### 2.3 Deja la terminal con estas salidas ya generadas (no esperes en vivo)

```powershell
# Suite unitaria (tarda ~10 s, pero mejor tenerla lista)
python -m pytest -m unit -q

# Cobertura (deja el reporte a la vista)
python -m coverage erase
python -m coverage run --source=api/utils,api/services -m pytest -m unit -q
python -m coverage report -m
```

Salida esperada (verificada hoy):

```text
517 passed, 34 deselected
TOTAL    1278      0   100%
```

> **No muestres el archivo `.env`** en pantalla. Si necesitas enseñar variables,
> abre `.env.example`, que solo tiene placeholders.

### 2.4 Ensayo de la demo (5 minutos)

1. Health check local y en las tres nubes.
2. Login con un usuario de prueba.
3. Crear una cita y provocar un `409` de doble reserva.
4. Abrir el dashboard de HAProxy y señalar los dos backends `UP`.
5. Abrir una ejecución de GitHub Actions y mostrar los jobs.

Si algo falla en vivo, tienes el **plan B** en la sección 8.

---

## 3. Guion minuto a minuto (20 minutos)

### Minuto 0-1 — Contexto

**Di:**

> "El proyecto nace de la necesidad de digitalizar la contratación de servicios
> del hogar (plomería, electricidad, etc.). El equipo migró el backend de Flask a
> Django conservando exactamente el mismo contrato de API para no tocar el
> frontend React. Es una API headless: toda la autenticación es JWT y no usa el
> panel de administración de Django."

**Muestra:** `README.md` líneas 12-20 y los badges de las líneas 3-10.

**No te enredes** explicando Flask vs Django; di "migración 1:1, mismo contrato".

---

### Minuto 1-4 — Arquitectura y despliegue UML (ítem 5)

**Abre:** `docs/despliegue/diagrama_despliegue.svg` en el navegador (se ve grande
y profesional) y ten al lado `docs/despliegue/DIAGRAMA_DESPLIEGUE.md`.

**Qué señalar con el puntero, en este orden:**

1. **Cliente** (navegador React) → HTTPS 443.
2. **Vercel**: frontend `plomaap-react` y API serverless `plomaap-api`.
3. **AWS EC2**: nginx como balanceador round-robin entre dos Gunicorn
   (`:8000` y `:8001`), TLS con Let's Encrypt.
4. **Oracle Cloud**: Docker + Caddy + Gunicorn, y **HAProxy** como balanceador
   global entre Oracle y AWS con health checks cada 10 s.
5. **Neon**: una sola base PostgreSQL + pgvector compartida por los tres backends.
6. **CI/CD**: GitHub Actions (Pruebas, Migraciones, Despliegue).
7. **SaaS**: Cloudinary (avatares), Zoho SMTP (correos), Gemini (NLU), Voyage
   (embeddings), Google Identity (OAuth).

**Di:**

> "El diagrama es de despliegue, no de clases: responde qué artefacto corre en
> qué nodo, con qué puerto y protocolo. La fuente editable está en Mermaid y el
> SVG se genera desde ahí, así que la documentación y la infraestructura no se
> separan."

**Si preguntan por los puertos:** están en la matriz de conexiones del documento,
sección 4 (`DIAGRAMA_DESPLIEGUE.md` líneas 166-204).

**Código que respalda el diagrama:**

- Entry point serverless: `index.py` líneas 20-24 (`DJANGO_SETTINGS_MODULE` y `get_wsgi_application()`).
- Ruteo de Vercel: `vercel.json` líneas 3-17 (`@vercel/python` y `/(.*)`).
- Balanceo local AWS: `README.md` líneas 53-58 (`upstream` con `max_fails=3`).
- Base de datos: `config/settings.py` líneas 85-156 (resolución de `DATABASE_URL`).

---

### Minuto 4-8 — Demo en vivo de la API (ítem 5 y 1)

Hazlo con `curl` para que se vea el JSON crudo, y luego repite en el frontend.

#### 1) Health check

```powershell
curl.exe -s http://localhost:5000/api/health
```

**Di:** "El health check consulta la base con `SELECT 1` y devuelve el estado de
la conexión. Es el mismo endpoint que usan nginx, HAProxy y el pipeline para
decidir si un backend está vivo."

**Código:** `api/views/health_views.py` líneas 10-26.

#### 2) Login (JWT)

```powershell
$body = '{"email":"carlos@plomaap.com","password":"123456","role":"technician"}'
$login = curl.exe -s -X POST http://localhost:5000/api/auth/login `
  -H "Content-Type: application/json" -d $body | ConvertFrom-Json
$token = $login.token
$token.Substring(0, 30)
```

**Di:** "El token es HS256, con el id del usuario en el claim `sub` como texto y
expiración configurable (24 h). El mismo token que emitía Flask sigue siendo
válido porque se conservó el secreto y el formato."

**Código:** `api/utils/jwt_utils.py` líneas 14-22 (firma) y 25-36 (validación).

#### 3) Endpoint protegido y rol

```powershell
curl.exe -s http://localhost:5000/api/admin/dashboard `
  -H "Authorization: Bearer $token"
```

Con un token de cliente debe dar `403`; sin token, `401`. **Di:** "Los roles se
validan con decoradores; además de la firma se comprueba que el usuario exista y
esté activo."

**Código:** `api/utils/decorators.py` líneas 44-59 (`jwt_required_custom`) y
87-102 (`admin_only`).

#### 4) Agenda: doble reserva (la joya de la demo)

```powershell
# 1) Consulta disponibilidad
curl.exe -s "http://localhost:5000/api/appointments/availability?date=2026-12-15&service_id=1"

# 2) Crea una cita (usa un técnico y horario libres)
$cita = '{"technician_id":2,"service_id":1,"date":"2026-12-15","time":"10:00","address":"Calle 1 #2-3"}'
curl.exe -s -X POST http://localhost:5000/api/appointments `
  -H "Content-Type: application/json" -H "Authorization: Bearer $token" -d $cita

# 3) Repite exactamente la misma cita: debe responder 409 SLOT_UNAVAILABLE
curl.exe -s -X POST http://localhost:5000/api/appointments `
  -H "Content-Type: application/json" -H "Authorization: Bearer $token" -d $cita
```

**Di mientras se ejecuta:**

> "La creación está dentro de `transaction.atomic()` y hace
> `select_for_update()` sobre las citas del técnico en esa fecha. Si dos usuarios
> intentan el mismo horario al mismo tiempo, la segunda transacción espera el
> lock, ve el conflicto y recibe 409. No hay doble reserva."

**Código exacto:** `api/views/appointment_views.py` líneas 178-225. Señala el
`with transaction.atomic():`, el `select_for_update()` y el `status=409`.

#### 5) Subida de evidencia (seguridad)

```powershell
curl.exe -s -X POST http://localhost:5000/api/upload/evidence `
  -H "Authorization: Bearer $token" -F "image=@C:\ruta\foto.png"
```

**Di:** "No se valida solo la extensión: se leen los primeros bytes y se compara
la firma real del PNG/JPEG/GIF/WebP; además se limita a 10 MB y se guarda con
nombre UUID."

**Código:** `api/views/upload_views.py` líneas 12-37 y 55.

#### 6) Frontend

Abre `https://plomaap-react.vercel.app`, inicia sesión y muestra la agenda. Con
eso demuestras que el contrato no se rompió.

---

### Minuto 8-12 — Técnica de pruebas (ítem 1)

**Abre:** `TESTING.md` y la terminal.

#### 1) Pirámide de pruebas (dilo, no lo dibujes)

> "Aplicamos una pirámide: **unitarias** para funciones puras y servicios con
> dobles de prueba; **integración** contra PostgreSQL real con pgvector;
> **contrato de API** para verificar rutas, métodos y códigos; **E2E** con
> Playwright en el frontend; y **mutación** para medir si las pruebas realmente
> detectan fallos, no solo si pasan."

#### 2) Suite unitaria

```powershell
python -m pytest -m unit -q
```

Salida: `517 passed, 34 deselected`. **Di:** "Corre en SQLite en memoria, sin
Docker ni red; las llamadas a Voyage, Gemini y SMTP están simuladas, por eso
tarda segundos y es reproducible."

**Archivo:** `pytest.ini` líneas 1-9 (marcadores `unit`, `integration`, `e2e`).

#### 3) Cobertura

```powershell
python -m coverage erase
python -m coverage run --source=api/utils,api/services -m pytest -m unit -q
python -m coverage report -m
```

Salida: `TOTAL 1278 0 100%`. **Di:** "El pipeline falla si baja de 100 %
(`--fail-under=100`). La cobertura se mide sobre `api/utils` y `api/services`;
las vistas se cubren con integración/contrato."

**Código:** `.github/workflows/pruebas.yml` líneas 73-84.

#### 4) Una prueba por dentro (explica Arrange-Act-Assert)

Abre `api/tests/unit/equipo/integrante_1_validaciones/test_integrante_1_validaciones.py`
líneas 1-45.

**Di:**

> "Cada prueba tiene un docstring con Caso, Entrada, Esperado y Cubre. Se sigue
> Arrange-Act-Assert y se compara un valor real, no se limita a comprobar que no
> explota. El script de contrato valida nombres, símbolos y que el assert sea
> real."

**Código:** `scripts/check_entrega_equipo.py` (validación) y
`docs/pruebas/CONTRATO_PRUEBAS_PENDIENTES.md` líneas 55-100 (reglas).

#### 5) Mutación (lo que casi nadie muestra)

```powershell
python scripts/mutar_entrega.py --integrante andres --ronda base
```

**Di:**

> "El script rompe a propósito el símbolo que la prueba declara en `Cubre:` y
> vuelve a ejecutarla. Si la prueba sigue pasando, no detectó el fallo y no
> cuenta. Se exige detectar al menos el 60 % de las roturas. Así medimos la
> calidad de la prueba, no solo que exista."

**Código:** `scripts/mutar_entrega.py` (líneas 435-445: opciones `--integrante`,
`--ronda`, `--detalle`); `TESTING.md` líneas 84-89.

#### 6) Integración real con pgvector

```powershell
$env:TEST_USE_CONFIGURED_DB = '1'
python -m pytest -m integration -q --create-db
Remove-Item Env:TEST_USE_CONFIGURED_DB
```

**Di:** "Django crea una base `test_plomapp` y la destruye; la base real no se
toca. INT-03 crea la extensión `vector`, convierte la columna a `vector(512)` y
crea el índice HNSW. INT-02 prueba la doble reserva con dos peticiones."

**Código:** `TESTING.md` líneas 102-145; `api/tests/integration/`.

#### 7) Verificación completa local

```powershell
python scripts/verificar_todo.py
```

**Di:** "Este script ejecuta lo mismo que el pipeline: duplicados, contrato,
unitarias, cobertura, integración, mutación, ruff y bandit."

**Código:** `scripts/verificar_todo.py` líneas 66-129.

> **Consejo:** si solo tienes 4 minutos, muestra `pytest`, `coverage` y una prueba
> por dentro. La mutación menciónala con el comando, sin ejecutarla (tarda).

---

### Minuto 12-15 — GitHub Actions y control de versiones (ítems 1 y 6)

**Abre:** `https://github.com/Ricy24/plomaap_django/actions`.

#### 1) Los tres workflows

| Workflow | Archivo | Disparador | Qué demuestra |
|---|---|---|---|
| **Pruebas** | `.github/workflows/pruebas.yml` | PR a `main`, push a `main`/`dev_Andres`, manual | Calidad, unitarias en SQLite/PostgreSQL/MySQL, integración, mutación, informe |
| **Migraciones** | `.github/workflows/migraciones.yml` | Igual + manual | No faltan migraciones, se aplican desde cero en 3 motores, `jsonb` y reversibilidad |
| **Despliegue** | `.github/workflows/despliegue.yml` | Push a `main`, manual | AWS + Oracle + Vercel, migración remota y health checks |

**Código:** `pruebas.yml` líneas 23-50 (job `calidad`), 52-84 (`unit-sqlite` y
cobertura), 86-128 (PostgreSQL), 130-173 (MySQL), 175-215 (integración),
217-235 (mutación), 284-304 (gate `required`).

**Di:**

> "No es un solo job: son siete jobs en paralelo y un gate `required` que falla
> si cualquiera falla. La suite se ejecuta en tres motores para detectar SQL
> específico de un motor. Las migraciones se validan aparte porque un fallo de
> esquema no se detecta con pruebas unitarias."

#### 2) Ejecuta un workflow manualmente (si hay tiempo)

```powershell
gh workflow run migraciones.yml
gh run watch
```

O en la UI: **Actions → Migraciones → Run workflow**. Muestra el job
`migraciones-pendientes` y el paso `makemigrations --check --dry-run`.

**Di:** "Un `makemigrations --check` en rojo significa que alguien cambió un
modelo y no generó la migración; el pipeline lo bloquea antes de llegar a
producción."

#### 3) Control de versiones

```powershell
git log --oneline --graph --all -20
git branch -a
git remote -v
git status
```

**Di:**

> "Usamos Git con ramas por integrante (`dev_Andres`, `Dairon`, `Kevin`,
> `Sebastian`) y `main` protegida. Los mensajes siguen Conventional Commits
> (`feat:`, `fix:`, `ci:`, `docs:`, `refactor:`). Cada cambio entra por Pull
> Request con plantilla, revisión obligatoria de CODEOWNERS y checks en verde.
> No se permite push directo ni force push."

**Código:** `.github/CODEOWNERS` (todo asignado a `@Ricy24`),
`.github/pull_request_template.md` (checklist), `CONTRIBUTING.md` líneas 37-43.

**Si preguntan por la protección de `main`:**

```powershell
gh api repos/Ricy24/plomaap_django/branches/main/protection
```

Di: "Exige los checks `calidad`, `unit-sqlite`, `unit-postgres`, `unit-mysql`,
`integration-postgres`, `mutacion` y `required`, además de aprobación del
responsable y rama actualizada."

---

### Minuto 15-18 — Despliegue y operación (ítems 5 y 2)

#### 1) Muestra los health checks en vivo

```powershell
curl.exe -s https://plomaap-api.vercel.app/api/health
curl.exe -s https://plomaap.duckdns.org/api/health
curl.exe -s https://lifeosandres.duckdns.org/plomaap-api/api/health
curl.exe -s https://plomaaplb.158-247-126-81.nip.io/api/health
```

Los cuatro deben devolver `"status": "healthy"`.

#### 2) Balanceador global y failover

Abre `https://plomaaplb.158-247-126-81.nip.io/stats`. Señala:

- **Oracle** y **AWS** en `UP`, peso 2:2.
- Health check `GET /api/health` cada 10 s, `fall 3`, `rise 2`.
- Si un backend cae, HAProxy deja de enviarle tráfico y el otro absorbe.

**Di:** "El balanceador global corre en la VPS Always Free de Oracle. Caddy
termina TLS y HAProxy reparte entre Oracle y AWS. Vercel queda como respaldo
lógico. Esto demuestra alta disponibilidad sin pagar un ALB."

**Código:** `docs/despliegue/DIAGRAMA_DESPLIEGUE.md` líneas 93-117 (Oracle,
Caddy, HAProxy) y 366-375 (flujo y failover).

#### 3) Cómo funciona el CD

**Abre:** una ejecución de **Despliegue** en Actions (la última terminó en verde).

**Explica el flujo con el archivo abierto** (`.github/workflows/despliegue.yml`):

1. `preparar` (líneas 53-160): resuelve destino (`todos`/`aws`/`oracle`/`vercel`),
   valida la rama y comprueba qué secretos existen. Si faltan, omite el destino
   con aviso; solo falla si elegiste manualmente uno concreto.
2. `desplegar-aws` (162-219): comprueba el puerto 22; si responde, hace
   `git fetch`, `reset --hard`, `pip install`, `migrate --check`,
   `collectstatic`, `systemctl restart plomaap plomaap2`, `nginx reload` y
   verifica `/api/health` con reintentos.
3. `desplegar-oracle` (270-336): Docker Compose, `build`, `up -d`, migración con
   reintentos (espera a que Neon esté disponible) y `collectstatic`.
4. `desplegar-vercel` (394-444): migra Neon con `PRODUCTION_DATABASE_URL` y
   ejecuta `vercel deploy --prod`.
5. `despliegue-ok` (445-471): falla si algún destino terminó en error.

**Di:**

> "El despliegue está serializado con `concurrency: despliegue-produccion` para
> que dos pushes no se pisen. No espera a `Pruebas` porque la protección de
> `main` ya exige los checks al mergear; así una entrega del equipo en rojo no
> bloquea la publicación. Si un servidor no tiene SSH público, se instala un
> runner self-hosted dentro y se activa con `AWS_RUNNER=self-hosted`."

**Código:** `.github/SELF_HOSTED_RUNNERS.md` y
`scripts/instalar_runner_github.sh`.

#### 4) Planes de operación (ítem 2)

**Abre:** `docs/sustentacion/02_PLANES_OPERACION.md`.

Muestra solo la tabla resumen:

| Plan | Qué garantiza | Dónde está el detalle |
|---|---|---|
| Instalación | Reproducir el entorno desde cero en 15 min | Manual de instalación |
| Respaldo | RPO 24 h / RTO 2 h con `pg_dump -Fc` + Neon | Sección 3 del plan |
| Migración | Pasar de Flask/SQLite a Django/PostgreSQL sin perder datos | Sección 4 del plan |
| Capacitación | Formar al equipo y usuarios en 3 sesiones | Sección 5 del plan |

**Di:** "El respaldo se hace con `pg_dump` formato custom y se restaura en una
base nueva; Neon además tiene backups y branching. La migración ya se ejecutó:
las migraciones 0001 y 0002 se marcaron como aplicadas porque las tablas venían
de Flask, y la 0003 convirtió `evidence_photos` de `json` a `jsonb`."

**Código:** `README.md` líneas 211-228 (respaldo/restauración) y 246-269
(migraciones y seeds).

---

### Minuto 18-20 — Calidad, manuales y cierre (ítems 3 y 4)

**Abre:** `docs/sustentacion/01_MODELO_DE_CALIDAD.md`.

**Di:**

> "El modelo de calidad sigue ISO/IEC 25010. Las características que priorizamos
> son adecuación funcional, eficiencia, compatibilidad, usabilidad, fiabilidad,
> seguridad, mantenibilidad y portabilidad. Cada una tiene una métrica y una
> evidencia: cobertura 100 %, mutación ≥ 60 %, 517 pruebas, health checks,
> TLS en todos los dominios, bcrypt cost 12, JWT, rate limiting, y despliegue en
> tres plataformas."

**Abre:** el índice de los tres manuales y muestra una página:

- `03_MANUAL_INSTALACION.md`: requisitos, pasos, verificación.
- `04_MANUAL_TECNICO.md`: arquitectura, módulos, endpoints, operación.
- `05_MANUAL_USUARIO.md`: registro, login, agendar cita, evidencia, admin.

**Cierre:**

> "En resumen: el proyecto no solo funciona; está documentado, probado y
> desplegado. La misma base de código corre en tres nubes, el pipeline valida
> calidad y migraciones, y cada ítem de la rúbrica tiene un archivo y una demo.
> Gracias."

---

## 4. Fragmentos de código que debes tener listos (con línea exacta)

> Abre el archivo en el editor y usa `Ctrl+G` para ir a la línea. No hagas scroll
> en vivo.

### 4.1 Ruteo por método HTTP (contrato Flask)

`api/urls.py` líneas 47-57 y `api/utils/dispatch.py` líneas 12-27.

```python
# api/urls.py
path('health', methods(GET=health_views.health_check)),
path('auth/login', methods(POST=auth_views.login_route)),
```

```python
# api/utils/dispatch.py
def methods(**handlers):
    allowed = ', '.join(sorted(handlers.keys()))
    ...
    return JsonResponse({
        'error': 'Method not allowed',
        'message': f'{request.method} method is not allowed for this endpoint.',
    }, status=405, headers={'Allow': allowed_header})
```

**Qué decir:** "Django por defecto devuelve HTML en un 405; el contrato exige
JSON. Por eso hay un despachador propio que conserva rutas y métodos de Flask."

### 4.2 JWT compatible

`api/utils/jwt_utils.py` líneas 14-22.

```python
payload = {
    'sub': str(user_id),
    'iat': now,
    'exp': now + settings.JWT_ACCESS_TOKEN_EXPIRES,
}
return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
```

**Qué decir:** "El `sub` va como string, igual que Flask-JWT-Extended. Los tokens
emitidos antes de la migración siguen funcionando."

### 4.3 Autorización por rol

`api/utils/decorators.py` líneas 44-59 y 87-102.

```python
def jwt_required_custom(fn):
    @wraps(fn)
    def wrapper(request, *args, **kwargs):
        user, error = _load_user(request)
        if error is not None:
            return error
        if user.status != 'active':
            return JsonResponse({...}, status=401)
        return fn(request, user, *args, **kwargs)
    return wrapper
```

**Qué decir:** "No basta con que el token sea válido: el usuario debe existir y
estar activo. `admin_only` añade la comprobación de rol y devuelve 403."

### 4.4 Errores siempre JSON

`api/middleware.py` líneas 59-86.

```python
if (
    response.status_code in self.ERROR_STATUSES
    and not getattr(response, 'intentional_html', False)
    and 'json' not in (response.headers.get('Content-Type') or '')
):
    error, message = self.LABELS[response.status_code]
    response = JsonResponse(_body(error, message), status=response.status_code)
```

**Qué decir:** "Incluso con `DEBUG=True`, el frontend nunca recibe una página
HTML de error. La única excepción intencional es el HTML de verificación de
correo."

### 4.5 Doble reserva con lock

`api/views/appointment_views.py` líneas 178-225.

```python
with transaction.atomic():
    ...
    conflict = (
        Appointment.objects.select_for_update()
        .filter(
            technician_id=technician.id,
            date=appointment_date,
            time=time_value,
            status__in=['pending', 'scheduled', 'in_progress'],
        )
        .first()
    )
    if conflict:
        return JsonResponse({
            'success': False,
            'code': 'SLOT_UNAVAILABLE',
            'message': 'Este horario acaba de ser ocupado. ...',
        }, status=409)
```

**Qué decir:** "Es la diferencia entre 'consultar y luego insertar' (race
condition) y bloquear la fila dentro de una transacción. El 409 es parte del
contrato."

### 4.6 Contraseñas bcrypt

`api/models.py` líneas 66-78.

```python
salt = bcrypt.gensalt(rounds=12)
self.password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
...
return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))
```

**Qué decir:** "Coste 12, compatible con los hashes existentes de Flask. No se
guardan contraseñas en claro ni se usa el `auth` de Django."

### 4.7 Validación real de archivos

`api/views/upload_views.py` líneas 12-37.

```python
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}
MAX_EVIDENCE_BYTES = 10 * 1024 * 1024
_IMAGE_SIGNATURES = {
    'png': (b'\x89PNG\r\n\x1a\n',),
    'jpg': (b'\xff\xd8\xff',),
    ...
}
def _is_real_image(file, ext):
    head = file.read(12)
    file.seek(0)
    ...
```

**Qué decir:** "La extensión se puede falsificar; la firma binaria no. Se leen
los primeros 12 bytes y se compara con la firma del formato."

### 4.8 Health check

`api/views/health_views.py` líneas 10-26.

```python
with connection.cursor() as cursor:
    cursor.execute('SELECT 1')
    cursor.fetchone()
db_status = 'connected'
```

**Qué decir:** "No es un `return 200` falso: comprueba la base de datos. Por eso
HAProxy puede decidir si el backend está realmente sano."

### 4.9 Cobertura como gate

`.github/workflows/pruebas.yml` líneas 73-77.

```yaml
python -m coverage erase
python -m coverage run --source=api/utils,api/services -m pytest -m unit -q
python -m coverage report --fail-under=100 -m
```

**Qué decir:** "La cobertura no es un reporte decorativo: si baja de 100, el job
falla y el PR no se puede mergear."

### 4.10 Migración reversible

`.github/workflows/migraciones.yml` líneas 77-81 y 118-125.

```yaml
python manage.py migrate api zero --noinput
python manage.py migrate --noinput
python manage.py migrate --check
```

**Qué decir:** "No solo aplicamos migraciones: las revertimos y volvemos a
aplicar. Así detectamos dependencias ocultas y migraciones no reversibles."

---

## 5. Cómo hacer las pruebas (chuleta completa)

> Chuleta ampliada con Docker, migraciones y mapa del plan de 72 casos:
> [`08_CHULETA_DOCKER_MIGRACIONES_PRUEBAS.md`](08_CHULETA_DOCKER_MIGRACIONES_PRUEBAS.md).

### 5.1 Unitarias (rápidas, sin Docker)

```powershell
.\venv\Scripts\python.exe -m pytest -m unit -q
```

Esperado: `517 passed, 34 deselected`.

### 5.2 Entregas del equipo

```powershell
.\venv\Scripts\python.exe -m pytest api\tests\unit\equipo -q
.\venv\Scripts\python.exe scripts\check_test_duplicates.py
.\venv\Scripts\python.exe scripts\check_entrega_equipo.py --solo-pendientes
```

Esperado: 40 pruebas de equipo; duplicados OK. El contrato puede reportar
pendientes de Dairon y Kevin (ver sección 8).

### 5.3 Cobertura

```powershell
.\venv\Scripts\python.exe -m coverage erase
.\venv\Scripts\python.exe -m coverage run --source=api/utils,api/services -m pytest -m unit -q
.\venv\Scripts\python.exe -m coverage report -m
```

Esperado: `TOTAL 1278 0 100%`.

### 5.4 Integración con PostgreSQL + pgvector

```powershell
$env:TEST_USE_CONFIGURED_DB = '1'
.\venv\Scripts\python.exe -m pytest -m integration -q --create-db
Remove-Item Env:TEST_USE_CONFIGURED_DB
```

Esperado: **8 pruebas** con `-m integration` (6 pasan y 2 se omiten sin
PostgreSQL). Si ejecutas toda la carpeta `api/tests/integration` son **34**:
8 de integración + 26 de contrato. Con Docker encendido, las 8 pasan.

> Requiere Docker Desktop y el contenedor `plomapp-postgres-pgvector`
> (`docker start plomapp-postgres-pgvector`). Si no está, las 2 pruebas de
> PostgreSQL se omiten; no fallan.

### 5.5 Mutación

```powershell
# Una ronda concreta
.\venv\Scripts\python.exe scripts\mutar_entrega.py --integrante andres --ronda base

# Todas las entregas presentes (lo que corre el CI)
.\venv\Scripts\python.exe scripts\mutar_entrega.py --todo
```

Esperado: detección ≥ 60 % (base) o ≥ 70 % (avanzada).

### 5.6 E2E del frontend (si te lo piden)

En este repo hay dos specs base en `andres/e2e/` (`@playwright/test`), pero el
flujo completo E2E-01..E2E-08 **no está automatizado**. En el repositorio React:

```powershell
npm run test:unit      # Vitest
npm run test:e2e       # Playwright (specs base; requieren variables)
```

Requiere backend y frontend levantados y las variables `E2E_CLIENT_*`,
`E2E_TECHNICIAN_*`, `E2E_ADMIN_*`. Si faltan, los casos se omiten y no cuentan
como exitosos. **No presentes E2E como aprobado**: haz la demo manual.

### 5.7 Verificación completa antes de subir

```powershell
.\venv\Scripts\python.exe scripts\verificar_todo.py
```

Con `--rapido` omite integración y mutación.

---

## 6. Cómo exponer GitHub Actions (paso a paso en la UI)

1. Entra al repo → pestaña **Actions**.
2. Muestra la lista de workflows a la izquierda: **Pruebas**, **Migraciones**,
   **Despliegue**.
3. Abre **Migraciones → Run workflow → main → Run**. Mientras corre, explica los
   jobs: `migraciones-pendientes`, `migrar-sqlite`, `migrar-postgres`,
   `migrar-mysql`, `migraciones-ok`.
4. Abre el job `migraciones-pendientes` y muestra el paso
   `No debe haber migraciones sin generar`.
5. Abre **Despliegue** y muestra una ejecución en verde. Señala el `environment`
   (`produccion-aws`, `produccion-oracle`, `produccion-vercel`) y los health
   checks.
6. Abre **Settings → Secrets and variables → Actions** y muestra solo los
   **nombres** de los secretos (nunca los valores): `AWS_HOST`, `AWS_USER`,
   `AWS_SSH_KEY`, `AWS_APP_DIR`, `ORACLE_*`, `VERCEL_*`,
   `PRODUCTION_DATABASE_URL`.
7. Si preguntan por runners: muestra `.github/SELF_HOSTED_RUNNERS.md` y explica
   que el runner se conecta por HTTPS saliente, sin abrir el puerto 22.

**Frase clave:** "Los workflows son código versionado; no se configuran a mano
en la UI. Eso hace el pipeline reproducible y auditable."

---

## 7. Cómo exponer el despliegue (sin improvisar)

### 7.1 Orden visual

1. Diagrama UML (SVG).
2. Health checks de las cuatro URLs.
3. Dashboard HAProxy con Oracle/AWS en `UP`.
4. Ejecución de **Despliegue** en Actions.
5. Log del job `desplegar-aws` o `desplegar-oracle` (sin secretos).
6. Rollback: `git revert` + push a `main` dispara el CD, o
   `gh workflow run despliegue.yml -f ref=<commit>`.

### 7.2 Frases que debes tener listas

- "Vercel es serverless: `index.py` envuelve el WSGI y `vercel.json` enruta todo
  a esa función; usa el host `-pooler` de Neon para no agotar conexiones."
- "AWS es la API de respaldo con nginx y dos Gunicorn; nginx hace round-robin y
  TLS; systemd reinicia los procesos si fallan."
- "Oracle corre Docker + Caddy + Gunicorn y además aloja HAProxy, el balanceador
  global con health checks activos y failover."
- "Las tres nubes comparten Neon, así que el balanceo es consistente: no hay
  bases divergentes."
- "El despliegue es idempotente: `git reset --hard`, `pip install`, `migrate`,
  `collectstatic`, reinicio y health check. Si el health check falla, el job
  falla y no se da por exitoso."

### 7.3 Si te piden demostrar el failover en vivo

No apagues un servidor de producción en la sustentación salvo que el evaluador lo
pida y estés seguro. En su lugar, muestra el dashboard y explica:

> "HAProxy tiene `fall 3` y `rise 2`: si un backend falla 3 chequeos seguidos, lo
> saca del pool; cuando vuelve a responder 2 veces, lo reintegra. El tráfico no
> se pierde porque el otro backend sigue atendiendo."

Si insisten, puedes bajar el contenedor de Oracle y mostrar cómo AWS sigue
respondiendo, pero **coordínalo antes** y ten claro cómo levantarlo de nuevo.

---

## 8. Riesgos reales detectados hoy (y cómo responder)

> Esta sección es importante: no mientas. Un evaluador valora más la honestidad
> técnica que un "todo está verde" falso.

### 8.1 El workflow `Pruebas` está en rojo en `main`

**Evidencia:** la última ejecución (`run 60`, commit `902fef9`) terminó en
`failure`; **Migraciones** y **Despliegue** terminaron en `success`.

**Causa:** el job `calidad` ejecuta `scripts/check_entrega_equipo.py` y el archivo
de Sebastián no cumple el contrato: los nombres de las 10 pruebas no son los del
contrato y no incluye los `Cubre:` con al menos 3 símbolos. Además, el job
`mutacion` no puede generar roturas para esa entrega porque no hay `Cubre:`.

**Cómo lo dices:**

> "El CD está verde y desplegando. El workflow de Pruebas está en rojo por una
> entrega individual del equipo que no cumple el contrato de nombres y símbolos;
> no es un fallo del código de producción. La suite completa local pasa 517/517
> y la cobertura está en 100 %. El gate está haciendo su trabajo: bloquea la
> entrega incompleta."

**Cómo lo arreglas después de la sustentación (no antes, si no hay tiempo):**
renombrar las 10 pruebas de
`api/tests/unit/equipo/integrante_2_seguridad/test_integrante_2_seguridad.py` a
los nombres de `docs/pruebas/CONTRATO_PRUEBAS_PENDIENTES.md` líneas 22-33 y
añadir docstrings con `Cubre:`. Luego:

```powershell
python scripts/check_entrega_equipo.py --integrante sebastian
python scripts/mutar_entrega.py --integrante sebastian --ronda base
```

### 8.2 Cobertura

**Estado:** corregida hoy. `api/utils/rate_limit.py` estaba al 0 % y bajaba el
total a 97 %. Se añadió
`api/tests/unit/utils/test_rate_limit.py` (7 pruebas) y la cobertura volvió a
**100 % (1278 sentencias, 0 sin cubrir)**. Si te preguntan, muestra ese archivo:
es un ejemplo de prueba de un decorador con cache y reloj simulado.

### 8.3 Entregas pendientes de Dairon y Kevin

`scripts/check_entrega_equipo.py` reporta `PENDIENTE` para Dairon (base y
avanzada) y Kevin (base y avanzada). **No es un fallo del pipeline**: el script
solo falla si una entrega presente no cumple; los pendientes se informan.
Dilo así: "La rúbrica individual de esos integrantes está pendiente; el código y
las pruebas de regresión sí están completos."

### 8.4 Disponibilidad de AWS/Oracle

Los jobs de despliegue comprueban el puerto 22 y omiten el destino con un aviso
si no responde. Si en la demo un health check de AWS falla, muestra los otros dos
y explica el failover; no te quedes en silencio.

### 8.5 Credenciales en pantalla

Nunca abras `.env`, `PRODUCTION_DATABASE_URL` ni el valor de un secreto. Si
necesitas mostrar configuración, usa `.env.example`.

---

## 9. Preguntas probables y respuestas cortas

**¿Por qué Django y no Flask?**
> Porque el equipo ya dominaba Django y aporta ORM, migraciones y estructura; se
> conservó el contrato para no tocar el frontend. La migración fue 1:1 y las
> pruebas de contrato lo garantizan.

**¿Por qué no usan el admin de Django?**
> Porque la API es headless y el panel `/admin/` es una superficie de ataque
> conocida. Toda la autenticación es JWT y el esquema queda idéntico al de Flask.

**¿Cómo evitan el doble agendamiento?**
> `transaction.atomic()` + `select_for_update()` sobre las citas del técnico; la
> segunda transacción ve el conflicto y devuelve 409.

**¿Cómo saben que las pruebas sirven?**
> Con mutación: se rompe el código a propósito y se exige detectar ≥ 60 % de las
> roturas. Además, el contrato exige asserts reales y nombres exactos.

**¿Qué pasa si se cae PostgreSQL?**
> `/api/health` devuelve `database: disconnected`; HAProxy saca el backend del
> pool y el otro sigue. Neon tiene backups y branching.

**¿Cómo despliegan sin downtime?**
> AWS tiene dos Gunicorn detrás de nginx; se reinicia uno y luego el otro
> (`systemctl restart plomaap plomaap2`). Oracle reconstruye el contenedor y
> Caddy mantiene el tráfico. El health check confirma antes de dar por bueno el
> despliegue.

**¿Dónde están los secretos?**
> En `.env` fuera de Git, en variables cifradas de Vercel y en GitHub Secrets.
> `.env.example` solo tiene placeholders.

**¿Qué pasa con los archivos subidos en Vercel?**
> El filesystem es de solo lectura salvo `/tmp`; por eso las evidencias se suben
> a AWS/Oracle, que tienen disco persistente. Los avatares van a Cloudinary.

**¿Cómo garantizan la compatibilidad con MySQL y SQLite?**
> La suite corre en los tres motores en CI; el código usa el ORM y, donde hay SQL
> crudo, parámetros enlazados. pgvector solo se usa en PostgreSQL y hay fallback
> en Python.

**¿Qué es pgvector y para qué lo usan?**
> Extensión de PostgreSQL para vectores. Guarda embeddings de 512 dimensiones y
> permite búsqueda semántica con índice HNSW; si no está, cae a coseno en Python.

**¿Cómo hacen rollback?**
> `git revert` del commit en `main` dispara el CD; o se lanza el workflow manual
> con `ref` apuntando al commit anterior. Las migraciones son reversibles y se
> validan con `migrate api zero` → `migrate`.

**¿Qué pasa si un integrante no entrega sus pruebas?**
> El gate lo reporta como pendiente; no bloquea las demás entregas, pero la
> rúbrica individual queda incompleta.

**¿Cómo miden la calidad?**
> ISO/IEC 25010 con métricas: cobertura 100 %, mutación ≥ 60 %, 517 pruebas,
> disponibilidad por health checks, seguridad (bcrypt, JWT, rate limit, TLS) y
> mantenibilidad (ruff, bandit, CI).

**¿Por qué tres backends?**
> Para demostrar alta disponibilidad y portabilidad: Vercel serverless, AWS con
> nginx y Oracle con Docker. Comparten Neon y un balanceador global con failover.

---

## 10. Evidencias que conviene dejar entregadas

| Evidencia | Cómo generarla | Dónde queda |
|---|---|---|
| Suite unitaria | `pytest -m unit -q` | Captura o PDF con `517 passed` |
| Cobertura | `coverage report -m` | Captura con `100%` |
| Integración | `pytest api\tests\integration -q --create-db` | Captura con los 34 casos (8 integración + 26 contrato) |
| Mutación | `mutar_entrega.py --todo` | Captura del resumen |
| Pipeline | GitHub → Actions | Enlace a la ejecución de Migraciones/Despliegue |
| Diagrama UML | `diagrama_despliegue.svg` | PDF o imagen |
| Modelo de calidad | `01_MODELO_DE_CALIDAD.md` | PDF |
| Planes | `02_PLANES_OPERACION.md` | PDF |
| Manuales | `03`, `04`, `05` | PDF |
| Control de versiones | `git log --graph`, PR, protección | Capturas |
| Despliegue en vivo | health checks + HAProxy stats | Capturas con URL y fecha |

---

## 11. Frase final para el evaluador

> "Cada ítem de la rúbrica tiene una evidencia reproducible: no es una maqueta.
> El diagrama UML coincide con la infraestructura real, el pipeline ejecuta las
> pruebas y el despliegue, y los manuales permiten que otra persona reproduzca
> el proyecto desde cero. Lo que está en rojo es una entrega individual
> pendiente, y el propio gate lo está detectando."

