---
title: PHANTOM
description: Phage Annotation, Homology, and Targeted Organization Matrix — a Snakemake workflow for phage genome annotation, quality control, and safety screening.
template: splash
hero:
  tagline: Phage Annotation, Homology, and Targeted Organization Matrix — reproducible structural/functional annotation, QC, and phage therapy safety screening powered by Snakemake.
  actions:
    - text: Quick Start
      link: /getting-started/quick-start/
      icon: right-arrow
    - text: Installation
      link: /getting-started/installation/
      variant: minimal
---

## Pipeline Architecture

PHANTOM (`UI/cli.py` + `workflow/Snakefile`) discovers phage genome FASTA inputs (`.fasta`, `.fa`, `.fna`), validates configuration with Pydantic (`PipelineConfig`), and orchestrates modular Snakemake rules across four core stages:

```mermaid
flowchart LR
    A["Input FASTA<br/>(.fasta / .fa / .fna)"] --> B["Pharokka<br/>Gene calling &amp; dnaapler"]
    A --> E["SeqKit<br/>Length &amp; GC% stats"]
    A --> F["CheckV<br/>Completeness &amp; contamination"]
    A --> G["viralVerify<br/>Viral contig check"]
    A --> H["BACPHLIP<br/>Lifestyle prediction"]
    A --> I["DefenseFinder<br/>Anti-phage systems"]
    B --> C["Phold<br/>ProstT5 3Di homology"]
    B --> D["Phynteny<br/>Synteny transformer"]
    B --> J["pharos_bundle<br/>pharos_manifest.json"]
    C --> J
    E --> J
```

## Key Capabilities

- **Structural & Functional Annotation** (`workflow/rules/annotation.smk`): Combines **Pharokka** (gene prediction with `--dnaapler` reorientation, tRNA, CRISPR, VFDB, CARD), **Phold** (ProstT5 3Di structural homology with CUDA/CPU auto-detection), and **Phynteny** (transformer-based synteny annotation).
- **Quality Control** (`workflow/rules/qc.smk`): Runs **SeqKit** for sequence metrics, **CheckV** for completeness and contamination, and **viralVerify** for viral contig classification.
- **Phage Therapy Safety Screening** (`workflow/rules/safety.smk`): Evaluates temperate vs. virulent lifestyle with **BACPHLIP** and screens for anti-phage defense systems with **DefenseFinder**.
- **Structured Bundling & Telemetry** (`workflow/rules/bundle.smk`): Aggregates sample artifacts and summary metrics into `pharos_manifest.json` via `generate_manifest.py` and emits JSON-lines progress telemetry (`events.jsonl`) via `emit_event.py`.
- **Reproducible Execution**: Supports local Conda/Mamba environments, **Apptainer/Singularity** (`containers/phantom.def`), **SLURM**, and **Kubernetes** profiles, with offline-ready database provisioning (`phantom db install`).

:::tip[New to PHANTOM?]
Start with the [Installation Guide](/getting-started/installation/) to set up `phantom_env` and provision the reference databases, then follow the [Quick Start](/getting-started/quick-start/) to annotate your first phage genome.
:::
