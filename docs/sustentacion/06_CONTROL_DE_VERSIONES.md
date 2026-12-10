# Control de versiones — PlomApp Backend

> **Herramienta:** Git + GitHub
> **Repositorio:** https://github.com/Ricy24/plomaap_django
> **Rama principal:** `main` (protegida)
> **Modelo:** ramas por integrante + Pull Request + revisión obligatoria

---

## 1. Por qué este documento

El ítem de la rúbrica pide **"se evidencia el uso de sistemas de control de
versiones"**. No basta con tener `.git`: hay que demostrar un flujo de trabajo
ordenado, trazable y con reglas. Este documento lo describe y muestra cómo
evidenciarlo en vivo.

---

## 2. Repositorio y remotos

```powershell
git remote -v
```

```text
origin      https://github.com/Ricy24/plomaap_django.git (fetch/push)
old-origin  https://github.com/Ricy24/backend_plomaap (fetch/push)
```

- **`origin`** es el repositorio activo de la migración a Django.
- **`old-origin`** conserva el historial del repositorio Flask anterior. Se
  mantiene como referencia histórica, no se usa para integrar cambios.

---

## 3. Ramas

```powershell
git branch -a
```

| Rama | Propósito | Estado |
|---|---|---|
| `main` | Producción; solo entra por PR | Protegida |
| `dev_Andres` | Integración/desarrollo de Andrés | Activa |
| `Dairon` | Trabajo de Dairon | Activa |
| `Kevin` | Trabajo de Kevin | Activa |
| `Sebastian` | Trabajo de Sebastián | Activa |
| `legacy-backend-plomaap` | Referencia del backend anterior | Histórica |

**Convención:**

- `main` siempre desplegable.
- Cada integrante trabaja en su rama o en `pruebas/<nombre>`.
- Las ramas se integran por PR; no se hace push directo a `main`.
- Una rama se elimina después del merge (GitHub puede hacerlo automáticamente).

---

## 4. Convención de commits

Se usa **Conventional Commits**:

```text
<tipo>(<alcance>): <descripción en imperativo>
```

| Tipo | Uso | Ejemplo real del repositorio |
|---|---|---|
| `feat` | Nueva funcionalidad | `feat(seguridad): rate limiting, logging de seguridad y correccion de CORS` |
| `fix` | Corrección | `fix(citas): evita doble reserva con select_for_update` |
| `docs` | Documentación | `docs(ci): script e instrucciones para runners self-hosted` |
| `ci` | Pipeline | `ci(cd): soporta runners self-hosted para AWS y Oracle` |
| `refactor` | Reestructuración sin cambiar comportamiento | `refactor(pruebas): elimina entrega de integrante 3` |
| `test` | Pruebas | `test(rate-limit): cubre el decorador al 100 %` |

**Buenas prácticas:**

- Un commit = un cambio coherente.
- Mensaje en imperativo ("agrega", no "agregado").
- Referencia el issue si existe (`closes #12`).
- No commitear secretos, `db.sqlite3`, `backups/`, `venv/` ni `__pycache__/`.

---

## 5. Flujo de trabajo (paso a paso)

### 5.1 Para el responsable

```powershell
git checkout main
git pull origin main
git checkout -b feat/mi-cambio

# ... trabajar ...

git add <archivos>
git commit -m "feat(modulo): describe el cambio"
git push -u origin feat/mi-cambio
```

Luego abre el PR en GitHub hacia `main`.

### 5.2 Para un integrante que entrega pruebas

1. Haz **fork** de `Ricy24/plomaap_django`.
2. Crea la rama `pruebas/tu-nombre`.
3. Crea **solo tu archivo** en
   `api/tests/unit/equipo/integrante_X/`.
4. Ejecuta:

```powershell
python -m pytest api/tests/unit/equipo/integrante_X -q
python scripts/check_entrega_equipo.py --integrante <clave>
python scripts/mutar_entrega.py --integrante <clave> --ronda base
```

5. Sube la rama a tu fork.
6. Abre un **Pull Request** hacia `main` usando la plantilla.
7. Espera los checks y la aprobación del responsable.

Guía detallada: `docs/pruebas/COMO_SUBIR.md`.

---

## 6. Pull Request

La plantilla está en `.github/pull_request_template.md` y exige:

- [ ] Solo se modificó la carpeta del integrante (si aplica).
- [ ] Nombres de archivo y prueba según contrato.
- [ ] `pytest api/tests/unit/equipo -q` pasa.
- [ ] `check_entrega_equipo.py --integrante <clave>` pasa.
- [ ] `mutar_entrega.py --integrante <clave> --ronda <ronda>` pasa.
- [ ] No se copiaron pruebas ni se usaron mocks/atajos.

