# Técnicas de prueba aplicadas — PlomApp Backend

> **Objetivo:** documentar qué técnicas de ingeniería de software se usaron para
> probar el proyecto, cómo se implementan en el repositorio y cómo demostrarlas.
> **Herramientas:** pytest, pytest-django, coverage, factory-boy, Playwright,
> mutación propia y GitHub Actions.

---

## 1. Estrategia general: pirámide de pruebas

```text
                 ▲
                /E2E\          Playwright (frontend, 3 flujos)
               /-----\
              /Contrato\       Rutas, métodos y códigos HTTP (integración)
             /---------\
            /Integración\     PostgreSQL + pgvector real (34 casos)
           /-------------\
          /   Unitarias   \   Servicios y utilidades (497 casos)
         /-----------------\
```

| Nivel | Cantidad | Velocidad | Qué verifica | Dónde |
|---|---|---|---|---|
| Unitarias | **497** | ~10 s | Funciones puras, servicios, validadores, JWT, rate limit | `api/tests/unit/` |
| Integración | **8** | ~30 s | ORM real, transacciones, pgvector, uploads | `api/tests/integration/` |
| Contrato | **26** | ~30 s | Endpoints, métodos, códigos, JSON | `api/tests/integration/test_contract_api.py` |
| Equipo | **20** | ~5 s | Entregas individuales con contrato estricto | `api/tests/unit/equipo/` |
| E2E | **3 flujos** | ~1-2 min | UI real con backend y frontend | Repositorio React; especificaciones locales en `andres/e2e/` |
| Mutación | **≥ 60 %** | variable | ¿Las pruebas detectan fallos? | `scripts/mutar_entrega.py` |

> Los números de unitarias/integración se verifican con
> `pytest -m unit -q` y `pytest -m integration -q --create-db`.

---

## 2. Técnicas de diseño de casos

### 2.1 Partición de equivalencia

Se divide el dominio de entrada en clases que deberían comportarse igual y se
prueba una por clase.

**Ejemplo real:** validación de correo (`api/utils/validators.py::validate_email`).

| Clase | Entrada | Resultado esperado | Prueba |
|---|---|---|---|
| Válida | `carlos@plomaap.com` | `True` | `test_email_valido` |
| Sin arroba | `carlos.plomaap.com` | `False` | `test_email_sin_arroba_es_invalido` |
| Sin dominio | `carlos@` | `False` | `test_email_sin_dominio_es_invalido` |
| Vacía | `''` | `False` | `test_email_vacio_es_invalido` |

**Archivo:** `api/tests/unit/equipo/integrante_1_validaciones/test_integrante_1_validaciones.py`.

### 2.2 Análisis de valores límite

Se prueban los bordes: mínimo, máximo, justo por encima y por debajo.

**Ejemplo real:** rate limiting (`api/utils/rate_limit.py`).

- Límite `requests=2`: la petición 1 y 2 pasan; la 3 devuelve 429.
- Ventana `window=60`: a los 61 s el contador se reinicia.

**Pruebas:** `api/tests/unit/utils/test_rate_limit.py`
(`test_permite_hasta_el_limite_y_bloquea_la_siguiente`,
`test_reinicia_el_contador_cuando_termina_la_ventana`).

**Ejemplo real:** subida de evidencias (`MAX_EVIDENCE_BYTES = 10 MB`).
Se prueba un archivo válido, uno con contenido falso y uno que excede el tamaño
(INT-04).

### 2.3 Tabla de decisión

Se combinan condiciones para cubrir reglas de negocio.

**Ejemplo real:** asignación de cita (`api/services/appointment_service.py`).

| Técnico indicado | Disponible | Horario libre | Resultado |
|---|---|---|---|
| Sí | Sí | Sí | Cita creada |
| Sí | Sí | No | 409 `SLOT_UNAVAILABLE` |
| Sí | No | — | 409 `SLOT_UNAVAILABLE` |
| No | — | Sí | Auto-asignación |
| No | — | No | 409 `SLOT_UNAVAILABLE` |

**Pruebas:** `api/tests/unit/services/test_appointment_service.py` y
`api/tests/integration/test_int_02_appointments_api.py`.

### 2.4 Transición de estados

Las citas tienen estados (`pending`, `scheduled`, `in_progress`, `completed`,
`cancelled`). Se prueba qué transiciones son válidas y cuáles no.

**Código:** `api/services/appointment_service.py::validate_appointment_transition`
(línea 246).

**Pruebas:** casos de transición válida e inválida en
`api/tests/unit/services/test_appointment_service.py`.

