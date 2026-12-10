# Manual de instalación — PlomApp Backend

> **Dirigido a:** desarrolladores y administradores de sistemas que necesitan
> ejecutar el backend por primera vez.
> **Tiempo estimado:** 15-20 minutos.
> **Resultado esperado:** API respondiendo en `http://localhost:5000/api/health`
> y suite de pruebas en verde.

---

## 1. Requisitos previos

| Software | Versión | Cómo verificar | Notas |
|---|---|---|---|
| Python | 3.12 o superior | `python --version` | Django 6.1.2 exige ≥ 3.12 |
| pip | 23+ | `python -m pip --version` | Se actualiza en el paso 3 |
| Git | 2.40+ | `git --version` | Para clonar el repositorio |
| Docker Desktop | 4.x | `docker --version` | Solo para la base pgvector local |
| PowerShell | 5.1+ | `$PSVersionTable` | Windows; en Linux/macOS usa bash |
| Editor | VS Code / PyCharm | — | Recomendado para leer el código |

**Puertos que deben estar libres:** `5000` (API), `5434` (PostgreSQL del
contenedor) y `5432` (PostgreSQL nativo, opcional).

---

## 2. Instalación paso a paso (Windows)

### Paso 1 — Clonar el repositorio

```powershell
git clone https://github.com/Ricy24/plomaap_django.git
cd plomaap_django
```

> Si ya tienes el proyecto, actualiza con `git pull origin main`.

### Paso 2 — Crear y activar el entorno virtual

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Si PowerShell bloquea scripts:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Paso 3 — Instalar dependencias

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

`requirements.txt` contiene lo necesario para ejecutar; `requirements-dev.txt`
añade `pytest`, `pytest-django`, `coverage`, `ruff`, `bandit` y `factory-boy`.

### Paso 4 — Configurar variables de entorno

```powershell
Copy-Item .env.example .env
notepad .env
```

Valores mínimos para desarrollo:

```dotenv
DEBUG=True
SECRET_KEY=dev-secret-key
JWT_SECRET_KEY=dev-jwt-secret
POSTGRES_DB=plomapp
POSTGRES_USER=postgres
POSTGRES_PASSWORD=tu_password
POSTGRES_HOST=localhost
POSTGRES_PORT=5434
```

> **Nunca** subas `.env` a Git. Ya está en `.gitignore`. Para producción usa
> secretos fuertes y `DEBUG=False`.

### Paso 5 — Levantar la base de datos

Opción A — contenedor ya existente:

```powershell
docker start plomapp-postgres-pgvector
docker ps
```

Opción B — crearlo desde cero:

```powershell
docker volume create plomapp_pgvector_data
docker compose up -d
docker exec -it plomapp-postgres-pgvector createdb -U postgres plomapp
docker exec -it plomapp-postgres-pgvector psql -U postgres -d plomapp `
  -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

> El `docker-compose.yml` usa el volumen externo `plomapp_pgvector_data` y
> publica el puerto `5434`. Si ya existe un contenedor con el mismo nombre,
> retíralo antes (`docker rm -f plomapp-postgres-pgvector`) sin borrar el
> volumen.

### Paso 6 — Aplicar migraciones y datos iniciales

```powershell
python manage.py migrate
python manage.py seed
```

`seed` crea servicios, catálogos, administrador y técnicos de ejemplo. Si
prefieres sembrar por separado:

```powershell
python manage.py seed_services
python manage.py seed_catalogs
python manage.py seed_admin
python manage.py seed_technicians
```

> Si vienes de la base creada por Flask, lee la sección de migraciones del
> `README.md` (0001 y 0002 se marcan con `--fake`; la 0003 convierte `json` a
> `jsonb`).

### Paso 7 — Verificar la instalación

```powershell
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
{
  "status": "healthy",
  "timestamp": "2026-12-10T15:00:00",
  "database": "connected"
}
```

### Paso 8 — Ejecutar las pruebas (opcional pero recomendado)

```powershell
python -m pytest -m unit -q
```

Esperado: `517 passed, 34 deselected`.

---

## 3. Instalación en Linux/macOS (resumen)

```bash
git clone https://github.com/Ricy24/plomaap_django.git
cd plomaap_django
python3.12 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
# editar .env
docker start plomapp-postgres-pgvector || docker compose up -d
python manage.py migrate
python manage.py seed
python manage.py runserver 0.0.0.0:5000
```

---

## 4. Verificación rápida (checklist)

- [ ] `python manage.py check` sin errores.
- [ ] `python manage.py migrate --check` sin pendientes.
- [ ] `docker ps` muestra `plomapp-postgres-pgvector` como `Up`.
- [ ] `/api/health` devuelve `database: connected`.
- [ ] `pytest -m unit -q` termina en `517 passed`.
- [ ] El login de prueba devuelve un token.
- [ ] `python manage.py runserver` no muestra errores en consola.

---

## 5. Problemas frecuentes y solución

| Síntoma | Causa probable | Solución |
|---|---|---|
| `database: disconnected` | Contenedor apagado | `docker start plomapp-postgres-pgvector` |
| `could not connect to server: Connection refused` | Puerto incorrecto | Revisa `POSTGRES_PORT=5434` en `.env` |
| `relation "appointments" does not exist` | Faltan migraciones | `python manage.py migrate` |
| `No module named 'pymysql'` | Dependencias incompletas | `pip install -r requirements.txt` |
| `No module named 'webauthn'` | Falta dependencia de passkeys | `pip install -r requirements.txt` |
| `django.db.utils.OperationalError: FATAL: password authentication failed` | Credenciales incorrectas | Ajusta `POSTGRES_PASSWORD` |
| `Port 5000 already in use` | Otro proceso usa el puerto | `netstat -ano \| findstr :5000` y detén el proceso |
| PowerShell bloquea `Activate.ps1` | Política de ejecución | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pgvector` no disponible | Base sin extensión | `CREATE EXTENSION IF NOT EXISTS vector;` |
| Error de codificación en Windows | Consola no UTF-8 | `chcp 65001` o usa Windows Terminal |

---

## 6. Desinstalación / reinicio limpio

```powershell
# Detener el servidor: Ctrl+C

# Desactivar entorno
deactivate

# Eliminar entorno virtual (no borra datos)
Remove-Item -Recurse -Force venv

# Detener el contenedor (los datos del volumen se conservan)
docker stop plomapp-postgres-pgvector

# Borrar TODO (¡incluye datos!) solo si es un entorno desechable
# docker rm -f plomapp-postgres-pgvector
# docker volume rm plomapp_pgvector_data
```

---

## 7. Siguientes pasos

- Lee el **Manual técnico** (`04_MANUAL_TECNICO.md`) para entender la
  arquitectura y los endpoints.
- Lee el **Manual de usuario** (`05_MANUAL_USUARIO.md`) si vas a usar la
  aplicación.
- Para desplegar en producción, sigue `docs/despliegue/DESPLIEGUE_COMPLETO.md`.
- Para pruebas y calidad, sigue `TESTING.md` y `07_TECNICAS_DE_PRUEBA.md`.
