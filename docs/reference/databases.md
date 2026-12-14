---
title: Databases
description: Reference for PHANTOM's versioned R2 database bundle, Snakemake-managed databases, and offline HPC provisioning.
sidebar:
  label: Databases
  order: 2
---

PHANTOM splits reference databases into two categories:
1. **Core Annotation Bundle** (`pharokka`, `phold`, `phynteny`): Provisioned via `phantom db install` as a checksum-verified `.tar.zst` archive.
2. **QC & Safety Databases** (`checkv`, `defense_finder`, `viral_verify`): Automatically downloaded on first run by dedicated Snakemake rules.

## Core Annotation Bundle (`phantom db install`)

Managed by `workflow/scripts/db_installer.py`, the core bundle is hosted on Cloudflare R2 (`https://db.kutzen.org/phantom`) and installed into `<db_dir>/<db_version>/` (default: `<phantom_install_dir>/workflow/databases/v1.0.0/`, i.e. `~/.local/share/phantom/workflow/databases/v1.0.0/` for standalone installs or `~/.local/share/pharos/phantom/workflow/databases/v1.0.0/` when installed from Pharos).

### Bundle Layout

```text
<db_dir>/
└── v1.0.0/
    ├── pharokka/    # Pharokka PHROG/VFDB/CARD/INPHARED databases
    ├── phold/       # Phold Foldseek DB + pre-cached ProstT5 weights
    └── phynteny/    # Phynteny transformer models
```

### How Atomic Provisioning Works

1. **URL Resolution**: Builds `<db_base_url>/v<major>/phantom-db-<db_version>.tar.zst` and `.sha256` (e.g., `https://db.kutzen.org/phantom/v1/phantom-db-v1.0.0.tar.zst`).
2. **Resumable Staging**: Downloads the `.sha256` and `.tar.zst` into a temporary `.staging_<version>_<pid>` directory using HTTP `Range` resume support (up to 3 retries).
3. **Checksum Verification**: Verifies the archive against its SHA-256 digest before extraction.
4. **Extraction & Validation**: Extracts safely (preventing path traversal) using Python `zstandard` or system `zstd`/`tar`, strips any single top-level wrapper directory, and verifies that `pharokka/`, `phold/`, and `phynteny/` exist and are non-empty.
5. **Atomic Swap**: Moves the validated directory into `<db_dir>/<db_version>/` using `os.replace`, backing up any existing version to `.backup_<version>_<pid>` with automatic rollback on failure.

### CLI Options

```bash
# Default installation
phantom db install

# Custom shared directory and version
phantom db install --db-dir /shared/phantom_db --db-version v1.0.0

# Force re-download and atomic replacement
phantom db install --force
```

---

## Snakemake-Managed Databases (`checkv`, `defense_finder`, `viral_verify`)

These databases are configured under `database:` in `workflow/config.yaml` and provisioned by Snakemake when their respective rules run:

| Tool | Config Key | Default Path | Provisioning Rule |
| --- | --- | --- | --- |
| **CheckV** | `database.checkv` | `workflow/databases/checkv/checkv-db-v1.5` | `checkv_database` (`checkv download_database`) |
| **DefenseFinder** | `database.defense_finder` | `workflow/databases/defense_finder` | `install_defense_finder` (`defense-finder update --models-dir`) |
| **viralVerify** | `database.viral_verify` | `workflow/databases/viral_verify/nbc_hmms.hmm.gz` | `viral_verify_database` (`wget` from Figshare `17904323`) |

---

## Offline / Shared Filesystem Setup

To share a single database installation across users or compute nodes without internet access:

1. Provision the core bundle on a node with internet access:
   ```bash
   phantom db install --db-dir /shared/phantom_db --db-version v1.0.0
   ```
2. Optionally pre-populate CheckV, DefenseFinder, and viralVerify databases into `/shared/phantom_db/`:
   ```bash
   snakemake -s workflow/Snakefile --use-conda --cores 1 \
     --configfile custom_db_config.yaml \
     checkv_database install_defense_finder viral_verify_database
   ```
3. Point `database` paths in your custom `--configfile` to `/shared/phantom_db`:
   ```yaml
   database:
     db_dir: "/shared/phantom_db"
     db_version: "v1.0.0"
     checkv: "/shared/phantom_db/checkv/checkv-db-v1.5"
     defense_finder: "/shared/phantom_db/defense_finder"
     viral_verify: "/shared/phantom_db/viral_verify/nbc_hmms.hmm.gz"
   ```

:::note[Offline ProstT5 Execution]
`workflow/rules/annotation.smk` runs `phold` with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` so `transformers` loads the pre-cached ProstT5 weights from `phold/` without contacting HuggingFace Hub.
:::
