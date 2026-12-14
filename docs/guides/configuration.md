---
title: Configuration
description: Configure PHANTOM using workflow/config.yaml, custom --configfile overrides, Pydantic schema validation, and Snakemake profiles.
sidebar:
  label: Configuration
  order: 2
---

PHANTOM uses a layered configuration system:
1. **Baseline defaults**: `workflow/config.yaml`
2. **Custom overrides**: Optional YAML/JSON passed via `-c` / `--configfile` (recursively deep-merged over `workflow/config.yaml`)
3. **CLI flags**: `-i`, `-o`, `-t`, `-d`, `-p` override directories, threads, device, and target program
4. **Schema validation**: Validated at runtime against `PipelineConfig` (`workflow/config_schema.py`) and written to `<output_dir>/run_config.json`

## Baseline `workflow/config.yaml`

```yaml
threads:
  pharokka: 2
  phold: 2
  phynteny: 2
  defense_finder: 2
  checkv: 2
  viral_verify: 2

directories:
  input: "Input"
  output: "Output"
  logs: "workflow/logs"
  environments: "../envs"

database:
  db_dir: "workflow/databases"
  db_version: "v1.0.0"
  db_base_url: "https://db.kutzen.org/phantom"
  defense_finder: "workflow/databases/defense_finder"
  checkv: "workflow/databases/checkv/checkv-db-v1.5"
  viral_verify: "workflow/databases/viral_verify/nbc_hmms.hmm.gz"

ncbi:
  email: "your-email@example.com"
  api_key: ""
```

:::tip[Using a Custom Config File]
Create a minimal YAML file with only the keys you want to override and pass it with `-c`:

```yaml
# custom_config.yaml
database:
  db_dir: "/shared/phantom_db"
  db_version: "v1.0.0"
  checkv: "/shared/phantom_db/checkv/checkv-db-v1.5"
  defense_finder: "/shared/phantom_db/defense_finder"
  viral_verify: "/shared/phantom_db/viral_verify/nbc_hmms.hmm.gz"

settings:
  pharokka:
    gene_predictor: "prodigal-gv"
```

```bash
phantom -i Input/ -o Output -c custom_config.yaml -t 8
```
:::

---

## Pydantic Schema (`PipelineConfig`)

`workflow/config_schema.py` enforces strict types and bounds before Snakemake starts.

### Top-Level Fields

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `sample_ids` | `List[str]` | *(required)* | Sample/isolate wildcards to execute. |
| `directories` | `DirectoryConfig` | *(required)* | Input, output, logs, and environments directories. |
| `threads` | `ThreadAllocation` | all `2` | Per-tool CPU thread allocations. |
| `database` | `DatabaseConfig` | see below | Database paths and bundle version/URL. |
| `ncbi` | `NCBIConfig` | `email=""`, `api_key=""` | NCBI Entrez credentials. |
| `settings` | `BiologicalSettings` | see below | Tool-specific biological parameters. |
| `target_program` | `Literal["all", "pharokka", "phold", "phynteny", "qc", "safety"]` | `"all"` | Target sub-workflow (if `-p phold_phynteny` is passed to the CLI, `UI/cli.py` stores `"all"` here for schema validation). |
| `device` | `Literal["cpu", "cuda", "auto"]` | `"auto"` | Root device; if `"cpu"` or `"cuda"`, cascades to `settings.phold.device` and `settings.phynteny.device`. |

### `directories` (`DirectoryConfig`)

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `input_dir` | `str` | *(required)* | Directory containing FASTA inputs. |
| `output_dir` | `str` | *(required)* | Destination directory for pipeline artifacts. |
| `logs_dir` | `str` | `"logs"` | Log directory (CLI sets `<output_dir>/logs`). |
| `environments_dir` | `str` | `"envs"` | Path to `workflow/envs/`. |

:::note[`directories` Key Names: `config.yaml` vs. `run_config.json`]
`workflow/config.yaml` uses short keys (`input`, `output`, `logs`, `environments`), whereas `PipelineConfig` (`DirectoryConfig` in `workflow/config_schema.py`) and CLI-generated `run_config.json` use `input_dir`, `output_dir`, `logs_dir`, and `environments_dir`. `workflow/Snakefile` accepts both forms, preferring `*_dir` when present and falling back to the short keys.
:::

### `threads` (`ThreadAllocation`)

All fields are integers `>= 1` (default `2` in schema; overridden to `--threads` / `--cores` when launched via `phantom` CLI):
- `pharokka`, `phold`, `phynteny`, `defense_finder`, `checkv`, `viral_verify`

