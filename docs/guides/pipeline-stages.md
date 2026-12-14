---
title: Pipeline Stages
description: Detailed breakdown of every Snakemake rule and bioinformatics tool in PHANTOM's annotation, QC, safety, bundling, and reporting stages.
sidebar:
  label: Pipeline Stages
  order: 3
---

`workflow/Snakefile` enforces strict wildcard constraints (`[a-zA-Z0-9_\.\-]+`) for `genome` and `sample` IDs, discovers `.fasta` / `.fa` / `.fna` inputs, and includes five modular rule files under `workflow/rules/`.

## Dependency Graph

```mermaid
flowchart TD
    FASTA["Input FASTA (.fasta / .fa / .fna)"]
    FASTA --> pharokka["pharokka (annotation.smk)"]
    FASTA --> seqkit["seqkit (qc.smk)"]
    FASTA --> checkv["checkv (qc.smk)"]
    FASTA --> viral_verify["viral_verify (qc.smk)"]
    FASTA --> bacphlip["bacphlip (safety.smk)"]
    FASTA --> defense_finder["defense_finder (safety.smk)"]

    pharokka -->|pharokka.gbk| phold["phold (annotation.smk)"]
    pharokka -->|pharokka.gbk| phynteny["phynteny (annotation.smk)"]

    pharokka --> pharos_bundle["pharos_bundle (bundle.smk)"]
    phold --> pharos_bundle
    seqkit --> pharos_bundle

    pharokka --> report["render_annotation_report (reporting.smk)"]
    phold --> report
    phynteny --> report
```

By default, `rule all` builds `<output_dir>/<genome>/pharos_manifest.json` for every discovered genome.

---

## 1. Annotation (`workflow/rules/annotation.smk`)

### `pharokka`
- **Environment**: `workflow/envs/pharokka.yaml` (`pharokka=1.10.1`, `mmseqs2=18.*`)
- **Database**: `<db_dir>/<db_version>/pharokka`
- **Behavior**: Runs `pharokka run` with `--dnaapler` (a tool that rotates circular phage genomes to start at a consistent marker gene, the large terminase subunit *terL*) and `-g <gene_predictor>` (default: `phanotate`). Calls CDSs, tRNAs (tRNAscan-SE), tmRNAs (ARAGORN), CRISPR spacers (MinCED), virulence factors (VFDB), antimicrobial resistance genes (CARD), and Mash hits against **INPHARED** (a curated database of complete phage genomes used to find the closest known phage relatives).
- **Key Outputs**: `pharokka.gbk`, `pharokka.gff`, `pharokka_cds_final_merged_output.tsv`, `top_hits_card.tsv`, `top_hits_vfdb.tsv`, `terL.faa`.

### `phold`
- **Environment**: `workflow/envs/phold.yaml` (`phold=1.3.0`, `transformers>=4.38,<5`, `tiktoken`, `sentencepiece`)
- **Database**: `<db_dir>/<db_version>/phold`
- **Behavior**: Runs `phold run` on `pharokka.gbk` with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. Uses **ProstT5 3Di** (an AI protein-language model that predicts 3D structural "alphabet" tokens from amino acid sequences) and searches against Phold's Foldseek database to identify distant structural homologs. Emits `start` and `complete` telemetry events to `events.jsonl`.
- **Device Auto-Detection**: `get_phold_device_flag` checks `settings.phold.device` (or root `device`). When `"auto"`, it probes `torch.cuda.is_available()` and selects `--device cuda` if a GPU is available, otherwise `--cpu`.
- **Key Outputs**: `phold.gbk`, `phold_per_cds_predictions.tsv`, `phold_all_cds_functions.tsv`, `phold_3di.fasta`, `phold_aa.fasta`.

### `phynteny`
- **Environment**: `workflow/envs/phynteny.yaml` (`phynteny_transformer=0.1.3`, `setuptools<81`)
- **Database**: `<db_dir>/<db_version>/phynteny`
- **Behavior**: Runs `phynteny_transformer` on `pharokka.gbk` to assign PHROG functional categories to unannotated/hypothetical proteins using phage gene **synteny** (the conserved physical order of genes along a genome).
- **Key Outputs**: `phynteny.gbk`, `phynteny.tsv`, `phynteny.fasta`, `skipped_genomes.txt`.

