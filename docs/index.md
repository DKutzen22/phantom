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

---

## What PHANTOM Does (In Plain English)

**PHANTOM** analyzes **bacteriophage** (bacteria-infecting virus) DNA genomes from start to finish. You give it a phage genome sequence, and it automatically finds the genes, predicts what each protein does, checks the sequence quality, and screens for traits relevant to **phage therapy** (such as whether the phage is strictly lytic or carries anti-phage defense genes).

- **What goes in**: One or more phage genome **FASTA files** (`.fasta`, `.fa`, or `.fna` — standard plain-text DNA sequence files).
- **What comes out**:
  - Annotated genome files (`.gbk`, `.gff`, and `.tsv` tables) with predicted genes and protein functions.
  - A **Pharos-ready bundle** (`pharos_manifest.json`) summarizing all outputs and metrics.
  - An optional interactive **HTML report** (`<genome>.html`) you can open in any web browser.

:::tip[Prefer a Graphical Interface? Use Pharos]
If you prefer clicking through a visual interface instead of typing terminal commands, use **Pharos** — the graphical companion app that runs PHANTOM behind the scenes and lets you explore annotations, quality metrics, and genome maps interactively.
:::

## Pipeline Architecture

PHANTOM (`UI/cli.py` + `workflow/Snakefile`) discovers phage genome FASTA inputs (`.fasta`, `.fa`, `.fna`), validates configuration with Pydantic (`PipelineConfig`), and orchestrates modular Snakemake rules across five stages:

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
    B --> J["pharos_bundle (bundle.smk)<br/>pharos_manifest.json"]
    C --> J
    D --> J
    E --> J
    B --> K["render_annotation_report (reporting.smk)<br/>&lt;genome&gt;.html"]
    C --> K
    D --> K
```

## Key Capabilities

- **Structural & Functional Annotation** (`workflow/rules/annotation.smk`): Combines **Pharokka** (gene prediction with `--dnaapler` — a tool that rotates circular phage genomes to start at a consistent marker gene — plus tRNA, CRISPR, VFDB, and CARD), **Phold** (**ProstT5 3Di** structural homology — an AI protein-language model that predicts 3D structural tokens from amino acid sequences to find distant relatives — with CUDA/CPU auto-detection), and **Phynteny** (transformer-based **synteny** annotation — using conserved neighboring gene order to infer unknown gene functions).
- **Quality Control** (`workflow/rules/qc.smk`): Runs **SeqKit** for sequence metrics, **CheckV** for completeness and contamination, and **viralVerify** for viral contig classification.
- **Phage Therapy Safety Screening** (`workflow/rules/safety.smk`): Evaluates temperate vs. virulent lifestyle with **BACPHLIP** and screens for anti-phage defense systems with **DefenseFinder**.
- **Structured Bundling & Telemetry** (`workflow/rules/bundle.smk`): Aggregates sample artifacts and summary metrics into `pharos_manifest.json` via `generate_manifest.py` and emits JSON-lines progress telemetry (`events.jsonl`) via `emit_event.py`.
- **HTML Reporting** (`workflow/rules/reporting.smk`): Renders a standalone Quarto HTML annotation report (`<output_dir>/<genome>.html`) combining Pharokka, Phold, and Phynteny results.
- **Reproducible Execution**: Supports local Conda/Mamba environments, **Apptainer/Singularity** (`containers/phantom.def`), **SLURM**, and **Kubernetes** profiles, with offline-ready database provisioning (`phantom db install`).

:::tip[New to PHANTOM?]
Start with the [Installation Guide](/getting-started/installation/) to set up `phantom_env` and provision the reference databases, then follow the [Quick Start](/getting-started/quick-start/) to annotate your first phage genome.
:::
