#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then
  echo "[PHANTOM] Error: Please run this installer with bash (not sh)." >&2
  exit 1
fi
set -euo pipefail

# PHANTOM Cross-Platform Installer (macOS & Linux)
# Installs Miniforge/Conda (if missing), creates the `phantom_env` environment
# with Snakemake + Python dependencies, installs PHANTOM, and exposes `phantom`
# and `snakemake` on PATH (~/.local/bin).
#
# Usage:
#   bash scripts/install_phantom.sh [--dir PATH] [--conda-dir PATH] [--db-dir PATH] [--repo OWNER/REPO] [--skip-download] [--skip-db-install] [--update]

if [ -z "${HOME:-}" ]; then
  echo "[PHANTOM] Error: HOME environment variable is not set." >&2
  exit 1
fi

REPO="DKutzen22/phantom"
INSTALL_DIR="${PHANTOM_INSTALL_DIR:-${HOME}/.local/share/phantom}"
CONDA_INSTALL_DIR="${PHANTOM_CONDA_DIR:-${HOME}/miniforge3}"
DB_DIR="${PHANTOM_DB_DIR:-}"
SKIP_DOWNLOAD=0
SKIP_DB_INSTALL=0
UPDATE_EXISTING=0

while [ $# -gt 0 ]; do
  case "$1" in
    --dir)
      [ $# -ge 2 ] || { echo "[PHANTOM] Error: --dir requires a path." >&2; exit 2; }
      INSTALL_DIR="$2"; shift 2 ;;
    --conda-dir)
      [ $# -ge 2 ] || { echo "[PHANTOM] Error: --conda-dir requires a path." >&2; exit 2; }
      CONDA_INSTALL_DIR="$2"; shift 2 ;;
    --db-dir)
      [ $# -ge 2 ] || { echo "[PHANTOM] Error: --db-dir requires a path." >&2; exit 2; }
      DB_DIR="$2"; shift 2 ;;
    --repo)
      [ $# -ge 2 ] || { echo "[PHANTOM] Error: --repo requires OWNER/REPO." >&2; exit 2; }
      REPO="$2"; shift 2 ;;
    --skip-download) SKIP_DOWNLOAD=1; shift ;;
    --skip-db-install) SKIP_DB_INSTALL=1; shift ;;
    --update|--force) UPDATE_EXISTING=1; shift ;;
    -h|--help)
      echo "Usage: bash scripts/install_phantom.sh [--dir PATH] [--conda-dir PATH] [--db-dir PATH] [--repo OWNER/REPO] [--skip-download] [--skip-db-install] [--update]"
      exit 0 ;;
    -*)
      echo "[PHANTOM] Error: Unknown option '$1'. Use --help for usage." >&2
      exit 2 ;;
    *)
      shift ;;
  esac
done

OS_NAME="$(uname -s)"
ARCH_NAME="$(uname -m)"
echo "[PHANTOM] Detected ${OS_NAME} (${ARCH_NAME})"

if [ "${OS_NAME}" != "Darwin" ] && [ "${OS_NAME}" != "Linux" ]; then
  echo "[PHANTOM] Error: This installer supports macOS and Linux (detected: ${OS_NAME})." >&2
  exit 1
fi

for req_cmd in curl tar; do
  if ! command -v "${req_cmd}" >/dev/null 2>&1; then
    echo "[PHANTOM] Error: Required tool '${req_cmd}' not found." >&2
    exit 1
  fi
done

