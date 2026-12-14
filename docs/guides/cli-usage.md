---
title: CLI Usage
description: Complete reference for the phantom command-line interface, subcommands, flags, and Snakemake passthrough.
sidebar:
  label: CLI Usage
  order: 1
---

The `phantom` CLI (`UI/cli.py`, registered as the `phantom` console script in `pyproject.toml`) validates your inputs and configuration, writes `<output_dir>/run_config.json`, and invokes Snakemake.

## Main Pipeline Command

```bash
phantom [OPTIONS] [SNAKEMAKE_FLAGS...]
```

### Input & Output Flags

| Flag | Aliases | Default | Description |
| --- | --- | --- | --- |
| `-i` | `--input`, `--phage-name` | `Input/` | Single FASTA file, directory of FASTAs (`.fasta`, `.fa`, `.fna`), or space-/comma-separated isolate name(s). |
| `-o` | `--output-dir` | `Output` | Destination directory for pipeline artifacts, `run_config.json`, and logs. |
| `-c` | `--configfile` | `None` | Custom YAML or JSON config file recursively merged over `workflow/config.yaml`. |

#### How Input Discovery Works

- **Single file** (`-i path/to/phage.fasta`): Sets `input_dir` to the file's parent directory and `sample_ids` to `[phage]`.
- **Directory** (`-i Input/`): Scans for `*.fasta`, `*.fa`, and `*.fna` files, deduplicates stems, and sorts them alphabetically.
- **Isolate name(s)** (`-i MN013074,MN013075` or `-i MN013074 MN013075`): Resolves against `Input/` in the PHANTOM base directory.
- **Omitted (`-i` not passed)**: Defaults to `Input/` with `sample_ids: []`, allowing `workflow/Snakefile` to discover samples via `glob_wildcards`.

### Execution & Resource Flags

| Flag | Aliases | Choices / Type | Default | Description |
| --- | --- | --- | --- | --- |
| `-t` | `--threads`, `--cores` | `int` | `4` | CPU core limit for Snakemake (`--cores`) and per-tool thread allocations. |
| `-d` | `--device` | `auto`, `cpu`, `cuda` | `auto` | Acceleration device for deep-learning steps (`phold`, `phynteny`). |
| `-p` | `--program` | `all`, `pharokka`, `phold`, `phynteny`, `qc`, `safety`, `phold_phynteny` | `all` | Sub-workflow or rule target to execute. (`phold_phynteny` is normalized to `all` in `run_config.json` and forwarded as a Snakemake target; see note below.) |
| `-e` | `--executor` | `local`, `slurm`, `k8s` | `local` | Snakemake execution backend profile (`workflow/profiles/<executor>/config.yaml`). |
| `--profile` | — | `str` | `None` | Custom Snakemake profile path or name (overrides `-e`/`--executor`). |
| `-n` | `--dry-run` | flag | `false` | Perform a Snakemake `--dry-run` without executing jobs. |

:::note[`phold_phynteny` Target Behavior]
`PipelineConfig.target_program` in `workflow/config_schema.py` validates `["all", "pharokka", "phold", "phynteny", "qc", "safety"]`. When `-p phold_phynteny` is passed, `UI/cli.py` records `target_program: "all"` in `run_config.json` and passes `phold_phynteny` to Snakemake. Because `rule phold_phynteny` in `workflow/rules/annotation.smk` uses a `{genome}` wildcard (`<output_dir>/{genome}/phold_phynteny`), target a specific genome's directory directly via positional passthrough (e.g., `phantom -i Input/289.fasta -o Output Output/289/phold_phynteny`).
:::

### Logging, Display & Version Flags

| Flag | Aliases | Description |
| --- | --- | --- |
| `--quiet` | `--no-logo`, `--no-banner` | Suppress ASCII logo animation, non-critical logs, and pass `--quiet` to Snakemake. |
| `--verbose` | — | Accepted by the CLI parser (`UI/cli.py`), though not currently wired to Snakemake flags or stdout filtering. Full Snakemake logs are always written to `<output_dir>/logs/phantom_run/most_recent_phantom_run.log`. |
| `-v` | `--version` | Print the installed `phantom` version and exit. |

:::note[Automatic Banner Suppression]
The animated ASCII banner is automatically suppressed when `--quiet` / `--no-logo` / `--no-banner` is set, when `stdout` is not a TTY, or when `CI` or `PHAROS_RUN` environment variables are present.
:::

### Legacy Flags

For backward compatibility, the following flags are also accepted:

- `--pharokka`: Equivalent to `-p pharokka`
- `--phold`: Equivalent to `-p phold`
- `--phynteny`: Equivalent to `-p phynteny`
- `--gb-fasta`, `--gb-gbk`: **Deprecated** — GenBank retrieval is handled natively in Pharos; prints an info notice and falls back to `all`.

### Forwarding Flags to Snakemake

Any unrecognized arguments are forwarded directly to `snakemake` via `argparse.parse_known_args()`. For example:

```bash
# Unlock a locked Snakemake working directory
phantom -i Input/289.fasta -o Output --unlock

# Force re-execution of a specific rule
phantom -i Input/289.fasta -o Output -R phold

# Generate the optional Quarto HTML report (render_annotation_report)
phantom -i Input/289.fasta -o Output Output/289.html
```

---

## Database Management (`phantom db`)

PHANTOM provides a dedicated subcommand for provisioning the versioned core database bundle (`pharokka`, `phold`, `phynteny`).

```bash
phantom db install [OPTIONS]
```

| Flag | Default | Description |
| --- | --- | --- |
| `--db-dir` | `workflow/databases` (or `config.yaml`) | Target base directory for databases. |
| `--db-version` | `v1.0.0` (or `config.yaml`) | Semantic version tag for the database bundle. |
| `--db-base-url` | `https://db.kutzen.org/phantom` | Mirror base URL hosting `.tar.zst` bundles and `.sha256` checksums. |
| `-c`, `--configfile` | `None` | Optional YAML/JSON config file specifying `database` settings. |
| `-f`, `--force` | `false` | Re-download and atomically replace an existing database version. |
| `--quiet` | `false` | Suppress progress output. |

### Examples

```bash
# Install default v1.0.0 bundle into workflow/databases/v1.0.0/
phantom db install

# Install into a shared HPC directory
phantom db install --db-dir /shared/phantom_db --db-version v1.0.0

# Force re-download and replace existing databases
phantom db install --force
```

---

## Automatic Environment Discovery

If `phantom` is invoked from a bare system Python lacking `pydantic` or `snakemake`, `UI/cli.py` automatically searches common `.venv`, `miniforge3`, `miniconda3`, `mambaforge`, `anaconda3`, and `/opt/homebrew` locations for a `phantom_env` or `snakemake` environment and transparently re-executes itself (`PHANTOM_REEXEC=1`).
