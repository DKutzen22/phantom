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
The repository includes example phage FASTA files in `Input/` (for example, `Input/289.fasta`, `Input/362.fasta`, and `Input/363.fasta`).
:::

## 1. Perform a Dry Run

Before launching compute jobs, use `-n` (`--dry-run`) to verify input discovery, configuration validation, and the Snakemake execution plan:

```bash
phantom -i Input/289.fasta -o Output -t 8 -n
```

This validates your parameters against `PipelineConfig`, writes `Output/run_config.json`, and prints the Snakemake DAG summary without running any tools.

## 2. Run the Full Pipeline

Remove `-n` to execute the full workflow:

```bash
phantom -i Input/289.fasta -o Output -t 8 -d auto
```

- `-i Input/289.fasta`: Path to a single FASTA file (or a directory of FASTAs, or comma-separated isolate names).
- `-o Output`: Destination directory for all sample outputs, `run_config.json`, and logs.
- `-t 8`: CPU core limit passed to Snakemake (`--cores=8`) and per-rule thread allocations.
- `-d auto`: Automatically uses CUDA (`--device cuda`) for Phold if `torch.cuda.is_available()` is true, otherwise falling back to CPU (`--cpu`).

:::note[First Run Environment Creation]
On the very first run, Snakemake will create per-rule Conda environments from `workflow/envs/*.yaml` and download the CheckV, DefenseFinder, and viralVerify databases if they are not already cached. Subsequent runs reuse these environments and databases.
:::

## 3. Run a Directory of Genomes

To process all `.fasta`, `.fa`, and `.fna` files in a directory:

```bash
phantom -i Input/ -o Output -t 8
```

Or target specific isolate IDs inside `Input/`:

```bash
phantom -i MN013074,MN013075 -o Output -t 8
```

## 4. Inspect Outputs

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

Check `Output/289/pharos_manifest.json` for a consolidated JSON summary of artifact paths and genome metrics (`total_length`, `gc_content`, `total_cds`, `functional_assignments`, `defense_systems_count`).

## Next Steps

- Explore all flags and subcommands in [CLI Usage](/guides/cli-usage/).
- Customize tool parameters and profiles in [Configuration](/guides/configuration/).
- Learn what each tool produces in [Pipeline Stages](/guides/pipeline-stages/) and [Outputs & Manifest](/reference/outputs-and-manifest/).
