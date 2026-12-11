# PHANTOM

**Phage Annotation, Homology, and Targeted Organization Matrix** — a Snakemake workflow for structural/functional phage genome annotation, quality control, and phage therapy safety screening.

[![Workflow Health](https://github.com/DKutzen22/phantom/actions/workflows/snakemake-ci.yml/badge.svg)](https://github.com/DKutzen22/phantom/actions/workflows/snakemake-ci.yml)

---

## Pipeline Overview

![PHANTOM Pipeline Subway Map](docs/phantom_subway.svg)

*Generated with [slitherFlow](https://github.com/mikemartinez99/slitherFlow) from [`docs/phantom_subway.yaml`](docs/phantom_subway.yaml).*

The workflow entrypoint ([`workflow/Snakefile`](workflow/Snakefile)) discovers FASTA inputs (`.fasta` / `.fa`), enforces strict sample wildcard constraints, and orchestrates modular rule files under `workflow/rules/`:

| Stage | Rule File | Rules & Capabilities |
| --- | --- | --- |
| **Annotation** | [`workflow/rules/annotation.smk`](workflow/rules/annotation.smk) | `pharokka` (gene calling, tRNA/CRISPR/VFDB/CARD, `--dnaapler` reorientation), `phold` (ProstT5 3Di structural homology with GPU/CPU auto-detection), `phynteny` (transformer synteny annotation), optional `genemarks` (GeneMarkS-2 / GeneMarkS) |
| **Quality Control** | [`workflow/rules/qc.smk`](workflow/rules/qc.smk) | `seqkit` (sequence stats), `checkv` (completeness & contamination), `viral_verify` (viral contig classification) |
| **Safety Screening** | [`workflow/rules/safety.smk`](workflow/rules/safety.smk) | `bacphlip` (virulent vs. temperate lifestyle prediction), `defense_finder` (anti-phage defense system detection) |
| **Bundling** | [`workflow/rules/bundle.smk`](workflow/rules/bundle.smk) | `pharos_bundle` aggregates outputs via `generate_manifest.py` into `pharos_manifest.json` and emits completion events via `emit_event.py` |
| **Reporting** | [`workflow/rules/reporting.smk`](workflow/rules/reporting.smk) | `render_annotation_report` renders [`workflow/reports/phage_annotation.qmd`](workflow/reports/phage_annotation.qmd) to HTML with Quarto |

By default, `rule all` builds `<output_dir>/<genome>/pharos_manifest.json` for every discovered sample (plus `<output_dir>/<genome>/genemarks/genemarks.gff` when `settings.genemarks.enabled` is `true`).

### Phold GPU / CPU Auto-Detection

In [`workflow/rules/annotation.smk`](workflow/rules/annotation.smk), `get_phold_device_flag` resolves the device flag passed to `phold run`:
- `"cuda"` → `--device cuda`
- `"cpu"` → `--cpu`
- `"auto"` (default) → probes `torch.cuda.is_available()` and selects `--device cuda` when a CUDA GPU is available, otherwise falling back to `--cpu`.

---

## Setup & Installation

PHANTOM uses Conda/Mamba for per-rule tool environments and a Python CLI wrapper (`phantom-pipeline` in [`pyproject.toml`](pyproject.toml)).

```bash
# Create an environment with Snakemake and Python dependencies
conda create -n phantom_env -c conda-forge -c bioconda python>=3.9 snakemake>=7.32.4 pydantic>=2.0.0 pyyaml rich
conda activate phantom_env

# Install the PHANTOM CLI wrapper in editable mode from the phantom/ directory
pip install -e .

# Provision the versioned reference database bundle (pharokka, phold, phynteny)
phantom db install
```

### Reference Databases (`phantom db install`)

PHANTOM uses a pre-built, checksum-verified `.tar.zst` database bundle hosted on Cloudflare R2 (`https://db.kutzen.org/phantom`) containing `pharokka/`, `phold/` (with pre-cached ProstT5 weights and padded Foldseek DB), `phynteny/`, and `manifest.json`:

```bash
# Default install into workflow/databases/v1.0.0/
phantom db install

# Custom database directory or version
phantom db install --db-dir /shared/phantom_db --db-version v1.0.0
```

Provisioning is decoupled from Snakemake compute rules: downloads are staged into a temporary `.staging_<version>_<pid>` directory, verified against `.sha256` before extraction, validated, and atomically swapped into `<db_dir>/<db_version>/`.

---

## CLI Usage (`phantom` / `UI.cli`)

The CLI entrypoint ([`UI/cli.py`](UI/cli.py)) validates configuration, generates `<output_dir>/run_config.json`, and invokes Snakemake. Any unrecognized flags are forwarded directly to Snakemake.

```bash
# Run the full pipeline on a single FASTA file
phantom -i path/to/phage.fasta -o Output -t 8

# Run on a directory of FASTA files (.fasta, .fa, .fna)
phantom -i Input/ -o Output -t 8 -d auto

# Run on specific isolate IDs in Input/
phantom -i MN013074,MN013075 -o Output

# Run a specific sub-workflow target with a custom config
phantom -i phage.fasta -p phold -c custom_config.yaml --quiet
```

### Key CLI Flags

| Flag | Description |
| --- | --- |
| `-i`, `--input`, `--phage-name` | Single FASTA file, directory of FASTAs, or isolate name(s) |
| `-o`, `--output-dir` | Destination directory for pipeline artifacts (default: `Output`) |
| `-c`, `--configfile` | Custom YAML/JSON config overriding [`workflow/config.yaml`](workflow/config.yaml) |
| `-t`, `--threads`, `--cores` | CPU core limit for Snakemake execution (default: `4`) |
| `-d`, `--device` | Acceleration device: `auto`, `cpu`, or `cuda` (default: `auto`) |
| `-p`, `--program` | Sub-workflow target: `all`, `pharokka`, `phold`, `phynteny`, `qc`, `safety`, `phold_phynteny` |
| `-e`, `--executor` | Snakemake execution backend: `local`, `slurm`, or `k8s` (default: `local`) |
| `--profile` | Custom Snakemake cluster profile path or name |
| `-n`, `--dry-run` | Perform a Snakemake dry run without executing jobs |
| `--quiet`, `--no-logo`, `--no-banner` | Suppress ASCII logo animation and non-critical banner logs |
| `--verbose` | Emit full debug traces and unbuffered Snakemake outputs |
| `-v`, `--version` | Show installed PHANTOM version |

Legacy target flags (`--pharokka`, `--phold`, `--phynteny`) are also supported. (`--gb-fasta` and `--gb-gbk` are deprecated.)

---

## Configuration

- **Baseline Config ([`workflow/config.yaml`](workflow/config.yaml))**: Defines default `threads`, `settings` (including `genemarks`), `directories`, `database` paths, and `ncbi` settings.
- **Schema Validation ([`workflow/config_schema.py`](workflow/config_schema.py))**: `PipelineConfig` (Pydantic v2) validates sample IDs, directories, thread counts, database paths, biological settings, and cascades root `device` (`cpu`/`cuda`) to `phold` and `phynteny`. The CLI writes the validated config to `<output_dir>/run_config.json`.

### Optional GeneMarkS / GeneMarkS-2

GeneMarkS requires an external licensed `gms2.pl` (GeneMarkS-2) or `gmsn.pl` (GeneMarkS) binary on `PATH` and is disabled by default in [`workflow/config.yaml`](workflow/config.yaml):

```yaml
settings:
  genemarks:
    enabled: false
    mode: "gms2"  # "gms2" or "gmsn"
```

If `settings.genemarks.enabled` is `false`, or if neither `gms2.pl` nor `gmsn.pl` is found on `PATH`, the `genemarks` rule gracefully skips execution and writes a minimal `##gff-version 3` stub to `<output_dir>/<genome>/genemarks/genemarks.gff`.

---

## Outputs

For each sample `<genome>`, outputs are written under `<output_dir>/<genome>/`:

- `pharos_manifest.json` — Versioned (`1.0`) JSON bundle listing discovered artifact paths and summary metrics (`total_length`, `gc_content`, `total_cds`, `functional_assignments`, `defense_systems_count`).
- `events.jsonl` — Append-only JSON-lines telemetry emitted by [`workflow/scripts/emit_event.py`](workflow/scripts/emit_event.py) with timestamps, rule names, statuses (`start`/`complete`), and progress fractions.
- `pharokka/` — Pharokka outputs including `pharokka.gbk`, `pharokka.gff`, `pharokka_cds_final_merged_output.tsv`, `top_hits_card.tsv`, `top_hits_vfdb.tsv`, and `terL.faa`.
- `phold/` — Phold outputs including `phold.gbk`, `phold_per_cds_predictions.tsv`, `phold_all_cds_functions.tsv`, `phold_3di.fasta`, and `phold_aa.fasta`.
- `phynteny/` — Phynteny outputs (`phynteny.gbk`, `phynteny.tsv`, `phynteny.fasta`).
- `seqkit/seqkit.tsv` — Sequence length and GC% summary.
- `checkv/` — CheckV completeness, contamination, and quality tables (`completeness.tsv`, `contamination.tsv`, `quality.tsv`, `complete_genomes.tsv`, `provirus.fna`, `virus.fna`).
- `viral_verify/`, `bacphlip/`, `defense_finder/` — Viral classification, lifestyle prediction, and defense system outputs.
- `genemarks/genemarks.gff` — GeneMarkS GFF3 predictions (when enabled).

---

## Container & Cluster Execution

### Apptainer / Singularity ([`containers/phantom.def`](containers/phantom.def))

[`containers/phantom.def`](containers/phantom.def) builds an all-in-one container from `mambaorg/micromamba:1.5.8-lunar` with `snakemake>=7.32.4`, `pharokka=1.10.1`, `phold=1.3.0`, `phynteny_transformer=0.1.3`, `defense-finder=1.2.0`, `checkv=1.5.0`, `viralverify=1.1`, `seqkit>=2.5.0`, `pydantic>=2.0.0`, and `pytorch-gpu`:

```bash
apptainer build phantom.sif containers/phantom.def
apptainer run --nv --bind workflow/databases:/databases:ro phantom.sif -i Input/phage.fasta -o Output -t 8
```

### Offline HPC & SLURM Cluster Execution ([`workflow/profiles/slurm/config.v8+.yaml`](workflow/profiles/slurm/config.v8+.yaml))

Because `pharokka`, `phold`, and `phynteny` consume pre-provisioned databases from `<db_dir>/<db_version>/` with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` set for `phold`, compute nodes never require internet access:

1. Run `phantom db install --db-dir /shared/phantom_db` once on a login/data-transfer node.
2. Point `database.db_dir` in a custom config file to `/shared/phantom_db` (or bind-mount it read-only in Apptainer/Singularity via `--bind /shared/phantom_db:/shared/phantom_db:ro`).
3. Submit jobs to SLURM (`-e slurm` or `--profile workflow/profiles/slurm/config.v8+.yaml`):

```bash
phantom -i Input/ -o Output -c custom_config.yaml --profile workflow/profiles/slurm/config.v8+.yaml
```

---

## Running Tests

Run the unit and integration test suite with `pytest`:

```bash
pytest phantom/tests/ -v
```
