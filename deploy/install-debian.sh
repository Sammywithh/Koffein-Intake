#!/usr/bin/env bash
# ==============================================================================
# Koffein-Intake — Installations- & Autostart-Skript für Debian 13 (Proxmox LXC)
# ==============================================================================
# Richtet Python-venv, unprivilegierten Systembenutzer, FHS-Datenverzeichnis und
# systemd-Autostart (enable --now) idempotent ein. Kann für Updates erneut
# ausgeführt werden, ohne bestehende Daten oder Konfiguration zu überschreiben.
# ==============================================================================
set -euo pipefail

SERVICE_NAME="koffein-intake"
SERVICE_USER="koffein"
INSTALL_DIR="/opt/koffein-intake"
DATA_DIR="/var/lib/koffein-intake"
CONFIG_DIR="/etc/koffein-intake"
ENV_FILE="${CONFIG_DIR}/koffein-intake.env"
UNIT_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

HOST="0.0.0.0"
PORT="8765"
TIMEZONE="Europe/Berlin"
REPO_URL="https://github.com/Sammywithh/Koffein-Intake.git"
BRANCH="main"
UNINSTALL=0

usage() {
  cat <<EOF
Verwendung: sudo bash deploy/install-debian.sh [OPTIONEN]

Optionen:
  --host <IP>          Bind-Adresse (Standard: ${HOST})
  --port <PORT>        HTTP-Port (Standard: ${PORT})
  --install-dir <DIR>  Zielverzeichnis für Code & .venv (Standard: ${INSTALL_DIR})
  --data-dir <DIR>     Persistentes Datenverzeichnis (Standard: ${DATA_DIR})
  --user <USER>        Systembenutzer für den Dienst (Standard: ${SERVICE_USER})
  --tz <TIMEZONE>      TZ-Umgebungsvariable für den Dienst (Standard: ${TIMEZONE})
  --repo-url <URL>     Git-Repository (falls Skript außerhalb eines Checkouts läuft)
  --branch <BRANCH>    Git-Branch bei Remote-Installation (Standard: ${BRANCH})
  --uninstall          Entfernt systemd-Dienst und Installationsverzeichnis (Daten bleiben erhalten)
  -h, --help           Diese Hilfe anzeigen
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host)        HOST="$2"; shift 2 ;;
    --port)        PORT="$2"; shift 2 ;;
    --install-dir) INSTALL_DIR="$2"; shift 2 ;;
    --data-dir)    DATA_DIR="$2"; shift 2 ;;
    --user)        SERVICE_USER="$2"; shift 2 ;;
    --tz)          TIMEZONE="$2"; shift 2 ;;
    --repo-url)    REPO_URL="$2"; shift 2 ;;
    --branch)      BRANCH="$2"; shift 2 ;;
    --uninstall)   UNINSTALL=1; shift ;;
    -h|--help)     usage; exit 0 ;;
    *)
      echo "Unbekannte Option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ "${EUID}" -ne 0 ]]; then
  echo "Fehler: Dieses Skript muss als root (z. B. mit sudo) ausgeführt werden." >&2
  exit 1
fi

if ! command -v systemctl >/dev/null 2>&1; then
  echo "Fehler: systemd (systemctl) wurde nicht gefunden." >&2
  exit 1
fi

if [[ "${UNINSTALL}" -eq 1 ]]; then
  echo "==> Deinstalliere ${SERVICE_NAME}..."
  systemctl disable --now "${SERVICE_NAME}.service" 2>/dev/null || true
  rm -f "${UNIT_FILE}"
  systemctl daemon-reload
  rm -rf "${INSTALL_DIR}"
  echo "Dienst und Installationsverzeichnis (${INSTALL_DIR}) wurden entfernt."
  echo "Hinweis: Persistente Daten (${DATA_DIR}) und Konfiguration (${CONFIG_DIR}) wurden aus Sicherheitsgründen behalten."
  exit 0
fi

if ! command -v apt-get >/dev/null 2>&1; then
  echo "Fehler: apt-get nicht gefunden. Dieses Skript ist für Debian/Ubuntu (insb. Debian 13 LXC) gedacht." >&2
  exit 1
fi

echo "==> [1/6] Installiere benötigte Debian-Pakete..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
  python3 \
  python3-venv \
  python3-pip \
  git \
  curl \
  ca-certificates \
  sqlite3 \
  rsync

echo "==> [2/6] Richte Systembenutzer '${SERVICE_USER}' und Verzeichnisse ein..."
if ! id -u "${SERVICE_USER}" >/dev/null 2>&1; then
  useradd \
    --system \
    --no-create-home \
    --home-dir "${DATA_DIR}" \
    --shell /usr/sbin/nologin \
    "${SERVICE_USER}"
fi

mkdir -p "${INSTALL_DIR}" "${DATA_DIR}" "${CONFIG_DIR}"
chown -R "${SERVICE_USER}:${SERVICE_USER}" "${DATA_DIR}"
chmod 0750 "${DATA_DIR}"

echo "==> [3/6] Synchronisiere Anwendungsdateien nach ${INSTALL_DIR}..."
SCRIPT_SOURCE="${BASH_SOURCE[0]:-}"
SOURCE_DIR=""
if [[ -n "${SCRIPT_SOURCE}" && -f "${SCRIPT_SOURCE}" ]]; then
  CANDIDATE_DIR="$(cd "$(dirname "${SCRIPT_SOURCE}")/.." && pwd)"
  if [[ -f "${CANDIDATE_DIR}/pyproject.toml" && -f "${CANDIDATE_DIR}/run.py" ]]; then
    SOURCE_DIR="${CANDIDATE_DIR}"
  fi
fi

