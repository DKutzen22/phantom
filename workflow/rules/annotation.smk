"""
Phage genome structural and functional annotation rules.

Covers per-sample execution using pre-provisioned versioned databases
(`<db_dir>/<db_version>/{pharokka,phold,phynteny}`) for:
- Pharokka (gene calling, tRNA/CRISPR/VFDB/CARD annotation, dnaapler reorientation)
- Phold (ProstT5 3Di structural homology annotation with GPU/CPU auto-detection)
- Phynteny (synteny-based transformer functional annotation)
"""
from pathlib import Path


def _resolve_tool_db(tool_name: str) -> str:
    """Resolve a tool's pre-provisioned database path from config."""
    db_cfg = config.get("database", {})
    explicit = db_cfg.get(tool_name)
    if explicit:
        return str(explicit)
    db_dir = db_cfg.get("db_dir", "workflow/databases")
    db_version = db_cfg.get("db_version", "v1.0.0")
    if not str(db_version).startswith("v"):
        db_version = f"v{db_version}"
    return str(Path(db_dir) / db_version / tool_name)


# Run Pharokka with --dnaapler reorientation; produces pharokka.gbk used by phold and phynteny
rule pharokka:
    input:
        genome = get_genome_fasta,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/pharokka"),
        agn_gff = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_aragorn.gff",
        agn_txt = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_aragorn.txt",
        tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_cds_final_merged_output.tsv",
        cds_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_cds_functions.tsv",
        seq_info_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_length_gc_cds_density.tsv",
        mcd_txt = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_minced_spacers.txt",
        mcd_gff = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_minced.gff",
        mash_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_top_hits_mash_inphared.tsv",
        gbk = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.gbk",
        gff = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.gff",
        tbl = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.tbl",
        terL_faa = f"{OUTPUT_DIR}/{{genome}}/pharokka/terL.faa",
        terL_ffn = f"{OUTPUT_DIR}/{{genome}}/pharokka/terL.ffn",
        card_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/top_hits_card.tsv",
        vfdb_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/top_hits_vfdb.tsv",
        trna_gff = f"{OUTPUT_DIR}/{{genome}}/pharokka/trnascan_out.gff",
        trna_sec = f"{OUTPUT_DIR}/{{genome}}/pharokka/trnascan_out.sec",
    threads:
        config["threads"]["pharokka"],
    params:
        db = _resolve_tool_db("pharokka"),
        gene_predictor = lambda wildcards: config.get("settings", {}).get("pharokka", {}).get("gene_predictor", "phanotate"),
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.log",
        errout = f"{LOG_DIR}/pharokka/{{genome}}.log",
    conda:
        f"{ENV_DIR}/pharokka.yaml",
    shell:
        """
        python -m workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."

        if [ ! -d "{params.db}" ]; then
            echo "[ERROR] Pharokka database not found at '{params.db}'. Run 'phantom db install' first." >&2
            exit 1
        fi

        mkdir -p "{output.outdir}"
        pharokka run \
        -i "{input.genome}" \
        -o "{output.outdir}" \
        -f \
        -d "{params.db}" \
        -g {params.gene_predictor} \
        --dnaapler \
        -t {threads} \
        1> "{log.stdout}" \
        2> "{log.errout}"

        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        python -m workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        """

rule pharokka_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/pharokka", genome=GENOMES),

def get_phold_device_flag(wildcards, config):
    """
    Resolve the CLI device flag for Phold (`--device cuda` or `--cpu`).

    Respects explicit `settings.phold.device` or root `device` config values;
    when set to `"auto"`, probes `torch.cuda.is_available()` and falls back to CPU.
    """
    device = config.get("settings", {}).get("phold", {}).get("device", config.get("device", "auto"))
    if device == "cuda":
        return "--device cuda"
    elif device == "cpu":
        return "--cpu"
    else:
        # auto-detect
        try:
            import torch
            return "--device cuda" if torch.cuda.is_available() else "--cpu"
        except Exception:
            return "--cpu"

