# Runners self-hosted para AWS y Oracle

Esta es la vía recomendada para desplegar en AWS y Oracle cuando el puerto 22
no está abierto a Internet (o la IP del runner de GitHub cambia).

En lugar de que GitHub entre por SSH al servidor, se instala un **runner de
GitHub Actions dentro del propio servidor**. El runner se conecta él mismo a
GitHub por HTTPS (saliente), descarga el código y ejecuta el despliegue en
local. No hace falta abrir ningún puerto de entrada.

## Cuándo usarlo

| Situación | Modo recomendado |
|---|---|
| El puerto 22 del servidor es alcanzable desde GitHub | Runner de GitHub + SSH (por defecto) |
| El puerto 22 está cerrado, filtrado o la IP es dinámica | Runner self-hosted |
| El servidor está detrás de un firewall corporativo | Runner self-hosted |

El workflow `despliegue.yml` soporta los dos modos a la vez, por destino:

- `AWS_RUNNER` sin definir o con otro valor → job `desplegar-aws` (SSH).
- `AWS_RUNNER=self-hosted` → job `desplegar-aws-local` (runner en el servidor).
- Igual para Oracle con `ORACLE_RUNNER`.

Si defines la variable pero el runner no está en línea, el job queda en cola
hasta que aparezca. **Configura la variable solo después de registrar el
runner.**

## 1. Registrar el runner en GitHub

### Vía rápida (script incluido)

Desde el servidor, con el usuario dueño de la app:

```bash
cd /ruta/al/repo
REPO_URL=https://github.com/Ricy24/plomaap_django \
RUNNER_TOKEN=<TOKEN_DEL_PORTAL> \
LABELS=self-hosted,linux,aws \
RUNNER_NAME=aws-plomaap \
./scripts/instalar_runner_github.sh
```

En Oracle usa `LABELS=self-hosted,linux,oracle` y `RUNNER_NAME=oracle-plomaap`.

### Vía manual

1. Entra en `Settings → Actions → Runners → New self-hosted runner`.
2. Elige Linux x64 y copia el token que aparece.
3. Ejecuta el runner con el **mismo usuario dueño de la aplicación** (en las
   imágenes de Ubuntu suele ser `ubuntu`). Así el `git reset --hard`,
   `pip install` y `collectstatic` tienen permisos sobre el repo y el
   virtualenv. No lo ejecutes como `root`.

```bash
sudo mkdir -p /opt/actions-runner
sudo chown "$USER":"$USER" /opt/actions-runner
cd /opt/actions-runner
curl -o actions-runner.tar.gz -L \
  https://github.com/actions/runner/releases/latest/download/actions-runner-linux-x64.tar.gz
tar xzf actions-runner.tar.gz
./config.sh \
  --url https://github.com/Ricy24/plomaap_django \
  --token <TOKEN_DEL_PASO_2> \
  --labels self-hosted,linux,aws \
  --name aws-plomaap \
  --unattended
```

En Oracle cambia `--labels self-hosted,linux,oracle` y `--name oracle-plomaap`.

4. Instálalo como servicio para que sobreviva a reinicios:

```bash
sudo ./svc.sh install "$USER"
sudo ./svc.sh start
sudo ./svc.sh status
```

> Si prefieres un usuario dedicado (`github-runner`), tendrás que darle la
> propiedad del directorio de la app y del virtualenv, o el despliegue fallará
> al hacer `git reset --hard`.

## 2. Permisos que necesita el runner

### AWS

El despliegue ejecuta `systemctl restart plomaap plomaap2` y
`systemctl reload nginx`. Si el usuario del runner ya tiene sudo sin
contraseña (habitual en las imágenes de Ubuntu), no hay que hacer nada. Si no,
crea una regla acotada:

```bash
sudo tee /etc/sudoers.d/plomaap-runner >/dev/null <<'EOF'
ubuntu ALL=(root) NOPASSWD: /bin/systemctl restart plomaap, /bin/systemctl restart plomaap2, /bin/systemctl reload nginx
EOF
sudo chmod 440 /etc/sudoers.d/plomaap-runner
sudo visudo -cf /etc/sudoers.d/plomaap-runner
```

Cambia `ubuntu` por el usuario real del runner. Comprueba también que la ruta
del repo y el virtualenv existen:

```bash
test -d /opt/plomaap/backend && test -x /opt/plomaap/backend/venv/bin/python
```

### Oracle

El despliegue usa Docker Compose. Añade el usuario del runner al grupo `docker`:

```bash
sudo usermod -aG docker "$USER"
```

Cierra y vuelve a abrir la sesión (o reinicia el servicio del runner) para que
el grupo surta efecto. Comprueba que el runner ve el repositorio y el
`docker-compose.yml`:

```bash
docker compose version
test -d /home/ubuntu/plomaap/backend
```

## 3. Configurar las variables del repositorio

Con el runner ya en línea:

```bash
gh variable set AWS_RUNNER    --body self-hosted -R Ricy24/plomaap_django
gh variable set ORACLE_RUNNER --body self-hosted -R Ricy24/plomaap_django
```

Opcionalmente, si la ruta del repo en el servidor no es la de los secretos
`AWS_APP_DIR` / `ORACLE_APP_DIR`, define la ruta como variable:

```bash
gh variable set AWS_APP_DIR    --body /ruta/al/repo   -R Ricy24/plomaap_django
gh variable set ORACLE_APP_DIR --body /ruta/padre     -R Ricy24/plomaap_django
```

El job toma primero el secreto y, si no existe, la variable.

## 4. Volver al modo SSH

Borra la variable y el workflow vuelve al job SSH en el siguiente push:

```bash
gh variable delete AWS_RUNNER    -R Ricy24/plomaap_django
gh variable delete ORACLE_RUNNER -R Ricy24/plomaap_django
```

## Seguridad

- Un runner self-hosted ejecuta código del repositorio con los permisos del
  usuario del runner. Úsalo solo con código de confianza.
- No lo asignes a workflows de `pull_request` de forks; este workflow solo
  corre en `push` a `main` y en `workflow_dispatch` (requiere permisos de
  escritura).
- El runner se conecta por HTTPS saliente; no abras el puerto 22 ni otros
  puertos de entrada.
- Revisa periódicamente `Settings → Actions → Runners` y elimina runners que
  ya no uses.
