# Modelo de calidad — PlomApp Backend

> **Propósito:** demostrar que el proyecto tiene un modelo de calidad explícito,
> medible y verificable, alineado con **ISO/IEC 25010:2011 (SQuaRE)** y con las
> prácticas de aseguramiento de calidad aplicadas en el repositorio.
>
> **Alcance:** backend Django (`backend_plomaap`), su pipeline CI/CD y su
> operación en producción (Vercel, AWS y Oracle Cloud).

---

## 1. Marco de referencia

Se adopta **ISO/IEC 25010**, que define ocho características de calidad del
producto. Para cada una se eligieron subcaracterísticas relevantes para una API
REST, una métrica objetiva, una meta y una evidencia verificable.

| # | Característica ISO 25010 | Subcaracterísticas priorizadas | Métrica | Meta | Valor actual | Evidencia |
|---|---|---|---|---|---|---|
| 1 | **Adecuación funcional** | Completitud, corrección, pertinencia | Casos funcionales aprobados / total | ≥ 98 % | **497/497 unitarios + 34/34 integración/contrato (en CI con PostgreSQL)** | `pytest -m unit -q`; `TESTING.md` |
| 2 | **Eficiencia de desempeño** | Comportamiento temporal, utilización de recursos | Tiempo de respuesta p95 en `/api/health` y login | < 500 ms | **No instrumentado formalmente**; se mide con `curl -w` (ver §3.2) | Health checks; dashboard HAProxy |
| 3 | **Compatibilidad** | Coexistencia, interoperabilidad | Motores de BD soportados; clientes que consumen el contrato | 3 motores; frontend sin cambios | **SQLite, PostgreSQL 17 + pgvector y MySQL 8.4** | `pruebas.yml` jobs `unit-sqlite`, `unit-postgres`, `unit-mysql` |
| 4 | **Usabilidad** | Capacidad de aprendizaje, operabilidad | Existencia de manuales y documentación de API | 3 manuales + README + guía de pruebas | **Cumple** | `docs/sustentacion/03`, `04`, `05`; `README.md`; `TESTING.md` |
| 5 | **Fiabilidad** | Madurez, disponibilidad, tolerancia a fallos, recuperabilidad | Disponibilidad por health checks; RTO/RPO; failover | ≥ 99 %; RTO ≤ 2 h; RPO ≤ 24 h | **3 backends + HAProxy con failover**; RTO/RPO según plan | `02_PLANES_OPERACION.md`; `DIAGRAMA_DESPLIEGUE.md` §8.6 |
| 6 | **Seguridad** | Confidencialidad, integridad, autenticidad, responsabilidad | Hallazgos altos de Bandit; autenticación; cifrado; rate limiting | 0 hallazgos altos; 100 % endpoints sensibles protegidos | **Bandit `-lll` sin hallazgos altos**; bcrypt 12; JWT HS256; TLS; rate limit | `pruebas.yml` job `calidad`; `settings.py`; `rate_limit.py` |
| 7 | **Mantenibilidad** | Modularidad, reusabilidad, analizabilidad, modificabilidad, capacidad de prueba | Cobertura; mutación; complejidad; lint | Cobertura 100 %; mutación ≥ 60 %; ruff limpio | **100 % (1278/1278); mutación ≥ 60 % por entrega; ruff OK** | `coverage report`; `mutar_entrega.py`; `pruebas.yml` |
| 8 | **Portabilidad** | Adaptabilidad, instalabilidad, reemplazabilidad | Plataformas de despliegue; tiempo de instalación | ≥ 2 plataformas; ≤ 15 min | **Vercel, AWS y Oracle**; instalación guiada | `index.py`; `docker-compose.yml`; `03_MANUAL_INSTALACION.md` |

> **Nota de honestidad:** la eficiencia de desempeño no tiene un *benchmark*
> automatizado en el pipeline. Se declara como métrica **manual** y se explica
> cómo medirla; no se inventan valores.

---

## 2. Modelo de calidad del proceso (además del producto)

Además de ISO 25010, el proyecto aplica controles de proceso:

| Práctica | Implementación | Evidencia |
|---|---|---|
| Revisión por pares | Pull Request obligatorio + CODEOWNERS | `.github/CODEOWNERS`, `.github/pull_request_template.md` |
| Integración continua | 7 jobs + gate `required` | `.github/workflows/pruebas.yml` |
| Validación de migraciones | 3 motores + reversibilidad + tipo `jsonb` | `.github/workflows/migraciones.yml` |
| Despliegue continuo | AWS + Oracle + Vercel + health checks | `.github/workflows/despliegue.yml` |
| Análisis estático | `ruff` + `bandit` + `compileall` | `pruebas.yml` líneas 41-50 |
| Pruebas de mutación | Roturas controladas por símbolo | `scripts/mutar_entrega.py` |
| Control de versiones | Ramas por integrante, Conventional Commits, `main` protegida | `06_CONTROL_DE_VERSIONES.md` |
| Gestión de incidentes | Health checks, logs `security`, rollback con `git revert` | `middleware.py`; `02_PLANES_OPERACION.md` |

---

## 3. Definición operativa de cada métrica

### 3.1 Cobertura de código

- **Fórmula:** `sentencias cubiertas / sentencias medidas × 100`.
- **Alcance:** `api/utils` + `api/services` (capa unitaria). Las vistas y
  controladores se cubren con integración y contrato.
- **Meta:** 100 %; el pipeline usa `--fail-under=100` y falla por debajo.
- **Comando:**

```powershell
python -m coverage erase
python -m coverage run --source=api/utils,api/services -m pytest -m unit -q
python -m coverage report -m
```

- **Resultado actual:** `TOTAL 1278 0 100%`.

### 3.2 Tiempo de respuesta (medición manual)

```powershell
curl.exe -s -o NUL -w "health: %{time_total}s\n" https://plomaap-api.vercel.app/api/health
curl.exe -s -o NUL -w "aws:    %{time_total}s\n" https://plomaap.duckdns.org/api/health
curl.exe -s -o NUL -w "oracle: %{time_total}s\n" https://lifeosandres.duckdns.org/plomaap-api/api/health
```

- **Meta:** p95 < 500 ms para `/api/health` en condiciones normales.
- **Limitación:** no hay serie histórica ni percentiles automáticos; para una
  medición formal se recomienda un *smoke test* programado con `curl` o k6.

### 3.3 Tasa de éxito de pruebas

- **Fórmula:** `pruebas aprobadas / pruebas ejecutadas × 100`.
- **Meta:** 100 % en `main` para la suite de regresión.
- **Comando:** `python -m pytest -m unit -q` → `497 passed, 34 deselected`.

### 3.4 Puntaje de mutación

- **Fórmula:** `roturas detectadas / roturas generadas × 100` por entrega.
- **Meta:** ≥ 60 % en ronda base y ≥ 70 % en avanzada; mínimo absoluto 6.
- **Comando:** `python scripts/mutar_entrega.py --integrante <clave> --ronda <ronda>`.
- **Interpretación:** mide si las pruebas **detectan** fallos, no solo si pasan.

### 3.5 Densidad de defectos

- **Fórmula:** `defectos encontrados en producción / tamaño del producto (KLOC)`.
- **Estado:** no hay un registro histórico formal de defectos en producción; se
  propone medirlo con issues etiquetadas `bug` y compararlo por release.

### 3.6 Disponibilidad y recuperación

- **Disponibilidad:** proporción de health checks exitosos sobre el total.
- **RTO (Recovery Time Objective):** ≤ 2 h para restaurar el servicio.
- **RPO (Recovery Point Objective):** ≤ 24 h (respaldo diario con `pg_dump`).
- **Evidencia:** health checks cada 10 s en HAProxy, `fall 3`, `rise 2`;
  respaldos gestionados de Neon + `pg_dump -Fc` local.

### 3.7 Seguridad