### 2.5 Pruebas de concurrencia

No basta con probar el camino feliz: hay que probar la carrera.

**Ejemplo real:** doble reserva. La creación usa `transaction.atomic()` y
`select_for_update()` (`api/views/appointment_views.py` líneas 178-225). La prueba
INT-02 crea la misma cita dos veces y espera `409` en la segunda.

### 2.6 Pruebas de caja blanca (cobertura)

Se mide qué sentencias se ejecutan. La cobertura se enfoca en
`api/utils` + `api/services` (lógica pura y de negocio), no en las vistas, que se
cubren con integración.

- Meta: **100 %**.
- Gate: `coverage report --fail-under=100`.
- Resultado: **1278 sentencias, 0 sin cubrir**.

> Cobertura alta no garantiza buenas pruebas; por eso se complementa con
> mutación.

### 2.7 Pruebas de caja negra (contrato)

Se verifica el comportamiento observable: ruta, método, código de estado y
cuerpo JSON, sin mirar la implementación.

**Archivo:** `api/tests/integration/test_contract_api.py`.

- `GET /api/health` → 200 y `status: healthy`.
- `POST /api/auth/login` con credenciales inválidas → 401.
- `DELETE /api/appointments` → 405 con cabecera `Allow`.
- Endpoint protegido sin token → 401.

### 2.8 Pruebas de mutación

Se introduce un fallo artificial en el código (por ejemplo, cambiar un `>=` por
`>`) y se ejecuta la prueba. Si la prueba sigue pasando, no detectó el fallo.

- **Herramienta:** `scripts/mutar_entrega.py`.
- **Meta:** ≥ 60 % (base), ≥ 70 % (avanzada), mínimo absoluto 6.
- **Uso:**

```powershell
python scripts/mutar_entrega.py --integrante andres --ronda base --detalle
python scripts/mutar_entrega.py --todo
```

### 2.9 Pruebas E2E

Se prueba el flujo completo desde la UI con Playwright:

- `E2E-01`: inicio de sesión y navegación.
- `E2E-02`: direcciones.
- `E2E-03`: flujo de cita.

**Ubicación:** repositorio React. En este equipo hay especificaciones locales en
`andres/e2e/*.spec.js` (aún no versionadas en `main`).
**Requisito:** backend y frontend levantados + credenciales `E2E_*`.

### 2.10 Pruebas de regresión

Cada bug corregido deja una prueba que lo cubre. Ejemplos:

- `evidence_photos` `json` → `jsonb` (INT-04 y migración 0003).
- Doble reserva (INT-02).
- Token con firma alterada (`test_integrante_2_seguridad.py`).
- Rate limiting (nuevo `test_rate_limit.py`).

---

## 3. Organización y convenciones

```text
api/tests/
├── conftest.py          Fixtures: customer, technician, service, appointment,
│                        auth_header, pgvector
├── factories.py         UserFactory, TechnicianProfileFactory, ServiceFactory,
│                        AppointmentFactory, HomeFactory, ...
├── unit/
│   ├── equipo/          Entregas individuales con contrato estricto
│   │   ├── integrante_1_validaciones/
│   │   ├── integrante_2_seguridad/
│   │   ├── integrante_3_citas/     (pendiente)
│   │   └── integrante_4_datos/     (pendiente)
│   ├── utils/           Una utilidad por archivo
│   └── services/        Un servicio por archivo
└── integration/         INT-01..INT-04 + contrato de API
```

**Marcadores** (`pytest.ini`):

- `unit`: sin BD o SQLite en memoria.
- `integration`: API/BD, PostgreSQL opcional.
- `e2e`: Playwright (frontend).

**Convención de nombres:** `test_<comportamiento>_<resultado>`.
**Docstring de entrega:** `Caso / Entrada / Esperado / Cubre`.
**Patrón:** Arrange-Act-Assert.

---

## 4. Datos de prueba

- **Factories** (`api/tests/factories.py`) generan usuarios, técnicos, servicios,
  citas, hogares, catálogos, eventos y embeddings.
- **Contraseñas de prueba:** bcrypt con 4 rondas para velocidad (producción usa
  12).
- **Aislamiento:** pytest-django crea una base de prueba y la destruye; la base
  real no se toca.
- **Servicios externos:** Voyage, Gemini y SMTP se simulan; no se hacen llamadas
  reales en unitarias.
- **pgvector:** la fixture `pgvector` crea la extensión y el índice HNSW en la
  base de prueba; se omite en SQLite.

