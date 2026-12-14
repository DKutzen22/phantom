---
title: Quick Start
description: Run your first phage genome annotation with PHANTOM and inspect the resulting outputs and manifest.
sidebar:
  label: Quick Start
  order: 2
---

This guide walks through running PHANTOM on a sample phage genome FASTA file and inspecting the generated outputs.

## Prerequisites

- PHANTOM installed (`phantom --version` succeeds)
- Core databases provisioned (`phantom db install`)
- A phage genome in FASTA format (`.fasta`, `.fa`, or `.fna`)

:::tip[Sample Inputs Included]
After running `install_phantom.sh`, PHANTOM is installed at `~/.local/share/phantom` (unless you passed `--dir`). That directory includes example phage FASTA files in `Input/` (`Input/289.fasta`, `Input/362.fasta`, and `Input/363.fasta`). Change into that directory first to use the bundled examples:

```bash
cd ~/.local/share/phantom
```

Or pass the path to your own FASTA file from any directory (for example, `phantom -i ~/my_phage.fasta -o ~/phantom_output -t 4 -d auto`).
:::

## 1. Perform a Dry Run

Before launching compute jobs, use `-n` (`--dry-run`) to verify input discovery, configuration validation, and the Snakemake execution plan:

```bash
phantom -i Input/289.fasta -o Output -t 4 -n
```

This validates your parameters against `PipelineConfig`, writes `Output/run_config.json`, and prints the Snakemake DAG (execution plan) summary without running any tools.

## 2. Run the Full Pipeline

Remove `-n` to execute the full workflow:

```bash
phantom -i Input/289.fasta -o Output -t 4 -d auto
```

- `-i Input/289.fasta`: Path to a single FASTA file (or a directory of FASTAs, or comma-separated isolate names).
- `-o Output`: Destination directory for all sample outputs, `run_config.json`, and logs.
- `-t 4`: CPU core limit passed to Snakemake (`--cores=4`, matching the default `cores: 4` in `workflow/profiles/local/config.yaml`) and per-rule thread allocations. Increase this (e.g., `-t 8` or `-t 16`) on multi-core workstations, or lower it (e.g., `-t 2`) on smaller laptops.
- `-d auto`: Automatically uses CUDA (`--device cuda`) for Phold if `torch.cuda.is_available()` is true, otherwise falling back to CPU (`--cpu`).

:::note[First Run Environment Creation]
On the very first run, Snakemake will create per-rule Conda environments from `workflow/envs/*.yaml` and download the CheckV, DefenseFinder, and viralVerify databases if they are not already cached. Subsequent runs reuse these environments and databases.
:::

### Expected Console Output

While running, PHANTOM prints color-coded stage progress and timings:

```text
[INFO] Executing command: snakemake -s .../workflow/Snakefile --configfile .../Output/run_config.json --profile=.../workflow/profiles/local/config.yaml --cores=4
[Phantom] Starting Pharokka For 289...
[Phantom] Pharokka Complete For 289 (Completed in 0m 42s)
[Phantom] Starting Phold For 289...
[Phantom] Phold Complete For 289 (Completed in 1m 18s)
...
[Phantom] Pipeline finished successfully in 2m 35s!
```

## 3. Run a Directory of Genomes

To process all `.fasta`, `.fa`, and `.fna` files in a directory:

```bash
phantom -i Input/ -o Output -t 4
```

Or target specific isolate IDs inside `Input/`:

```bash
phantom -i MN013074,MN013075 -o Output -t 4
```

## 4. Inspect Outputs & View Reports

Once complete, each genome `<sample>` has its own directory under `<output_dir>/<sample>/`:

```text
Output/
├── run_config.json
├── logs/
│   └── phantom_run/
│       └── most_recent_phantom_run.log
└── 289/
    ├── pharos_manifest.json
    ├── events.jsonl
    ├── pharokka/
    │   ├── pharokka.gbk
    │   ├── pharokka.gff
    │   └── pharokka_cds_final_merged_output.tsv
    ├── phold/
    │   ├── phold.gbk
    │   └── phold_per_cds_predictions.tsv
    ├── phynteny/
    │   ├── phynteny.gbk
    │   └── phynteny.tsv
    └── seqkit/
        └── seqkit.tsv
```

- **Open in Pharos (Graphical UI)**: Load `Output/289/pharos_manifest.json` (or point Pharos to `Output/`) to browse annotated genes, quality metrics, and safety screening results interactively.
- **Generate & View the Quarto HTML Report**: By default, `rule all` builds `pharos_manifest.json`. To render the standalone HTML annotation summary (`render_annotation_report` in `workflow/rules/reporting.smk`), pass the target HTML path through `phantom`:

  ```bash
  phantom -i Input/289.fasta -o Output -t 4 Output/289.html
  ```

  Then open `Output/289.html` in any web browser.

Check `Output/289/pharos_manifest.json` for a consolidated JSON summary of artifact paths and genome metrics (`total_length`, `gc_content`, `total_cds`, `functional_assignments`, `defense_systems_count`).

## Next Steps

- Explore all flags and subcommands in [CLI Usage](/guides/cli-usage/).
- Customize tool parameters and profiles in [Configuration](/guides/configuration/).
- Learn what each tool produces in [Pipeline Stages](/guides/pipeline-stages/) and [Outputs & Manifest](/reference/outputs-and-manifest/).