**Evidencia en el PR:** pegar la salida de pytest y del script de roturas.

---

## 7. Protección de `main`

`main` tiene reglas configuradas en GitHub:

| Regla | Efecto |
|---|---|
| Checks obligatorios | `calidad`, `unit-sqlite`, `unit-postgres`, `unit-mysql`, `integration-postgres`, `mutacion`, `required` |
| Rama actualizada | El PR debe estar al día con `main` |
| Prohibido push directo | Todo entra por PR |
| Prohibido force push | No se reescribe el historial de `main` |
| Prohibido borrar la rama | No se elimina `main` |
| Conversaciones resueltas | No se mergea con comentarios abiertos |
| Aprobación del responsable | `.github/CODEOWNERS` → `@Ricy24` |
| `enforce_admins` | Ni el admin mergea con checks en rojo |

Verificación:

```powershell
gh api repos/Ricy24/plomaap_django/branches/main/protection
```

> Si GitHub muestra un error de facturación, los jobs no arrancan. Se resuelve en
> **Settings → Billing and plans**. Mientras tanto, las pruebas se ejecutan en
> local con `scripts/verificar_todo.py`.

---

## 8. Etiquetas y releases (recomendado)

```powershell
git tag -a v1.0.0 -m "PlomApp backend migrado a Django"
git push origin v1.0.0
```

- `v1.0.0`: migración Flask → Django completa.
- `v1.1.0`: rate limiting, logging de seguridad y CORS.
- `v1.2.0`: despliegue multi-nube + HAProxy.
- `v1.3.0`: runners self-hosted + documentación de sustentación.

Las releases permiten volver a un punto conocido y adjuntar el diagrama y los
manuales.

---

## 9. Rollback

### 9.1 Revertir un commit en `main`

```powershell
git checkout main
git pull origin main
git revert <sha>
git push origin main
```

El push dispara el workflow **Despliegue** y publica la versión anterior.

### 9.2 Desplegar un commit específico

```powershell
gh workflow run despliegue.yml -f destino=todos -f ref=<rama-o-sha> -f migrar=true
```

### 9.3 Volver atrás en un servidor

```bash
cd /opt/plomaap/backend
git fetch --prune origin
git reset --hard <sha>
./venv/bin/python manage.py migrate --check
sudo systemctl restart plomaap plomaap2
curl -fsS https://plomaap.duckdns.org/api/health
```

> Las migraciones son reversibles y el workflow `migraciones` lo valida
> (`migrate api zero` → `migrate`).

---

## 10. Higiene del repositorio

`.gitignore` excluye, entre otros:

- `venv/`, `__pycache__/`, `*.pyc`
- `.env` (secretos)
- `db.sqlite3`
- `backups/`
- `staticfiles/`
- `.pytest_cache/`, `.ruff_cache/`
- `docs/.interno/` (Excel de regresión local)

**Antes de cada commit:**

```powershell
git status
git diff --staged
```

Nunca agregues `.env`, llaves SSH, dumps o capturas con datos personales.

---

## 11. Cómo evidenciarlo en la sustentación

### 11.1 Historial

```powershell
git log --oneline --graph --all -20
```

Muestra ramas, merges y mensajes convencionales.

### 11.2 Estado

```powershell
git status
git remote -v
git branch -a
```

### 11.3 Diff de un cambio

```powershell
git show --stat HEAD
git show HEAD -- .github/workflows/despliegue.yml
```

### 11.4 PR y protección

- Abre un PR real (o uno histórico) y muestra:
  - La plantilla completada.
  - Los checks en verde/rojo.
  - La aprobación del responsable.
  - El botón **Merge** bloqueado hasta cumplir.
- Abre **Settings → Branches → main** y muestra la regla.

### 11.5 Frase para el evaluador

> "El control de versiones no es solo `git init`: tenemos ramas por integrante,
> mensajes convencionales, PR con plantilla, revisión obligatoria, checks
> automáticos y protección de `main`. Cualquier cambio es trazable desde el
> commit hasta el despliegue."

---

## 12. Referencias

- `CONTRIBUTING.md` — reglas para contribuir.
- `.github/CODEOWNERS` — responsable de revisión.
- `.github/pull_request_template.md` — checklist del PR.
- `docs/pruebas/COMO_SUBIR.md` — fork, rama, commit y PR.
- `.github/workflows/*.yml` — checks que protegen `main`.
- `docs/sustentacion/00_GUION_SUSTENTACION.md` — guion de exposición.
