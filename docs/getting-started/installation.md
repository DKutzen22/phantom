---
title: Installation
description: Install PHANTOM using the cross-platform installer, manual Conda/Mamba setup, or Apptainer/Singularity containers.
sidebar:
  label: Installation
  order: 1
---

PHANTOM supports Linux and macOS via Conda/Mamba (required for Snakemake's per-rule `--use-conda` environments) as well as containerized execution with Apptainer/Singularity.

## Option 1: Automated Installer (`install_phantom.sh`)

The repository includes a cross-platform installer script at `scripts/install_phantom.sh` that:
1. Detects macOS or Linux and locates `mamba` or `conda` (installing **Miniforge3** into `~/miniforge3` if none is found).
2. Creates the `phantom_env` Conda environment with `python>=3.9`, `pip`, `snakemake>=7.32.4`, `pydantic>=2.0.0`, `pyyaml`, `rich`, and `zstandard`.
3. Downloads PHANTOM (unless `--skip-download` is passed) and installs it in editable mode (`pip install --no-deps --force-reinstall -e`).
4. Symlinks `phantom` and `snakemake` into `~/.local/bin` and adds `~/.local/bin` to your shell rc file (`~/.bashrc`, `~/.zshrc`, or `~/.profile`).
5. Runs `phantom db install` to provision the reference databases into `<install_dir>/workflow/databases` (unless `--skip-db-install` is passed).

```bash
# Default installation (installs to ~/.local/share/phantom and downloads databases)
bash scripts/install_phantom.sh
```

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
