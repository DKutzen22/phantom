---
title: Installation
description: Install PHANTOM using the cross-platform installer, manual Conda/Mamba setup, or Apptainer/Singularity containers.
sidebar:
  label: Installation
  order: 1
---

PHANTOM supports Linux and macOS via **Conda/Mamba** (required for Snakemake's per-rule `--use-conda` environments) as well as containerized execution with **Apptainer/Singularity**.

:::note[Using Windows?]
`scripts/install_phantom.sh` supports **macOS** and **Linux** only. On Windows, install **WSL2 (Windows Subsystem for Linux)** with Ubuntu (`wsl --install` in PowerShell), open your Ubuntu terminal, and follow the Linux instructions below.
:::

## System Requirements & Expectations

| Resource | Requirement / Expectation | Notes |
| --- | --- | --- |
| **Disk Space** | **30–50 GB free** recommended | Holds the core reference databases (`pharokka`, `phold` including ProstT5 weights and Foldseek DB, `phynteny`), optional QC/safety databases (`CheckV`, `DefenseFinder`, `viralVerify`), and cached Conda environments. |
| **RAM (Memory)** | **8 GB minimum**, **16+ GB recommended** | `workflow/profiles/local/config.yaml` defaults to `mem_mb=8000` (8 GB) per job; `pharokka` and `phold` benefit from 16–32 GB on larger genomes. |
| **CPU & Runtime** | **4+ CPU cores**; a few minutes per phage | The very first run takes longer while Snakemake builds per-rule Conda environments and downloads CheckV/DefenseFinder/viralVerify databases. Subsequent runs reuse them. |
| **GPU** | **Optional** (NVIDIA CUDA) | Not required. With `-d auto` (default), `phold` and `phynteny` use an NVIDIA GPU if available and automatically fall back to CPU. A GPU substantially speeds up Phold's ProstT5 step. |

### Key Terms in Plain English

- **Conda / Mamba**: Software environment managers that keep PHANTOM's bioinformatics tools isolated in their own folders so they do not conflict with other programs on your computer. **Mamba** is a faster drop-in replacement for Conda.
- **Apptainer (formerly Singularity)**: A container tool commonly used on university and HPC clusters that packages all of PHANTOM's tools into a single portable file (`.sif`) without needing Conda permissions.
- **`PATH`**: The list of folders your terminal searches when you type a command like `phantom`. Adding `~/.local/bin` to your `PATH` lets you run `phantom` from any directory.

## Option 1: Automated Installer (`install_phantom.sh`)

First, download the PHANTOM repository (or fetch the installer script directly):

```bash
# Option A: Clone the repository with git
git clone https://github.com/DKutzen22/phantom.git
cd phantom
bash scripts/install_phantom.sh

# Option B: Download and run the installer script directly with curl
curl -fsSL https://raw.githubusercontent.com/DKutzen22/phantom/main/scripts/install_phantom.sh -o install_phantom.sh
bash install_phantom.sh
```

The cross-platform installer script (`scripts/install_phantom.sh`) automatically:
1. Detects macOS or Linux and locates `mamba` or `conda` (installing **Miniforge3** into `~/miniforge3` if none is found).
2. Creates the `phantom_env` Conda environment with `python>=3.9`, `pip`, `snakemake>=7.32.4`, `pydantic>=2.0.0`, `pyyaml`, `rich`, and `zstandard`.
3. Downloads PHANTOM to `~/.local/share/phantom` (unless `--skip-download` is passed) and installs it in editable mode (`pip install --no-deps --force-reinstall -e`).
4. Symlinks `phantom` and `snakemake` into `~/.local/bin` and adds `~/.local/bin` to your shell rc file (`~/.bashrc`, `~/.zshrc`, or `~/.profile`) so `phantom` is on your `PATH`.
5. Runs `phantom db install` to provision the reference databases into `<install_dir>/workflow/databases` (unless `--skip-db-install` is passed).

### Installer Flags

| Flag | Description | Default |
| --- | --- | --- |
| `--dir PATH` | Target installation directory | `${HOME}/.local/share/phantom` (or `$PHANTOM_INSTALL_DIR`) |
| `--repo OWNER/REPO` | GitHub repository to download from | `DKutzen22/phantom` |
| `--skip-download` | Skip downloading source if already present locally | Off |
| `--skip-db-install` | Skip running `phantom db install` after setup | Off |

:::tip[Installing from a Local Clone]
If you have already cloned the repository and want to install from your local checkout without re-downloading:

```bash
bash scripts/install_phantom.sh --dir /path/to/phantom --skip-download
```
:::

---

## Option 2: Manual Conda / Mamba Setup

If you prefer to manage your environment manually:

```bash
# 1. Create the controller environment
conda create -n phantom_env -c conda-forge -c bioconda \
  "python>=3.9" "snakemake>=7.32.4" "pydantic>=2.0.0" pyyaml rich zstandard
conda activate phantom_env

# 2. Install PHANTOM from the repository root
pip install -e .

# 3. Provision the core annotation databases (pharokka, phold, phynteny)
phantom db install
```

:::note[Per-Rule Conda Environments]
You do **not** need to manually install Pharokka, Phold, Phynteny, CheckV, viralVerify, BACPHLIP, DefenseFinder, or SeqKit into `phantom_env`. Snakemake automatically creates and caches isolated per-rule environments from `workflow/envs/*.yaml` using `mamba` (configured in `workflow/profiles/local/config.yaml`).
:::

---

## Option 3: Apptainer / Singularity Container

For HPC clusters or environments where Conda environment creation is restricted, build the all-in-one container image from `containers/phantom.def`:

```bash
apptainer build phantom.sif containers/phantom.def
```

The container is based on `mambaorg/micromamba:1.5.8-lunar` and bundles all core bioinformatics tools (`pharokka=1.10.1`, `mmseqs2=18.*`, `phold=1.3.0`, `phynteny_transformer=0.1.3`, `defense-finder=3.0.0`, `checkv=1.1.1`, `viralverify=1.1`, `seqkit>=2.5.0`, and `pytorch-gpu`). See [Containers & HPC](/guides/containers-and-hpc/) for usage details.

---

## Reference Database Provisioning

Core annotation databases (`pharokka`, `phold`, and `phynteny`) are distributed as a checksum-verified `.tar.zst` bundle hosted at `https://db.kutzen.org/phantom` and installed via:

```bash
# Default location: workflow/databases/v1.0.0/
phantom db install

# Custom shared directory
phantom db install --db-dir /shared/phantom_db --db-version v1.0.0
```

Additional databases for **CheckV**, **DefenseFinder**, and **viralVerify** are automatically downloaded on first run by their respective Snakemake rules (`checkv_database`, `install_defense_finder`, `viral_verify_database`). See [Databases](/reference/databases/) for full details and offline HPC setup.

---

## Verifying the Installation

Check that `phantom` is on your `PATH` and verify the installed version:

```bash
phantom --version
```

You can also run the test suite if you installed from a repository checkout with dev dependencies:

```bash
pytest tests/ -v
```