if [ "${OS_NAME}" = "Linux" ] && grep -qi microsoft /proc/version 2>/dev/null; then
  case "${INSTALL_DIR}" in
    /mnt/[a-z]/*)
      echo "[PHANTOM] Warning: Installing onto Windows mount (${INSTALL_DIR}) under WSL2 is slow and may cause symlink/lock errors. Prefer a Linux path like ~/.local/share/phantom." >&2
      ;;
  esac
fi

if [ "${OS_NAME}" = "Darwin" ]; then
  IS_ARM64="$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)"
  if [ "${IS_ARM64}" = "1" ]; then
    if ! /usr/bin/pgrep -q oahd 2>/dev/null && ! arch -x86_64 /usr/bin/true 2>/dev/null; then
      echo "[PHANTOM] Note: Apple Silicon detected without Rosetta 2. Some Bioconda tools may require Rosetta 2 (softwareupdate --install-rosetta) and CONDA_SUBDIR=osx-64."
    fi
  fi
fi

# 1. Locate or install Conda / Mamba (required for Snakemake per-rule conda envs)
find_conda_bin() {
  local c
  for c in \
    "${CONDA_EXE:-}" \
    "$(type -P mamba 2>/dev/null || true)" \
    "$(type -P conda 2>/dev/null || true)" \
    "${CONDA_INSTALL_DIR}/bin/mamba" \
    "${CONDA_INSTALL_DIR}/bin/conda" \
    "${HOME}/miniforge3/bin/mamba" \
    "${HOME}/miniforge3/bin/conda" \
    "${HOME}/opt/miniforge3/bin/conda" \
    "${HOME}/mambaforge/bin/mamba" \
    "${HOME}/mambaforge/bin/conda" \
    "${HOME}/miniconda3/bin/conda" \
    "${HOME}/anaconda3/bin/conda" \
    "/opt/miniforge3/bin/conda" \
    "/opt/miniconda3/bin/conda" \
    "/opt/anaconda3/bin/conda" \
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
  echo "[PHANTOM] Conda/Mamba not found. Installing Miniforge3 to ${CONDA_INSTALL_DIR}..."
  MF_ARCH="${ARCH_NAME}"
  if [ "${OS_NAME}" = "Linux" ] && [ "${MF_ARCH}" = "arm64" ]; then
    MF_ARCH="aarch64"
  elif [ "${OS_NAME}" = "Darwin" ] && [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = "1" ]; then
    MF_ARCH="arm64"
  fi
  MF_URL="https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-${OS_NAME}-${MF_ARCH}.sh"
  MF_SH="$(mktemp "${TMPDIR:-/tmp}/miniforge3.XXXXXX.sh")"
  curl -fsSL "${MF_URL}" -o "${MF_SH}"
  bash "${MF_SH}" -b -u -p "${CONDA_INSTALL_DIR}"
  rm -f "${MF_SH}"
  CONDA_BIN="${CONDA_INSTALL_DIR}/bin/conda"
fi

CONDA_BASE=""
if [ -x "$(dirname "${CONDA_BIN}")/conda" ]; then
  CONDA_BASE="$("$(dirname "${CONDA_BIN}")/conda" info --base 2>/dev/null || true)"
fi
if [ -z "${CONDA_BASE}" ]; then
  CONDA_BASE="$("${CONDA_BIN}" info --base 2>/dev/null | awk -F' : ' '/base environment/{print $2}' || true)"
fi
if [ -z "${CONDA_BASE}" ]; then
  CONDA_BASE="$(cd "$(dirname "${CONDA_BIN}")/.." && pwd)"
fi
echo "[PHANTOM] Using Conda/Mamba: ${CONDA_BIN} (base: ${CONDA_BASE})"

# 2. Create or verify the `phantom_env` environment
ENV_NAME="phantom_env"
ENV_DIR="$("${CONDA_BIN}" env list --json 2>/dev/null | python3 -c "import json,sys; d=json.load(sys.stdin); print(next((e for e in d.get('envs',[]) if e.endswith('/${ENV_NAME}')), ''))" 2>/dev/null || true)"
if [ -z "${ENV_DIR}" ]; then
  if [ -w "${CONDA_BASE}" ]; then
    ENV_DIR="${CONDA_BASE}/envs/${ENV_NAME}"
  else
    ENV_DIR="${HOME}/.conda/envs/${ENV_NAME}"
  fi
fi

if [ ! -x "${ENV_DIR}/bin/snakemake" ] || [ ! -x "${ENV_DIR}/bin/python" ] || [ ! -x "${ENV_DIR}/bin/pip" ]; then
  echo "[PHANTOM] Creating '${ENV_NAME}' environment at ${ENV_DIR}..."
  SOLVER_ARGS=()
  if [[ "$(basename "${CONDA_BIN}")" == "conda" ]] && "${CONDA_BIN}" create --help 2>&1 | grep -q -- "--solver"; then
    SOLVER_ARGS+=(--solver=libmamba)
  fi
  "${CONDA_BIN}" create -y --override-channels -p "${ENV_DIR}" \
    -c conda-forge -c bioconda ${SOLVER_ARGS[@]+"${SOLVER_ARGS[@]}"} \
    "python>=3.10,<3.13" "pip" "setuptools>=61.0" "setuptools-scm>=8.0" \
    "snakemake>=8,<10" "mamba" "pydantic>=2.0.0" "pyyaml" "rich" "zstandard"
fi

ENV_PY="${ENV_DIR}/bin/python"
ENV_PIP="${ENV_DIR}/bin/pip"

# 3. Download PHANTOM if not already present (or if --update was passed)
if [ "${SKIP_DOWNLOAD}" -eq 0 ] && { [ ! -f "${INSTALL_DIR}/workflow/Snakefile" ] || [ "${UPDATE_EXISTING}" -eq 1 ]; }; then
  echo "[PHANTOM] Downloading PHANTOM from GitHub (${REPO})..."
  STAGE_DIR="$(mktemp -d "${TMPDIR:-/tmp}/phantom_src.XXXXXX")"
  LATEST_URL="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/${REPO}/releases/latest" 2>/dev/null || true)"
  TAG=""
  case "${LATEST_URL}" in
    */releases/tag/*) TAG="${LATEST_URL##*/}" ;;
  esac
  if [ -n "${TAG}" ]; then
    TAR_URL="https://github.com/${REPO}/archive/refs/tags/${TAG}.tar.gz"
    echo "[PHANTOM] Fetching release ${TAG}..."
  else
    TAR_URL="https://github.com/${REPO}/archive/refs/heads/main.tar.gz"
    echo "[PHANTOM] Note: No release tag resolved; fetching main branch..."
  fi
  curl -fsSL "${TAR_URL}" | tar -xz --strip-components=1 -C "${STAGE_DIR}"
  mkdir -p "${INSTALL_DIR}"
  if [ -d "${INSTALL_DIR}/workflow/databases" ]; then
    cp -a "${STAGE_DIR}/." "${INSTALL_DIR}/"
  else
    rm -rf "${INSTALL_DIR}"
    mv "${STAGE_DIR}" "${INSTALL_DIR}"
  fi
  rm -rf "${STAGE_DIR}"
