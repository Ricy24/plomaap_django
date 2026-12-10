# Manual técnico — PlomApp Backend

> **Audiencia:** desarrolladores, DevOps y evaluadores técnicos.
> **Objetivo:** explicar cómo está construido el backend, cómo fluye una
> petición, cómo se opera y cómo se extiende sin romper el contrato.

---

## 1. Visión general

PlomApp Backend es una **API REST headless** en Django que migra 1:1 un backend
Flask. El frontend es una SPA React separada. No se usa `django.contrib.admin`
ni autenticación por sesiones: todo es **JWT** y el contrato se conserva.

```text
Cliente React
   │ HTTPS/JSON + Bearer JWT
   ▼
Vercel (serverless)  ·  AWS (nginx + 2 Gunicorn)  ·  Oracle (Caddy + Docker)
   │
   ▼
Django (config + api)
   │ ORM / SQL parametrizado
   ▼
PostgreSQL + pgvector (Neon)
```

- **Diagrama completo:** `docs/despliegue/diagrama_despliegue.svg` y
  `docs/despliegue/DIAGRAMA_DESPLIEGUE.md`.
- **Entry points:** `config/wsgi.py` (Gunicorn), `index.py` (Vercel),
  `config/asgi.py` (ASGI, no usado en producción).

---

## 2. Estructura del código

```text
backend_plomaap/
├── config/
│   ├── settings.py          Configuración (DB, JWT, CORS, correo, seguridad)
│   ├── settings_test.py     SQLite por defecto; Postgres/MySQL con TEST_USE_CONFIGURED_DB
│   ├── urls.py              Incluye api.urls + handlers JSON
│   ├── wsgi.py / asgi.py    Entry points
├── api/
│   ├── models.py            Modelos 1:1 con el esquema Flask/SQLAlchemy
│   ├── urls.py              Rutas /api/* con despacho por método HTTP
│   ├── views/               Un módulo por blueprint (auth, citas, hogares...)
│   ├── controllers/         auth_controller, passkey_controller (WebAuthn)
│   ├── services/            Lógica de negocio (citas, embeddings, NLU...)
│   ├── utils/               JWT, validadores, decoradores, correo, rate limit
│   ├── middleware.py        Errores JSON + logging de seguridad
│   ├── errors.py            Handlers de error
│   ├── management/commands/ Seeds (servicios, admin, técnicos, catálogos)
│   ├── templates/emails/    Plantillas de correo
│   └── tests/               unit/ + integration/
├── static/uploads/evidence/ Evidencias subidas (disco)
├── docs/                    Despliegue, pruebas y sustentación
├── scripts/                 Verificación, contrato, mutación, informe
├── .github/workflows/       CI (pruebas + migraciones) y CD (despliegue)
├── index.py / vercel.json   Despliegue serverless
├── docker-compose.yml       PostgreSQL 17 + pgvector local
└── requirements*.txt
```

---

## 3. Flujo de una petición

1. **Entrada:** nginx/Caddy/Vercel reciben la petición HTTPS.
2. **WSGI:** Gunicorn o `index.py` cargan `config.wsgi:application`.
3. **Middleware** (`config/settings.py` líneas 56-62):
   - `CorsMiddleware`
   - `SecurityMiddleware`
   - `CommonMiddleware`
   - `JSONErrorMiddleware` (errores siempre JSON)
   - `SecurityLoggingMiddleware` (401/403/404/429/500 con IP y user-agent)
4. **Ruteo:** `api/urls.py` usa `methods(...)` para despachar por verbo HTTP.
5. **Autorización:** decoradores `jwt_required_custom`, `admin_only`,
   `technician_only`, `customer_only`, `jwt_optional`.
6. **Vista:** valida entrada, llama a `api/services/*` y al ORM.
7. **Respuesta:** `JsonResponse`; errores con el mismo formato
   `{"error": "...", "message": "..."}`.

### 3.1 Ejemplo de ruta

```python
# api/urls.py
path('appointments', methods(
    GET=appointment_views.list_appointments,
    POST=appointment_views.create_appointment,
)),
```

Si llega `DELETE /api/appointments`, `api/utils/dispatch.py` responde `405`
JSON con cabecera `Allow`, igual que el contrato Flask.

---

## 4. Endpoints principales

