#!/usr/bin/env bash
set -euo pipefail

# PHANTOM Cross-Platform Installer (macOS & Linux)
# Installs Miniforge/Conda (if missing), creates the `phantom_env` environment
# with Snakemake + Python dependencies, installs PHANTOM, and exposes `phantom`
# and `snakemake` on PATH (~/.local/bin).
#
# Usage:
#   bash scripts/install_phantom.sh [--dir PATH] [--repo OWNER/REPO] [--skip-download] [--skip-db-install]

REPO="DKutzen22/phantom"
INSTALL_DIR="${PHANTOM_INSTALL_DIR:-${HOME}/.local/share/phantom}"
SKIP_DOWNLOAD=0
SKIP_DB_INSTALL=0

while [ $# -gt 0 ]; do
  case "$1" in
    --dir)
      INSTALL_DIR="$2"
      shift 2
      ;;
    --repo)
      REPO="$2"
      shift 2
      ;;
    --skip-download)
      SKIP_DOWNLOAD=1
      shift
      ;;
    --skip-db-install)
      SKIP_DB_INSTALL=1
      shift
      ;;
    *)
      shift
      ;;
  esac
done

OS_NAME="$(uname -s)"
ARCH_NAME="$(uname -m)"
echo "[PHANTOM] Detected ${OS_NAME} (${ARCH_NAME})"

if [ "${OS_NAME}" != "Darwin" ] && [ "${OS_NAME}" != "Linux" ]; then
  echo "[PHANTOM] Error: This installer supports macOS and Linux (detected: ${OS_NAME})." >&2
  exit 1
fi

# 1. Locate or install Conda / Mamba (required for Snakemake per-rule conda envs)
find_conda_bin() {
  local c
  for c in \
    "$(command -v mamba 2>/dev/null || true)" \
    "$(command -v conda 2>/dev/null || true)" \
    "${HOME}/miniforge3/bin/mamba" \
    "${HOME}/miniforge3/bin/conda" \
    "${HOME}/mambaforge/bin/mamba" \
    "${HOME}/mambaforge/bin/conda" \
    "${HOME}/miniconda3/bin/conda" \
    "${HOME}/anaconda3/bin/conda" \
    "/opt/homebrew/Caskroom/miniforge/base/bin/conda" \
    "/opt/homebrew/bin/conda"; do
    if [ -n "${c}" ] && [ -x "${c}" ]; then
      echo "${c}"
      return 0
    fi
  done
  return 1
}

CONDA_BIN="$(find_conda_bin || true)"
if [ -z "${CONDA_BIN}" ]; then
  echo "[PHANTOM] Conda/Mamba not found. Installing Miniforge3 to ${HOME}/miniforge3..."
  MF_ARCH="${ARCH_NAME}"
  if [ "${OS_NAME}" = "Darwin" ] && [ "${MF_ARCH}" = "arm64" ]; then
    MF_ARCH="arm64"
  elif [ "${OS_NAME}" = "Linux" ] && [ "${MF_ARCH}" = "arm64" ]; then
    MF_ARCH="aarch64"
  fi
  MF_URL="https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-${OS_NAME}-${MF_ARCH}.sh"
  MF_SH="$(mktemp "${TMPDIR:-/tmp}/miniforge3.XXXXXX.sh")"
  curl -fsSL "${MF_URL}" -o "${MF_SH}"
  bash "${MF_SH}" -b -p "${HOME}/miniforge3"
  rm -f "${MF_SH}"
  CONDA_BIN="${HOME}/miniforge3/bin/conda"
fi

CONDA_BASE="$(cd "$(dirname "${CONDA_BIN}")/.." && pwd)"
echo "[PHANTOM] Using Conda/Mamba: ${CONDA_BIN} (base: ${CONDA_BASE})"

# 2. Create or verify the `phantom_env` environment
ENV_NAME="phantom_env"
ENV_DIR="${CONDA_BASE}/envs/${ENV_NAME}"
if [ ! -x "${ENV_DIR}/bin/snakemake" ] || [ ! -x "${ENV_DIR}/bin/python" ] || [ ! -x "${ENV_DIR}/bin/pip" ]; then
  echo "[PHANTOM] Creating '${ENV_NAME}' environment (Python >= 3.9, pip, Snakemake, Pydantic, PyYAML, Rich, zstandard)..."
  "${CONDA_BIN}" create -y -n "${ENV_NAME}" -c conda-forge -c bioconda \
    "python>=3.9" "pip" "snakemake>=7.32.4" "pydantic>=2.0.0" "pyyaml" "rich" "zstandard"
fi