### `database` (`DatabaseConfig`)

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `db_dir` | `str` | `"workflow/databases"` | Root directory for versioned bundle. |
| `db_version` | `str` | `"v1.0.0"` | Automatically prefixed with `v` if omitted. |
| `db_base_url` | `str` | `"https://db.kutzen.org/phantom"` | Mirror URL for `.tar.zst` bundles. |
| `pharokka` | `Optional[str]` | `None` | Auto-resolved to `<db_dir>/<db_version>/pharokka` if `None`. |
| `phold` | `Optional[str]` | `None` | Auto-resolved to `<db_dir>/<db_version>/phold` if `None`. |
| `phynteny` | `Optional[str]` | `None` | Auto-resolved to `<db_dir>/<db_version>/phynteny` if `None`. |
| `defense_finder` | `str` | `"workflow/databases/defense_finder"` | DefenseFinder models directory. |
| `checkv` | `str` | `"workflow/databases/checkv/checkv-db-v1.5"` | CheckV database directory. |
| `viral_verify` | `str` | `"workflow/databases/viral_verify/nbc_hmms.hmm.gz"` | viralVerify HMM file path. |

### `settings` (`BiologicalSettings`)

#### `settings.pharokka` (`PharokkaSettings`)

| Field | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `gene_predictor` | `"phanotate"`, `"prodigal"`, `"prodigal-gv"`, `"pyrodigal-rv"`, `"genbank"` | `"phanotate"` | Gene-calling tool (`phanotate` is tailored for phage genomes). |
| `genetic_code` | `int` (`1`–`25`) | `11` | NCBI translation table (`11` = bacterial/archaeal/phage standard). |
| `evalue` | `float` (`> 0.0`) | `1e-5` | E-value threshold for sequence homology hits. |
| `meta_mode` | `bool` | `false` | Metagenomic mode: enable when your input FASTA contains fragmented or mixed viral contigs from a metagenome rather than a single complete isolate genome. |
| `split` | `bool` | `false` | Split multi-contig inputs for separate per-contig processing. |
| `terminase_strand` | `"pos"`, `"neg"`, `"none"` | `"pos"` | Which DNA strand (`pos`, `neg`, or `none`) `dnaapler`/Pharokka uses when rotating a circular phage genome to start at the large terminase subunit (*terL*). |

#### `settings.phold` (`PholdSettings`)

| Field | Type / Choices | Default |
| --- | --- | --- |
| `evalue` | `float` (`> 0.0`) | `1e-3` |
| `bitscore` | `float` (`>= 0.0`) | `50.0` |
| `sensitivity` | `float` (`> 0.0`, `<= 1.0`) | `0.6` |
| `device` | `"cpu"`, `"cuda"`, `"auto"` | `"auto"` |

#### `settings.phynteny` (`PhyntenySettings`)

| Field | Type / Choices | Default |
| --- | --- | --- |
| `confidence_threshold` | `float` (`0.0`–`1.0`) | `0.5` |
| `device` | `"cpu"`, `"cuda"`, `"auto"` | `"auto"` |

#### `settings.safety` & `settings.qc`

- `settings.safety`: `bacphlip: true`, `defense_finder: true`
- `settings.qc`: `checkv: true`, `viral_verify: true`, `seqkit: true`

---

## Execution Profiles

PHANTOM ships with Snakemake profiles under `workflow/profiles/`:

| Executor (`-e`) | Profile File | Key Settings |
| --- | --- | --- |
| `local` | `workflow/profiles/local/config.yaml` | `executor: local`, `use-conda: true`, `conda-frontend: mamba`, `cores: 4`, `keep-going: true`, `rerun-incomplete: true`, `restart-times: 1`, `mem_mb=8000`, `tmpdir="/tmp"` |
| `slurm` | `workflow/profiles/slurm/config.yaml` | `executor: slurm`, `jobs: 50`, `use-conda: true`, `conda-frontend: mamba`, `retries: 3`, `slurm_partition: "standard"`, `mem_mb: 8000`, `runtime: 120` |
| `slurm` (v8+) | `workflow/profiles/slurm/config.v8+.yaml` | `executor: slurm`, `jobs: 64`, `latency-wait: 60`, `apptainer-args`, per-rule GPU/memory scaling (`phold`, `phynteny` on `gpu` partition) |
| `k8s` | `workflow/profiles/k8s/config.yaml` | `executor: kubernetes`, `jobs: 20`, `container-image: "snakemake/snakemake:latest"`, `k8s-namespace: "phantom-jobs"`, `mem_mb: 8000` |

To use the Snakemake 8+ SLURM profile explicitly:

```bash
phantom -i Input/ -o Output --profile workflow/profiles/slurm/config.v8+.yaml
```
