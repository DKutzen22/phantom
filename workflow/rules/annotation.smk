"""
Phage genome structural and functional annotation rules.

Covers database installation and per-sample execution for:
- Pharokka (gene calling, tRNA/CRISPR/VFDB/CARD annotation, dnaapler reorientation)
- Phold (ProstT5 3Di structural homology annotation with GPU/CPU auto-detection)
- Phynteny (synteny-based transformer functional annotation)
- GeneMarkS / GeneMarkS-2 (optional external gene caller with graceful skip)
"""

# Install Pharokka reference databases into the configured database directory
rule pharokka_database:
    output:
        db = directory(config["database"]["pharokka"]),
    log:
        errout = f"{LOG_DIR}/pharokka/install_databases.log",
    conda:
        f"{ENV_DIR}/pharokka.yaml",
    shell:
        """
        echo -e "[Phantom-Hook] START | {rule} | database | Installing {rule}..."

        mkdir -p {output.db}
        pharokka install \
        -o {output.db} \
        2> {log.errout}

        echo -e "[Phantom-Hook] COMPLETE | {rule} | database | {rule} Installed"
        """

# Run Pharokka with --dnaapler reorientation; produces pharokka.gbk used by phold and phynteny
rule pharokka:
    input:
        genome = f"{INPUT_DIR}/{{genome}}.fasta",
        db = rules.pharokka_database.output.db,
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
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.log",
        errout = f"{LOG_DIR}/pharokka/{{genome}}.log",
    conda:
        f"{ENV_DIR}/pharokka.yaml",
    shell:
        """
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."

        mkdir -p {output.outdir}
        pharokka run \
        -i {input.genome} \
        -o {output.outdir} \
        -f \
        -d {input.db} \
        --dnaapler \
        -t {threads} \
        1> {log.stdout} \
        2> {log.errout} 

        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        """

rule pharokka_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/pharokka", genome=GENOMES),

rule phold_database:
    output:
        db = directory(config["database"]["phold"]),
    log:
        errout = f"{LOG_DIR}/phold/install_databases.log",
    conda:
        f"{ENV_DIR}/phold.yaml",
    shell:
        """
        echo -e "[Phantom-Hook] START | {rule} | database | Installing {rule}..."

        mkdir -p {output.db}
        phold install \
        -d {output.db} \
        2> {log.errout} 

        echo -e "[Phantom-Hook] COMPLETE | {rule} | database | {rule} Installed"
        """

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
        db = rules.phold_database.output.db,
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

        mkdir -p {output.outdir}
        phold run \
        -i {input.gbk} \
        -o {output.outdir} \
        -t {threads} \
        -d {input.db} \
        -f \
        {params.device_flag} \
        1> {log.stdout} \
        2> {log.errout}

        python -m workflow.scripts.emit_event complete phold {wildcards.genome} {params.outdir} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete phold {wildcards.genome} {params.outdir} 2>/dev/null || true
        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        """

rule phold_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/phold", genome=GENOMES),

rule phynteny_database:
    output:
        db = directory(config["database"]["phynteny"]),
    log:
        errout = f"{LOG_DIR}/phynteny/install_databases.log",
    conda:
        f"{ENV_DIR}/phynteny.yaml",
    params:
        outdir = subpath(output.db, parent=True),
    shell:
        """
        echo -e "[Phantom-Hook] START | {rule} | database | Installing {rule}..."

        mkdir -p {params.outdir}
        install_models \
        -o {params.outdir} \
        2> {log.errout}

        echo -e "[Phantom-Hook] COMPLETE | {rule} | database | {rule} Installed"
        """

# Run Phynteny transformer synteny-based annotation on Pharokka's GenBank output
rule phynteny:
    input:
        gbk = rules.pharokka.output.gbk,
        db = rules.phynteny_database.output.db,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/phynteny"),
        fasta = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.fasta",
        gbk = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.gbk",
        tsv = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.tsv",
        final_txt = f"{OUTPUT_DIR}/{{genome}}/phynteny/skipped_genomes.txt",
    threads:
        config["threads"]["phynteny"],
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.log",
        errout = f"{LOG_DIR}/phynteny/{{genome}}.log",
    conda:
        f"{ENV_DIR}/phynteny.yaml",
    shell:
        """
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."

        mkdir -p {output.outdir}
        phynteny_transformer \
        {input.gbk} \
        -o {output.outdir} \
        -m {input.db} \
        -f \
        1> {log.stdout} \
        2> {log.errout}

        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        """

rule phynteny_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/phynteny", genome=GENOMES)

# Convenience target aggregating Phold and Phynteny outputs for a genome
rule phold_phynteny:
    input:
        expand("Output/{{genome}}/phynteny"),
        expand("Output/{{genome}}/phold")
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/phold_phynteny")

# Optional GeneMarkS / GeneMarkS-2 gene prediction.
# Requires a licensed external `gms2.pl` or `gmsn.pl` binary on PATH; when disabled
# or unavailable, writes a minimal stub GFF3 header so downstream targets do not fail.
rule genemarks:
    input:
        genome = f"{INPUT_DIR}/{{genome}}.fasta",
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/genemarks"),
        gff = f"{OUTPUT_DIR}/{{genome}}/genemarks/genemarks.gff",
    threads:
        config.get("threads", {}).get("genemarks", 2),
    params:
        enabled = lambda wildcards: bool(config.get("settings", {}).get("genemarks", {}).get("enabled", False)),
        mode = lambda wildcards: config.get("settings", {}).get("genemarks", {}).get("mode", "gms2"),
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/genemarks/genemarks.log",
        errout = f"{LOG_DIR}/genemarks/{{genome}}.log",
    shell:
        """
        mkdir -p {output.outdir}
        mkdir -p $(dirname {log.errout})
        if [ "{params.enabled}" != "True" ]; then
            echo -e "[Phantom-Hook] SKIP | {rule} | {wildcards.genome} | GeneMarkS disabled in config" | tee {log.stdout}
            echo "##gff-version 3" > {output.gff}
            exit 0
        fi

        if [ "{params.mode}" = "gms2" ] && command -v gms2.pl >/dev/null 2>&1; then
            echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting GeneMarkS-2 for {wildcards.genome}..."
            gms2.pl --seq {input.genome} --genome-type phage --output {output.gff} --format gff3 1> {log.stdout} 2> {log.errout}
            echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        elif command -v gmsn.pl >/dev/null 2>&1; then
            echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting GeneMarkS for {wildcards.genome}..."
            gmsn.pl --phage --format GFF3 --output {output.gff} {input.genome} 1> {log.stdout} 2> {log.errout}
            echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        else
            echo -e "[Phantom-Hook] SKIP | {rule} | {wildcards.genome} | Neither gms2.pl nor gmsn.pl found on PATH; writing stub GFF3" | tee {log.stdout}
            echo "##gff-version 3" > {output.gff}
        fi
        """