if [[ -n "${SOURCE_DIR}" ]]; then
  SRC_REAL="$(realpath "${SOURCE_DIR}")"
  DST_REAL="$(realpath "${INSTALL_DIR}")"
  if [[ "${SRC_REAL}" != "${DST_REAL}" ]]; then
    rsync -a --delete \
      --exclude '.git' \
      --exclude '.venv' \
      --exclude '.pytest_cache' \
      --exclude '__pycache__' \
      --exclude 'data' \
      --exclude '*.db' \
      --exclude '*.db-shm' \
      --exclude '*.db-wal' \
      "${SOURCE_DIR}/" "${INSTALL_DIR}/"
  else
    echo "    Quelle entspricht Zielverzeichnis (${INSTALL_DIR}), überspringe rsync."
  fi
else
  if [[ -d "${INSTALL_DIR}/.git" ]]; then
    git -C "${INSTALL_DIR}" fetch --depth 1 origin "${BRANCH}"
    git -C "${INSTALL_DIR}" reset --hard "origin/${BRANCH}"
  else
    rm -rf "${INSTALL_DIR}"
    git clone --depth 1 --branch "${BRANCH}" "${REPO_URL}" "${INSTALL_DIR}"
  fi
fi

chmod +x "${INSTALL_DIR}/run.py" "${INSTALL_DIR}/start.sh" 2>/dev/null || true

echo "==> [4/6] Erstelle/aktualisiere isolierte Python-Umgebung (.venv)..."
if [[ ! -x "${INSTALL_DIR}/.venv/bin/python" ]]; then
  python3 -m venv "${INSTALL_DIR}/.venv"
fi

"${INSTALL_DIR}/.venv/bin/python" -m pip install --disable-pip-version-check --quiet --upgrade pip setuptools wheel
"${INSTALL_DIR}/.venv/bin/python" -m pip install --disable-pip-version-check --no-cache-dir "${INSTALL_DIR}"

chown -R root:"${SERVICE_USER}" "${INSTALL_DIR}"
chmod -R g+rX,o-rwx "${INSTALL_DIR}"

echo "==> [5/6] Erstelle Konfiguration und systemd-Autostart-Unit..."
if [[ ! -f "${ENV_FILE}" ]]; then
  cat > "${ENV_FILE}" <<EOF
# Konfiguration für ${SERVICE_NAME}.service
KOFFEIN_HOST=${HOST}
KOFFEIN_PORT=${PORT}
KOFFEIN_DATA_DIR=${DATA_DIR}
KOFFEIN_NO_BROWSER=1
KOFFEIN_PROXY_HEADERS=0
KOFFEIN_FORWARDED_ALLOW_IPS=127.0.0.1
KOFFEIN_LOG_LEVEL=info
TZ=${TIMEZONE}
EOF
  chown root:"${SERVICE_USER}" "${ENV_FILE}"
  chmod 0640 "${ENV_FILE}"
  echo "    Neue Konfigurationsdatei erstellt: ${ENV_FILE}"
else
  echo "    Bestehende Konfigurationsdatei beibehalten: ${ENV_FILE}"
fi

cat > "${UNIT_FILE}" <<EOF
[Unit]
Description=Koffein-Intake — Pharmakokinetik-Monitor & Optimierer
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=${SERVICE_USER}
Group=${SERVICE_USER}
WorkingDirectory=${INSTALL_DIR}
EnvironmentFile=-${ENV_FILE}
ExecStart=${INSTALL_DIR}/.venv/bin/python ${INSTALL_DIR}/run.py --no-browser
Restart=on-failure
RestartSec=5
TimeoutStopSec=15
NoNewPrivileges=true
UMask=0027
LimitNOFILE=4096

[Install]
WantedBy=multi-user.target
EOF

chmod 0644 "${UNIT_FILE}"
systemctl daemon-reload
systemctl enable "${SERVICE_NAME}.service"
systemctl restart "${SERVICE_NAME}.service"

echo "==> [6/6] Prüfe Dienststatus und /healthz..."
ACTIVE_PORT="$(grep -E '^KOFFEIN_PORT=' "${ENV_FILE}" | tail -n 1 | cut -d= -f2- | tr -d '[:space:]' || true)"
ACTIVE_PORT="${ACTIVE_PORT:-${PORT}}"

HEALTH_OK=0
for _ in $(seq 1 15); do
  if curl -fsS "http://127.0.0.1:${ACTIVE_PORT}/healthz" >/dev/null 2>&1; then
    HEALTH_OK=1
    break
  fi
  sleep 1
done

if [[ "${HEALTH_OK}" -ne 1 ]] || ! systemctl is-active --quiet "${SERVICE_NAME}.service"; then
  echo "Fehler: Dienst antwortet nicht auf http://127.0.0.1:${ACTIVE_PORT}/healthz" >&2
  journalctl -u "${SERVICE_NAME}.service" -n 30 --no-pager >&2 || true
  exit 1
fi

PRIMARY_IP="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
echo ""
echo "=============================================================================="
echo " Installation abgeschlossen — ${SERVICE_NAME} läuft und ist im Autostart aktiv."
echo "=============================================================================="
echo " Healthcheck : http://127.0.0.1:${ACTIVE_PORT}/healthz"
if [[ -n "${PRIMARY_IP}" ]]; then
  echo " Web-UI (LAN): http://${PRIMARY_IP}:${ACTIVE_PORT}"
fi
echo " Konfiguration: ${ENV_FILE}"
echo " SQLite-Daten : ${DATA_DIR}/koffein_intake.db"
echo ""
echo " Nützliche Befehle:"
echo "   systemctl status ${SERVICE_NAME}"
echo "   journalctl -u ${SERVICE_NAME} -f"
echo "   sqlite3 ${DATA_DIR}/koffein_intake.db \".backup '${DATA_DIR}/backup.db'\""
echo "=============================================================================="
