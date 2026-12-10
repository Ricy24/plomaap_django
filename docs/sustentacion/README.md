# Documentación de sustentación — PlomApp Backend

Esta carpeta reúne todo lo necesario para exponer y evaluar el proyecto. Está
organizada por ítem de la rúbrica.

| Documento | Qué contiene | Ítem de la rúbrica |
|---|---|---|
| [`00_GUION_SUSTENTACION.md`](00_GUION_SUSTENTACION.md) | Guion minuto a minuto, demos, comandos, fragmentos de código con línea exacta, preguntas y riesgos | Todos |
| [`01_MODELO_DE_CALIDAD.md`](01_MODELO_DE_CALIDAD.md) | Modelo ISO/IEC 25010, métricas, gates y matriz de riesgos | Modelo de calidad |
| [`02_PLANES_OPERACION.md`](02_PLANES_OPERACION.md) | Plan de instalación, respaldo, migración y capacitación | Planes |
| [`03_MANUAL_INSTALACION.md`](03_MANUAL_INSTALACION.md) | Instalación paso a paso y solución de problemas | Manuales |
| [`04_MANUAL_TECNICO.md`](04_MANUAL_TECNICO.md) | Arquitectura, módulos, endpoints, seguridad, CI/CD y operación | Manuales |
| [`05_MANUAL_USUARIO.md`](05_MANUAL_USUARIO.md) | Flujos de cliente, técnico y administrador | Manuales |
| [`06_CONTROL_DE_VERSIONES.md`](06_CONTROL_DE_VERSIONES.md) | Ramas, commits, PR, protección de `main`, rollback | Control de versiones |
| [`07_TECNICAS_DE_PRUEBA.md`](07_TECNICAS_DE_PRUEBA.md) | Pirámide, técnicas de diseño, mutación, E2E y CI | Técnica de pruebas |

## Ruta rápida para la exposición (20 min)

1. `00_GUION_SUSTENTACION.md` → secciones 0-3 (contexto, arquitectura, demo).
2. `00_GUION_SUSTENTACION.md` → sección 3, bloques de pruebas y CI/CD.
3. `01_MODELO_DE_CALIDAD.md` → tabla ISO 25010.
4. `02_PLANES_OPERACION.md` → tabla resumen de los cuatro planes.
5. `03`, `04`, `05` → índice de manuales.
6. `06_CONTROL_DE_VERSIONES.md` → `git log` y PR.
7. `07_TECNICAS_DE_PRUEBA.md` → una prueba por dentro y mutación.

## Comandos de verificación (copiar y pegar)

```powershell
cd C:\Users\Anrid\backend_plomaap
.\venv\Scripts\Activate.ps1

# Suite y cobertura
python -m pytest -m unit -q
python -m coverage erase
python -m coverage run --source=api/utils,api/services -m pytest -m unit -q
python -m coverage report -m

# Integración (requiere PostgreSQL)
$env:TEST_USE_CONFIGURED_DB = '1'
python -m pytest -m integration -q --create-db
Remove-Item Env:TEST_USE_CONFIGURED_DB

# Calidad
python -m ruff check .
python -m bandit -q -r api -x api/tests,api/migrations -lll

# API local
python manage.py runserver 0.0.0.0:5000
# En otra terminal:
curl.exe -s http://localhost:5000/api/health
```

## Checklist de evidencias

- [ ] Diagrama UML de despliegue abierto (`docs/despliegue/diagrama_despliegue.svg`).
- [ ] Health checks de Vercel, AWS y Oracle respondiendo.
- [ ] Dashboard HAProxy con los dos backends `UP`.
- [ ] `pytest -m unit -q` → `517 passed`.
- [ ] `coverage report` → `100 %`.
- [ ] Una ejecución de **Migraciones** o **Despliegue** en verde.
- [ ] `git log --oneline --graph` y una PR.
- [ ] Modelo de calidad y planes abiertos.
- [ ] Manuales abiertos.
- [ ] `.env` cerrado y secretos fuera de pantalla.

> **Nota:** si el evaluador pregunta por el workflow **Pruebas**, lee la sección
> 8 del guion. El CD está verde; el job `calidad` detecta una entrega individual
> que no cumple el contrato. Es una demostración de que el gate funciona.
