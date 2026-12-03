#!/usr/bin/env bash
# Instala un runner self-hosted de GitHub Actions en este servidor.
#
# Pensado para servidores cuyo puerto 22 no está abierto a Internet: el runner
# se conecta él mismo a GitHub por HTTPS saliente.
#
# Requisitos:
#   - Ejecutarlo con el usuario dueño de la aplicación (p. ej. `ubuntu`), no root.
#   - RUNNER_TOKEN: token de Settings -> Actions -> Runners -> New self-hosted runner.
#
# Uso:
#   REPO_URL=https://github.com/Ricy24/plomaap_django \
#   RUNNER_TOKEN=XXXX \
#   LABELS=self-hosted,linux,aws \
#   RUNNER_NAME=aws-plomaap \
#   ./scripts/instalar_runner_github.sh
set -euo pipefail

RUNNER_DIR="${RUNNER_DIR:-/opt/actions-runner}"
REPO_URL="${REPO_URL:-https://github.com/Ricy24/plomaap_django}"
LABELS="${LABELS:-self-hosted,linux}"
RUNNER_NAME="${RUNNER_NAME:-$(hostname)-plomaap}"
RUNNER_TOKEN="${RUNNER_TOKEN:-}"

if [ "$(id -u)" -eq 0 ]; then
  echo "No ejecutes este script como root: usa el usuario dueño de la app." >&2
  exit 1
fi
if [ -z "$RUNNER_TOKEN" ]; then
  echo "Falta RUNNER_TOKEN (Settings -> Actions -> Runners -> New runner)." >&2
  exit 1
fi

echo "==> Directorio del runner: $RUNNER_DIR"
sudo mkdir -p "$RUNNER_DIR"
sudo chown "$USER":"$USER" "$RUNNER_DIR"
cd "$RUNNER_DIR"

echo "==> Descargando el runner"
curl -fsSL -o actions-runner.tar.gz \
  "https://github.com/actions/runner/releases/latest/download/actions-runner-linux-x64.tar.gz"
tar xzf actions-runner.tar.gz

echo "==> Registrando el runner '$RUNNER_NAME' con etiquetas '$LABELS'"
./config.sh \
  --unattended \
  --replace \
  --url "$REPO_URL" \
  --token "$RUNNER_TOKEN" \
  --labels "$LABELS" \
  --name "$RUNNER_NAME"

echo "==> Instalando como servicio"
if systemctl list-unit-files 'actions.runner.*' --no-legend 2>/dev/null | grep -q .; then
  echo "Ya existe un servicio de runner; se reinicia el existente."
else
  sudo ./svc.sh install "$USER"
fi
sudo ./svc.sh start
sudo ./svc.sh status || true

echo
echo "Listo. Comprueba en GitHub: Settings -> Actions -> Runners."
echo "Después activa el modo local en el repositorio:"
echo "  gh variable set AWS_RUNNER    --body self-hosted -R Ricy24/plomaap_django"
echo "  gh variable set ORACLE_RUNNER --body self-hosted -R Ricy24/plomaap_django"