| Control | Implementación | Verificación |
|---|---|---|
| Contraseñas | bcrypt cost 12 | `api/models.py` líneas 66-78 |
| Sesión | JWT HS256 con `sub` string y expiración | `api/utils/jwt_utils.py` |
| Autorización | Decoradores por rol + usuario activo | `api/utils/decorators.py` |
| Rate limiting | 5 req/min por IP en login/registro | `api/utils/rate_limit.py` |
| Subidas | Extensión + firma binaria + 10 MB + UUID | `api/views/upload_views.py` |
| Errores | JSON sin trazas internas | `api/middleware.py` |
| Transporte | TLS en Vercel, AWS (Let's Encrypt) y Oracle (Caddy) | `DIAGRAMA_DESPLIEGUE.md` §5 |
| Análisis estático | Bandit `-lll` (solo alto) | `pruebas.yml` línea 50 |

---

## 4. Puertas de calidad (quality gates)

Un cambio no llega a `main` si no pasa:

| Gate | Job | Criterio |
|---|---|---|
| G1 | `calidad` | Compila, ruff limpio, sin pruebas duplicadas, contrato de entregas, Bandit sin hallazgos altos |
| G2 | `unit-sqlite` | 497 unitarias + cobertura 100 % |
| G3 | `unit-postgres` | Suite y entregas en PostgreSQL 17 + pgvector |
| G4 | `unit-mysql` | Suite y entregas en MySQL 8.4 |
| G5 | `integration-postgres` | Integración + contrato contra PostgreSQL real |
| G6 | `mutacion` | Roturas ≥ 60 % (base) / ≥ 70 % (avanzada) |
| G7 | `required` | Agregador: falla si cualquiera de G1-G6 falla |
| G8 | `migraciones-ok` | Sin migraciones pendientes, esquema aplicable en 3 motores, `jsonb`, reversibilidad |
| G9 | `despliegue-ok` | AWS/Oracle/Vercel responden `/api/health` tras desplegar |

**Evidencia:** `.github/workflows/pruebas.yml`, `migraciones.yml` y
`despliegue.yml`; protección de `main` verificable con
`gh api repos/Ricy24/plomaap_django/branches/main/protection`.

---

## 5. Matriz de riesgos de calidad

| Riesgo | Probabilidad | Impacto | Mitigación | Dueño |
|---|---|---|---|---|
| Regresión en el contrato de API | Media | Alto | Pruebas de contrato + integración + frontend sin cambios | Backend |
| Doble reserva de cita | Baja | Alto | `transaction.atomic` + `select_for_update` + prueba INT-02 | Backend |
| Migración no reversible | Media | Alto | Workflow `migraciones` con `migrate zero` → `migrate` | Backend |
| Fuga de secretos | Baja | Alto | `.env` ignorado, `.env.example`, Vercel/GitHub Secrets, `.gitguardian.yaml` | DevOps |
| Caída de un backend | Media | Medio | HAProxy con health checks y failover; 3 plataformas | DevOps |
| Cobertura insuficiente | Media | Medio | Gate `--fail-under=100` | QA |
| Pruebas débiles (pasan pero no detectan) | Media | Alto | Mutación ≥ 60 % + contrato de asserts | QA |
| Entrega individual incompleta | Alta | Bajo/Medio | `check_entrega_equipo.py` reporta pendientes y falla si una entrega presente no cumple | Líder |

---

## 6. Mejora continua (backlog de calidad)

1. **Instrumentar latencia** con un *smoke test* programado (k6 o `curl` + registro)
   para pasar de medición manual a p95 histórico.
2. **Mutation testing global** sobre `api/services` (no solo entregas del equipo).
3. **Análisis de dependencias** (`pip-audit`) en el job `calidad`.
4. **Rate limiting distribuido** con Redis en producción (hoy `LocMemCache` por
   proceso).
5. **Registro de defectos** con issues etiquetadas para calcular densidad real.
6. **Cobertura de ramas** (`--branch`) además de sentencias.
7. **Chaos test** controlado del failover HAProxy en ventana de mantenimiento.

---

## 7. Conclusión

El proyecto cumple el ítem **"se evidencia algún modelo de calidad"** porque:

- Tiene un modelo explícito basado en **ISO/IEC 25010**.
- Cada característica tiene **métrica, meta y evidencia**.
- Los gates están **automatizados** en GitHub Actions y bloquean el merge.
- Los resultados se pueden **reproducir localmente** con los comandos de este
  documento y de `TESTING.md`.
- Los riesgos y las limitaciones están **declarados**, no ocultos.