| Grupo | Rutas |
|---|---|
| health | `GET /api/health` |
| auth | `POST /api/auth/{login,register,google-login,logout,forgot-password,reset-password,refresh,resend-verification}` · `GET/PATCH /api/auth/profile` · `GET/POST /api/auth/verify-email` · `POST /api/auth/passkey/{register,login}/{options,verify}` |
| services | `GET /api/services` · `GET /api/services/categories` · `GET /api/services/<id>` |
| technicians | `GET /api/technicians` · `GET /api/technicians/{available,slots,profile,appointments}` · `PATCH /api/technicians/appointments/<id>` |
| appointments | `GET /api/appointments{,/availability}` · `GET/POST /api/appointments` · `GET/PATCH /api/appointments/<id>` |
| admin | `GET /api/admin/dashboard` · `GET/POST /api/admin/users` · `PATCH/DELETE /api/admin/users/<id>` · `PATCH /api/admin/appointments/<id>` |
| addresses | `GET/POST /api/user/addresses` · `PATCH/PUT/DELETE /api/user/addresses/<id>` · `POST /api/user/addresses/<id>/set-default` |
| favorites | `GET /api/user/favorites` · `POST/DELETE /api/user/favorites/<id>` |
| events | `POST /api/events` |
| homes | `GET/POST /api/homes` · `GET/PATCH/DELETE /api/homes/<id>` · rooms y assets anidados |
| onboarding | `GET /api/onboarding/{status,questions}` · `POST /api/onboarding/{start,complete,skip}` |
| embeddings | `GET /api/embeddings/provider-info` · `POST /api/embeddings/{embed,sync,search}` |
| search | `POST /api/search/hybrid` |
| intelligence | `POST /api/intelligence/understand` |
| recommendations | `GET /api/recommendations` · `POST /api/recommendations/<id>/{click,convert}` |
| upload | `POST /api/upload/evidence` · `GET /api/upload/presets` |

> El listado completo y actualizado está en `README.md` líneas 385-404 y en
> `api/urls.py`.

---

## 5. Modelo de datos

18 tablas de dominio (esquema 1:1 con Flask), más las internas de Django
(`django_migrations`, `django_content_type`):

| Grupo | Tablas |
|---|---|
| Identidad | `users`, `devices`, `webauthn_credentials`, `profile_attributes` |
| Catálogos | `services`, `room_type_catalog`, `asset_type_catalog`, `technician_profiles` |
| Agenda | `appointments`, `user_addresses`, `user_favorites` |
| Hogares | `homes`, `home_members`, `home_rooms`, `home_assets` |
| Analítica/IA | `app_events`, `recommendation_events`, `entity_embeddings` |

Detalles:

- `users.password_hash` es **bcrypt cost 12** (`api/models.py` líneas 66-78).
- `appointments.evidence_photos` es **`jsonb`** (migración `0003`).
- `entity_embeddings.embedding` es **`vector(512)`** con índice **HNSW**.
- `webauthn_credentials` soporta passkeys.
- En SQLite/MySQL no hay pgvector: la app cae al fallback de texto/coseno.

---

## 6. Configuración

### 6.1 Variables principales

| Variable | Uso | Ejemplo |
|---|---|---|
| `SECRET_KEY` | Firma interna de Django | cadena aleatoria 50+ |
| `JWT_SECRET_KEY` | Firma de tokens | cadena aleatoria 50+ |
| `JWT_EXPIRATION_HOURS` | Expiración | `24` |
| `DEBUG` | Modo desarrollo | `False` en producción |
| `ALLOWED_HOSTS` | Hosts permitidos | `plomaap-api.vercel.app,...` |
| `DATABASE_URL` | Conexión única | `postgresql://...` |
| `CORS_ALLOW_ALL_ORIGINS` / `CORS_ORIGINS` | CORS | `False` + origen explícito en prod |
| `CSRF_TRUSTED_ORIGINS` | CSRF | dominios propios |
| `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` | HTTPS | `True`, `31536000` |
| `USE_X_FORWARDED_PROTO` | Detrás de proxy | `True` |
| `MAIL_*` | SMTP Zoho | ver `.env.example` |
| `GEMINI_API_KEY`, `VOYAGE_API_KEY` | IA/embeddings | opcionales (hay fallback) |
| `WEBAUTHN_RP_ID`, `WEBAUTHN_ORIGIN` | Passkeys | dominio del frontend |
| `UPLOADS_STATIC_DIR` | Evidencias | `static/uploads/evidence` |