### `phold_phynteny`
- Convenience target rule aggregating `<output_dir>/<genome>/phynteny` and `<output_dir>/<genome>/phold`.

---

## 2. Quality Control (`workflow/rules/qc.smk`)

### `seqkit`
- **Environment**: `workflow/envs/seqkit.yaml` (`seqkit=2.13.0`)
- **Behavior**: Runs `seqkit stats --tabular --all` to compute sequence count, total length, N50, and GC%.
- **Key Output**: `seqkit/seqkit.tsv` (used by `pharos_bundle` for `total_length` and `gc_content`).

### `checkv`
- **Environment**: `workflow/envs/checkv.yaml` (`checkv=1.1.1`)
- **Database**: `config["database"]["checkv"]` (auto-provisioned via `checkv_database` rule using `checkv download_database`)
- **Behavior**: Runs `checkv end_to_end` with `CHECKVDB` exported to assess genome completeness, host contamination, and provirus boundaries.

### `viral_verify`
- **Environment**: `workflow/envs/viral_verify.yaml` (`viralverify=1.1`)
- **Database**: `config["database"]["viral_verify"]` (auto-downloaded via `viral_verify_database` rule from Figshare `https://ndownloader.figshare.com/files/17904323`)
- **Behavior**: Runs `viralverify --hmm` to classify contigs as viral, plasmid, or chromosomal.

---

## 3. Safety Screening (`workflow/rules/safety.smk`)

### `bacphlip`
- **Environment**: `workflow/envs/bacphlip.yaml` (`bacphlip=0.9.6`, `hmmer>=3.2.1`, `numpy<1.24`)
- **Behavior**: Copies the input FASTA into `<output_dir>/<genome>/bacphlip/<genome>.fasta` (because `bacphlip` writes outputs adjacent to the input path) and runs `bacphlip -i ... -f` to predict virulent vs. temperate lifestyle probabilities.

### `defense_finder`
- **Environment**: `workflow/envs/defense_finder.yaml` (`defense-finder=3.0.0`, `hmmer>=3.4`)
- **Database**: `config["database"]["defense_finder"]` (auto-provisioned via `install_defense_finder` rule using `defense-finder update --models-dir`)
- **Behavior**: Runs `defense-finder run` to detect known bacterial anti-phage defense systems encoded by the phage genome.

---

## 4. Bundling (`workflow/rules/bundle.smk`)

### `pharos_bundle`
- **Inputs**: `pharokka.gbk`, `pharokka_cds_final_merged_output.tsv`, `phold.gbk`, `phold_per_cds_predictions.tsv`, `seqkit.tsv`
- **Behavior**: Runs `workflow/scripts/generate_manifest.py` to discover all available artifacts in `<output_dir>/<genome>/` (including optional `phynteny`, `checkv`, and `defense_finder` outputs if present) and write `pharos_manifest.json`. Emits a `complete` event for `pharos_bundle` to `events.jsonl`.

---

## 5. Reporting (`workflow/rules/reporting.smk`)

### `render_annotation_report`
- **Environment**: `workflow/envs/quarto.yaml` (`quarto`, `jupyter`, `matplotlib`, `pandas`)
- **Behavior**: Renders `workflow/reports/phage_annotation_draft.qmd` into `<output_dir>/<genome>.html` using Quarto, passing `genome_id`, `pharokka_tsv`, `phold_tsv`, and `phynteny_tsv` parameters.
- **How to Invoke**: Because `rule all` builds `pharos_manifest.json` by default, `render_annotation_report` is invoked on demand by passing the target HTML path to `phantom` (or directly to `snakemake`):

  ```bash
  # Via phantom CLI (forwards Output/289.html to Snakemake)
  phantom -i Input/289.fasta -o Output Output/289.html

  # Or directly via Snakemake using the generated run_config.json
  snakemake -s workflow/Snakefile --use-conda --cores 4 \
    --configfile Output/run_config.json Output/289.html
  ```