fi

if [ ! -f "${INSTALL_DIR}/workflow/Snakefile" ]; then
  echo "[PHANTOM] Error: PHANTOM files not found in ${INSTALL_DIR}." >&2
  exit 1
fi

# 4. Install PHANTOM into `phantom_env` (offline-safe editable install)
echo "[PHANTOM] Installing PHANTOM package into ${ENV_NAME}..."
if [ ! -d "${INSTALL_DIR}/.git" ]; then
  export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PHANTOM_PIPELINE="${TAG:-}"
  SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PHANTOM_PIPELINE="${SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PHANTOM_PIPELINE#v}"
  [ -n "${SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PHANTOM_PIPELINE}" ] || export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PHANTOM_PIPELINE="0.2.0"
fi
"${ENV_PIP}" install --no-deps --no-build-isolation --force-reinstall -e "${INSTALL_DIR}"

# 5. Expose `phantom` and `snakemake` on ~/.local/bin and PATH
LOCAL_BIN="${HOME}/.local/bin"
mkdir -p "${LOCAL_BIN}"
ln -sf "${ENV_DIR}/bin/phantom" "${LOCAL_BIN}/phantom"
ln -sf "${ENV_DIR}/bin/snakemake" "${LOCAL_BIN}/snakemake"

for rc in "${HOME}/.zshrc" "${HOME}/.bashrc" "${HOME}/.bash_profile" "${HOME}/.profile"; do
  [ "${OS_NAME}" != "Darwin" ] && [ "${rc}" = "${HOME}/.bash_profile" ] && continue
  if [ -f "${rc}" ] && ! grep -qsE '^[[:space:]]*export[[:space:]]+PATH=.*\.local/bin' "${rc}"; then
    printf '\nexport PATH="%s:$PATH"\n' "${LOCAL_BIN}" >> "${rc}"
  fi
done
if command -v fish >/dev/null 2>&1; then
  mkdir -p "${HOME}/.config/fish/conf.d"
  printf 'fish_add_path "%s"\n' "${LOCAL_BIN}" > "${HOME}/.config/fish/conf.d/phantom.fish"
fi

echo "[PHANTOM] Installed PHANTOM to ${INSTALL_DIR}"
echo "[PHANTOM] Linked executables in ${LOCAL_BIN}/phantom and ${LOCAL_BIN}/snakemake"

# 6. Provision reference databases (Pharokka, Phold, Phynteny)
TARGET_DB_DIR="${DB_DIR:-${INSTALL_DIR}/workflow/databases}"
if [ "${SKIP_DB_INSTALL}" -eq 0 ]; then
  AVAIL_KB="$(df -Pk "${INSTALL_DIR}" | awk 'NR==2{print $4}' || echo 0)"
  if [ "${AVAIL_KB}" -gt 0 ] && [ "${AVAIL_KB}" -lt 20971520 ]; then
    echo "[PHANTOM] Warning: Less than 20 GB free at ${INSTALL_DIR}; database download/extraction may fail." >&2
  fi
  echo "[PHANTOM] Installing PHANTOM reference databases into ${TARGET_DB_DIR}..."
  if ! "${ENV_PY}" -m UI.cli db install --db-dir "${TARGET_DB_DIR}"; then
    echo "[PHANTOM] Warning: Database installation failed. PHANTOM itself is installed; re-run later with:" >&2
    echo "  phantom db install --db-dir \"${TARGET_DB_DIR}\"" >&2
  fi
else
  echo "[PHANTOM] Skipping database download (--skip-db-install). Run 'phantom db install' before running pipelines."
fi

case ":${PATH}:" in
  *":${LOCAL_BIN}:"*) ;;
  *) echo "[PHANTOM] Run 'export PATH=\"${LOCAL_BIN}:\$PATH\"' or restart your shell to use 'phantom'." ;;
esac