---

## 5. Comandos y resultados esperados

```powershell
# 1) Unitarias
python -m pytest -m unit -q
# 497 passed, 34 deselected

# 2) Entregas del equipo
python -m pytest api/tests/unit/equipo -q
# 20 passed

# 3) Duplicados
python scripts/check_test_duplicates.py
# OK: no hay nombres ni cuerpos repetidos

# 4) Contrato de entregas
python scripts/check_entrega_equipo.py --solo-pendientes

# 5) Cobertura
python -m coverage erase
python -m coverage run --source=api/utils,api/services -m pytest -m unit -q
python -m coverage report -m
# TOTAL 1278 0 100%

# 6) Integración real
$env:TEST_USE_CONFIGURED_DB = '1'
python -m pytest -m integration -q --create-db
Remove-Item Env:TEST_USE_CONFIGURED_DB
# 34 passed

# 7) Mutación
python scripts/mutar_entrega.py --todo

# 8) Todo
python scripts/verificar_todo.py
```

---

## 6. Mapeo a los jobs de CI

| Técnica | Job | Archivo |
|---|---|---|
| Análisis estático (ruff, bandit, compileall) | `calidad` | `pruebas.yml` 23-50 |
| Unitarias + cobertura 100 % | `unit-sqlite` | 52-84 |
| Unitarias en PostgreSQL | `unit-postgres` | 86-128 |
| Unitarias en MySQL | `unit-mysql` | 130-173 |
| Integración + contrato | `integration-postgres` | 175-215 |
| Mutación | `mutacion` | 217-235 |
| Informe XLSX | `informe` | 237-282 |
| Gate | `required` | 284-304 |
| Migraciones | `migraciones-ok` | `migraciones.yml` |
| Despliegue | `despliegue-ok` | `despliegue.yml` |

---

## 7. Qué mostrar en la sustentación (orden sugerido)

1. **La pirámide** (esta sección 1) y por qué no todo es E2E.
2. **Una prueba unitaria por dentro**:
   `api/tests/unit/equipo/integrante_1_validaciones/test_integrante_1_validaciones.py`
   líneas 1-45. Señala docstring, Arrange-Act-Assert y assert.
3. **Cobertura**: ejecuta `coverage report -m` y muestra `100%`.
4. **Integración**: explica INT-02 (doble reserva) y INT-03 (pgvector).
5. **Mutación**: muestra el comando y el resumen; explica que mide la calidad de
   las pruebas.
6. **CI**: abre `pruebas.yml` y señala los jobs y el gate `required`.
7. **Evidencia**: abre el artefacto `cobertura` o
   `Plan_de_Pruebas_entrega` en Actions.

---

## 8. Métricas de calidad de las pruebas

| Métrica | Fórmula | Meta | Valor |
|---|---|---|---|
| Cobertura de sentencias | cubiertas / total | 100 % | 100 % (1278/1278) |
| Tasa de éxito | aprobadas / ejecutadas | 100 % | 497/497 |
| Puntaje de mutación | detectadas / generadas | ≥ 60 % | ≥ 60 % por entrega |
| Duplicados | cuerpos idénticos | 0 | 0 |
| Densidad de pruebas | casos / KLOC | ≥ 20 | ~390 casos por KLOC* |
| Tiempo de suite unitaria | — | < 30 s | ~10 s |

\* Estimado sobre ~1.3 KLOC de `api/utils` + `api/services`; es una referencia,
no un estándar.

---

## 9. Limitaciones y mejoras

| Limitación | Impacto | Mejora propuesta |
|---|---|---|
| Cobertura solo de sentencias | No mide ramas | Añadir `--branch` |
| Mutación solo en entregas del equipo | No cubre todo el código | Mutación global en `api/services` |
| Sin pruebas de carga | No se conoce el límite real | k6/Locust contra `/api/health` y login |
| E2E depende de credenciales | Se omiten si faltan | Datos de prueba dedicados en CI |
| Sin análisis de dependencias | Vulnerabilidades no detectadas | `pip-audit` en `calidad` |
| Rate limit no distribuido | Límite por proceso | Redis en producción |

---

## 10. Conclusión

El proyecto aplica **técnicas formales de prueba** (partición de equivalencia,
valores límite, tabla de decisión, transición de estados, concurrencia, caja
blanca, caja negra, mutación y E2E), las organiza en una pirámide, las automatiza
en CI y mide su efectividad. No se limita a "ejecutar pytest": verifica que las
pruebas detecten fallos y que el contrato de la API se conserve.