La resolución de base de datos está en `config/settings.py` líneas 85-156:
`DATABASE_URL` → variables `POSTGRES_*` → variables `MYSQL_*` → SQLite.

### 6.2 Configuración de pruebas

`config/settings_test.py`: SQLite en memoria por defecto. Con
`TEST_USE_CONFIGURED_DB=1` usa PostgreSQL/MySQL del entorno (CI). Los tests de
pgvector se omiten si el motor no es PostgreSQL.

---

## 7. Seguridad

| Control | Implementación |
|---|---|
| Contraseñas | bcrypt cost 12 (`api/models.py`) |
| Sesión | JWT HS256, `sub` string, expiración (`api/utils/jwt_utils.py`) |
| Autorización | Decoradores por rol + usuario `active` (`api/utils/decorators.py`) |
| Rate limiting | 5 req/min por IP en login/registro (`api/utils/rate_limit.py`) |
| Subidas | Extensión + firma binaria + 10 MB + UUID (`api/views/upload_views.py`) |
| SQL | ORM + parámetros enlazados en SQL crudo |
| Errores | JSON sin trazas (`api/middleware.py`) |
| Logs | Logger `security` para 401/403/404/429/500 |
| TLS | Vercel, Let's Encrypt (AWS), Caddy (Oracle) |
| Secretos | `.env` fuera de Git; Vercel/GitHub Secrets |

**Limitaciones conocidas (declaradas):**

- Rate limiting con `LocMemCache`: no se comparte entre workers. En producción
  con varios procesos conviene Redis/Memcached.
- Challenges de passkeys en memoria: con varios workers conviene Redis.
- Vercel no persiste archivos fuera de `/tmp`: las evidencias van a AWS/Oracle.
- No hay revocación de JWT antes de su expiración (el logout es del lado cliente).

---

## 8. Pruebas y calidad

| Nivel | Comando | Estado |
|---|---|---|
| Unitarias | `pytest -m unit -q` | 497 passed |
| Equipo | `pytest api/tests/unit/equipo -q` | 20 passed |
| Cobertura | `coverage report -m` | 100 % (1278 sentencias) |
| Integración | `pytest -m integration -q --create-db` | 34 passed |
| Mutación | `mutar_entrega.py --todo` | ≥ 60 % por entrega |
| Lint | `ruff check .` | limpio |
| Seguridad | `bandit -q -r api -x api/tests,api/migrations -lll` | sin altos |

Detalle completo: `TESTING.md` y `07_TECNICAS_DE_PRUEBA.md`.

---

## 9. CI/CD

### 9.1 Pruebas (`.github/workflows/pruebas.yml`)

Jobs: `calidad`, `unit-sqlite`, `unit-postgres`, `unit-mysql`,
`integration-postgres`, `mutacion`, `informe`, `required`.

- Se dispara en PR a `main`, push a `main`/`dev_Andres` y manual.
- `required` falla si cualquier job anterior falla.
- Publica `coverage.xml` e `informe_entrega.xlsx` como artefactos.

### 9.2 Migraciones (`.github/workflows/migraciones.yml`)

- `makemigrations --check --dry-run` (no deben faltar migraciones).
- `migrate` desde cero en SQLite, PostgreSQL y MySQL.
- Verifica `appointments.evidence_photos` como `jsonb`.
- Reversibilidad: `migrate api zero` → `migrate`.
- Gate: `migraciones-ok`.

### 9.3 Despliegue (`.github/workflows/despliegue.yml`)

- Push a `main` o manual con `destino` (`todos`/`aws`/`oracle`/`vercel`).
- AWS: SSH + `git reset --hard` + `pip install` + `migrate` + `collectstatic` +
  `systemctl restart plomaap plomaap2` + `nginx reload`.
- Oracle: Docker Compose + `build` + `up -d` + migración con reintentos.
- Vercel: migra Neon y `vercel deploy --prod`.
- Health check con reintentos; gate `despliegue-ok`.
- Modo self-hosted con `AWS_RUNNER`/`ORACLE_RUNNER` (ver
  `.github/SELF_HOSTED_RUNNERS.md`).

---

## 10. Operación diaria

### 10.1 Comandos útiles

