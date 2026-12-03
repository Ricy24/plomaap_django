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

1. Entra en `Settings → Actions → Runners → New self-hosted runner`.
2. Elige Linux x64 y copia el token que aparece.
3. En el servidor, crea un usuario dedicado (no ejecutes el runner como root):

```bash
sudo useradd -m -s /bin/bash github-runner
sudo mkdir -p /opt/actions-runner
sudo chown github-runner:github-runner /opt/actions-runner
```

4. Descarga e instala el runner como `github-runner`:

```bash
sudo -iu github-runner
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

5. Instálalo como servicio para que sobreviva a reinicios:

```bash
sudo ./svc.sh install github-runner
sudo ./svc.sh start
sudo ./svc.sh status
```

## 2. Permisos que necesita el runner

### AWS

El despliegue ejecuta `systemctl restart plomaap plomaap2` y
`systemctl reload nginx`. Da permiso sin contraseña solo a esos comandos:

```bash
sudo tee /etc/sudoers.d/github-runner-plomaap >/dev/null <<'EOF'
github-runner ALL=(root) NOPASSWD: /bin/systemctl restart plomaap, /bin/systemctl restart plomaap2, /bin/systemctl reload nginx
EOF
sudo chmod 440 /etc/sudoers.d/github-runner-plomaap
```

Comprueba también que la ruta del repo y el virtualenv existen:

```bash
test -d /ruta/al/repo && test -x /ruta/al/repo/venv/bin/python
```

### Oracle

El despliegue usa Docker Compose. Añade el usuario al grupo `docker`:

```bash
sudo usermod -aG docker github-runner
```

Y comprueba que el runner ve el repositorio y el `docker-compose.yml`:

```bash
test -d /ruta/padre/backend && docker compose version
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