ENV_BIN="${ENV_DIR}/bin"
ENV_PYTHON="${ENV_BIN}/python"
ENV_PIP="${ENV_BIN}/pip"

# 3. Download PHANTOM source if needed
if [ "${SKIP_DOWNLOAD}" -eq 0 ] && [ ! -f "${INSTALL_DIR}/workflow/Snakefile" ]; then
  echo "[PHANTOM] Downloading PHANTOM from GitHub (${REPO}) to ${INSTALL_DIR}..."
  mkdir -p "$(dirname "${INSTALL_DIR}")"
  TAR_URL="https://github.com/${REPO}/archive/refs/heads/main.tar.gz"
  if command -v curl >/dev/null 2>&1; then
    REL_TAR="$("${ENV_PYTHON}" -c "
import json, urllib.request
try:
    req = urllib.request.Request('https://api.github.com/repos/${REPO}/releases/latest', headers={'User-Agent': 'phantom-installer'})
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode())
        print(data.get('tarball_url', ''))
except Exception:
    pass
" 2>/dev/null || true)"
    if [ -n "${REL_TAR}" ]; then
      TAR_URL="${REL_TAR}"
    fi
    TMP_TAR="$(mktemp "${TMPDIR:-/tmp}/phantom.XXXXXX.tar.gz")"
    curl -fsSL "${TAR_URL}" -o "${TMP_TAR}"
    rm -rf "${INSTALL_DIR}"
    mkdir -p "${INSTALL_DIR}"
    tar -xzf "${TMP_TAR}" --strip-components=1 -C "${INSTALL_DIR}"
    rm -f "${TMP_TAR}"
  elif command -v git >/dev/null 2>&1; then
    rm -rf "${INSTALL_DIR}"
    git clone --depth 1 "https://github.com/${REPO}.git" "${INSTALL_DIR}"
  else
    echo "[PHANTOM] Error: Neither 'curl' nor 'git' is available to download PHANTOM." >&2
    exit 1
  fi
fi

# 4. Install PHANTOM CLI into `phantom_env`
echo "[PHANTOM] Installing PHANTOM package into ${ENV_NAME}..."
if [ ! -d "${INSTALL_DIR}/.git" ] && [ -z "${SETUPTOOLS_SCM_PRETEND_VERSION:-}" ]; then
  export SETUPTOOLS_SCM_PRETEND_VERSION="1.0.0"
fi
"${ENV_PIP}" install --no-deps --force-reinstall -e "${INSTALL_DIR}"

# 5. Expose `phantom` and `snakemake` on PATH (~/.local/bin)
LOCAL_BIN="${HOME}/.local/bin"
mkdir -p "${LOCAL_BIN}"
ln -sf "${ENV_BIN}/phantom" "${LOCAL_BIN}/phantom"
ln -sf "${ENV_BIN}/snakemake" "${LOCAL_BIN}/snakemake"

PATH_LINE='export PATH="$HOME/.local/bin:$PATH"'
for rc_file in "${HOME}/.zshrc" "${HOME}/.bashrc" "${HOME}/.profile"; do
  if [ -f "${rc_file}" ] || { [ "${OS_NAME}" = "Darwin" ] && [ "${rc_file}" = "${HOME}/.zshrc" ]; } || { [ "${OS_NAME}" = "Linux" ] && [ "${rc_file}" = "${HOME}/.bashrc" ]; }; then
    if ! grep -qsF '.local/bin' "${rc_file}" 2>/dev/null; then
      printf '\n# Added by PHANTOM installer\n%s\n' "${PATH_LINE}" >> "${rc_file}" || true
    fi
  fi
done

# 6. Provision PHANTOM reference databases (pharokka, phold, phynteny)
if [ "${SKIP_DB_INSTALL}" -eq 0 ]; then
  echo "[PHANTOM] Provisioning reference databases into ${INSTALL_DIR}/workflow/databases..."
  (cd "${INSTALL_DIR}" && PATH="${ENV_BIN}:${PATH}" "${ENV_BIN}/phantom" db install --db-dir "${INSTALL_DIR}/workflow/databases")
else
  echo "[PHANTOM] Skipping database installation (--skip-db-install)."
fi

echo "[PHANTOM] Installed successfully!"
echo "[PHANTOM]   Location:  ${INSTALL_DIR}"
echo "[PHANTOM]   CLI:       ${LOCAL_BIN}/phantom"
echo "[PHANTOM]   Snakemake: ${LOCAL_BIN}/snakemake"
echo "[PHANTOM]   Databases: ${INSTALL_DIR}/workflow/databases"