# Run Phold structural annotation on Pharokka's GenBank output and emit Pharos progress events
rule phold:
    input:
        gbk = rules.pharokka.output.gbk,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/phold"),
        struct = f"{OUTPUT_DIR}/{{genome}}/phold/phold_3di.fasta",
        aa = f"{OUTPUT_DIR}/{{genome}}/phold/phold_aa.fasta",
        all_cds = f"{OUTPUT_DIR}/{{genome}}/phold/phold_all_cds_functions.tsv",
        per_cds = f"{OUTPUT_DIR}/{{genome}}/phold/phold_per_cds_predictions.tsv",
        struct_all_prob = f"{OUTPUT_DIR}/{{genome}}/phold/phold_prostT5_3di_all_probabilities.json",
        struct_mean_prob = f"{OUTPUT_DIR}/{{genome}}/phold/phold_prostT5_3di_mean_probabilities.csv",
        gbk = f"{OUTPUT_DIR}/{{genome}}/phold/phold.gbk",
    threads:
        config["threads"]["phold"],
    params:
        db = _resolve_tool_db("phold"),
        device_flag = lambda wildcards: get_phold_device_flag(wildcards, config),
        outdir = f"{OUTPUT_DIR}/{{genome}}",
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/phold/phold.log",
        errout = f"{LOG_DIR}/phold/{{genome}}.log",
    conda:
        f"{ENV_DIR}/phold.yaml",
    shell:
        """
        python -m workflow.scripts.emit_event start phold {wildcards.genome} {params.outdir} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start phold {wildcards.genome} {params.outdir} 2>/dev/null || true
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."

        if [ ! -d "{params.db}" ]; then
            echo "[ERROR] Phold database not found at '{params.db}'. Run 'phantom db install' first." >&2
            exit 1
        fi

        mkdir -p "{output.outdir}"
        HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 phold run \
        -i "{input.gbk}" \
        -o "{output.outdir}" \
        -t {threads} \
        -d "{params.db}" \
        -f \
        {params.device_flag} \
        1> "{log.stdout}" \
        2> "{log.errout}"

        python -m workflow.scripts.emit_event complete phold {wildcards.genome} {params.outdir} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete phold {wildcards.genome} {params.outdir} 2>/dev/null || true
        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        """

rule phold_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/phold", genome=GENOMES),

# Run Phynteny transformer synteny-based annotation on Pharokka's GenBank output
rule phynteny:
    input:
        gbk = rules.pharokka.output.gbk,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/phynteny"),
        fasta = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.fasta",
        gbk = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.gbk",
        tsv = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.tsv",
        final_txt = f"{OUTPUT_DIR}/{{genome}}/phynteny/skipped_genomes.txt",
    threads:
        config["threads"]["phynteny"],
    params:
        db = _resolve_tool_db("phynteny"),
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.log",
        errout = f"{LOG_DIR}/phynteny/{{genome}}.log",
    conda:
        f"{ENV_DIR}/phynteny.yaml",
    shell:
        """
        python -m workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."

        if [ ! -d "{params.db}" ]; then
            echo "[ERROR] Phynteny models not found at '{params.db}'. Run 'phantom db install' first." >&2
            exit 1
        fi

        mkdir -p "{output.outdir}"
        phynteny_transformer \
        "{input.gbk}" \
        -o "{output.outdir}" \
        -m "{params.db}" \
        -f \
        1> "{log.stdout}" \
        2> "{log.errout}"

        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        python -m workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        """

rule phynteny_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/phynteny", genome=GENOMES)

# Convenience target aggregating Phold and Phynteny outputs for a genome
rule phold_phynteny:
    input:
        phynteny = f"{OUTPUT_DIR}/{{genome}}/phynteny",
        phold = f"{OUTPUT_DIR}/{{genome}}/phold",
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/phold_phynteny")
    shell:
        """
        mkdir -p "{output.outdir}"
        """