```powershell
# Desarrollo
python manage.py runserver 0.0.0.0:5000
python manage.py check
python manage.py migrate
python manage.py seed
python manage.py collectstatic --noinput

# Base de datos
python manage.py shell
python manage.py showmigrations
python manage.py migrate --plan

# Pruebas
pytest -m unit -q
pytest -m integration -q --create-db
python scripts/verificar_todo.py
```

### 10.2 Logs

- **AWS:** `journalctl -u plomaap -f` y `journalctl -u plomaap2 -f`.
- **nginx:** `/var/log/nginx/access.log` y `error.log`.
- **Oracle:** `docker compose logs -f api` y `docker logs plomaap_haproxy`.
- **Vercel:** dashboard → Functions → Logs.
- **Aplicación:** logger `security` para peticiones sospechosas.

### 10.3 Health checks

```powershell
curl.exe -s https://plomaap-api.vercel.app/api/health
curl.exe -s https://plomaap.duckdns.org/api/health
curl.exe -s https://lifeosandres.duckdns.org/plomaap-api/api/health
curl.exe -s https://plomaaplb.158-247-126-81.nip.io/api/health
```

### 10.4 Reinicio de servicios

```bash
# AWS
sudo systemctl restart plomaap plomaap2
sudo nginx -t && sudo systemctl reload nginx

# Oracle
docker compose restart api
docker restart plomaap_haproxy
```

---

## 11. Cómo extender el proyecto

### 11.1 Añadir un endpoint

1. Crea la vista en `api/views/<modulo>_views.py` (o reutiliza el módulo).
2. Regístrala en `api/urls.py` con `methods(GET=..., POST=...)`.
3. Protege con `@jwt_required_custom`, `@admin_only`, etc.
4. Devuelve `JsonResponse` con el formato del contrato.
5. Añade prueba unitaria (servicio/utilidad) y de integración (ruta).
6. Actualiza `README.md` y este manual.

### 11.2 Añadir un modelo/campo

1. Modifica `api/models.py`.
2. `python manage.py makemigrations api`
3. `python manage.py migrate`
4. `python manage.py makemigrations --check` (debe estar limpio).
5. Añade fábrica en `api/tests/factories.py` y pruebas.
6. Verifica que el workflow `migraciones` pase en los tres motores.

### 11.3 Añadir una prueba

- Ubica el archivo en `api/tests/unit/` (servicios/utils) o
  `api/tests/integration/` (API/BD).
- Usa `pytestmark = pytest.mark.unit` o `integration`.
- Sigue Arrange-Act-Assert y docstring `Caso/Entrada/Esperado/Cubre` si es
  entrega del equipo.
- Ejecuta `pytest` y `coverage report --fail-under=100`.

---

## 12. Solución de problemas

| Síntoma | Causa | Solución |
|---|---|---|
| 500 en `/api/appointments` | `evidence_photos` sigue como `json` | Aplicar migración `0003` |
| `database: disconnected` | Contenedor apagado o credenciales | `docker start ...`, revisar `.env` |
| 405 inesperado | Método no declarado en `methods(...)` | Añadir el verbo en `api/urls.py` |
| 401 con token válido | Usuario inactivo o inexistente | Revisar `status` en `users` |
| 403 en admin | Rol distinto de `admin` | Revisar `role` |
| 409 al crear cita | Horario ocupado | Elegir otro horario/técnico |
| Correos no llegan | SMTP mal configurado | Revisar `MAIL_*`; el fallo solo se registra |
| Embeddings sin pgvector | Base sin extensión | `CREATE EXTENSION vector;` o usar fallback |
| CI rojo en `calidad` | Entrega del equipo no cumple contrato | `check_entrega_equipo.py` |

---

## 13. Referencias

- `README.md` — visión general, endpoints, despliegue.
- `TESTING.md` — pruebas y CI.
- `docs/despliegue/DESPLIEGUE_COMPLETO.md` — AWS/Neon/Vercel/Oracle paso a paso.
- `docs/despliegue/DIAGRAMA_DESPLIEGUE.md` — UML de despliegue.
- `docs/sustentacion/02_PLANES_OPERACION.md` — instalación, respaldo, migración,
  capacitación.
- `docs/sustentacion/06_CONTROL_DE_VERSIONES.md` — Git y PR.
- `docs/sustentacion/07_TECNICAS_DE_PRUEBA.md` — pruebas.

