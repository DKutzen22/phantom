"""
Quality control and viral verification rules.

Includes sequence statistics (SeqKit), genome completeness/contamination (CheckV),
viral contig classification (viralVerify), and placeholder stubs for future tools.
"""

# Compute sequence length, GC%, and basic FASTA statistics via seqkit
rule seqkit:
    input:
        genome = get_genome_fasta,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/seqkit"),
        file = f"{OUTPUT_DIR}/{{genome}}/seqkit/seqkit.tsv",
    log:
        errout = f"{LOG_DIR}/seqkit/{{genome}}.log",
    conda:
        f"{ENV_DIR}/seqkit.yaml",
    shell:
        """
        python -m workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."

        mkdir -p "{output.outdir}"
        seqkit stats --tabular --all "{input.genome}" \
        1> "{output.file}" \
        2> "{log.errout}"

        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        python -m workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        """

rule checkv_database:
    output:
        db = directory(config["database"]["checkv"]),
    log:
        errout = f"{LOG_DIR}/checkv/install_databases.log",
    conda:
        f"{ENV_DIR}/checkv.yaml",
    params:
        outdir = subpath(output.db, parent=True),
    shell:
        """
        echo -e "[Phantom-Hook] START | {rule} | database | Installing {rule}..."

        mkdir -p "{params.outdir}"
        checkv download_database \
        "{params.outdir}" \
        2> "{log.errout}"

        echo -e "[Phantom-Hook] COMPLETE | {rule} | database | {rule} Installed"
        """

# Assess phage genome completeness, contamination, and provirus boundaries via CheckV
rule checkv:
    input:
        genome = get_genome_fasta,
        db = rules.checkv_database.output.db,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/checkv"),
    threads:
        config["threads"]["checkv"],
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/checkv/checkv.log",
        errout = f"{LOG_DIR}/checkv/{{genome}}.log",
    conda:
        f"{ENV_DIR}/checkv.yaml",
    shell:
        """
        python -m workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."

        export CHECKVDB="{input.db}"

        mkdir -p "{output.outdir}"
        checkv end_to_end \
        "{input.genome}" \
        "{output.outdir}" \
        -t {threads}

        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        python -m workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        """

rule viral_verify_database:
    output:
        db = config["database"]["viral_verify"],
    log:
        errout = f"{LOG_DIR}/viral_verify/install_databases.log",
    conda:
        f"{ENV_DIR}/wget.yaml",
    params:
        outdir = subpath(output.db, parent=True),
        url = "https://ndownloader.figshare.com/files/17904323"
    shell:
        """
        mkdir -p "{params.outdir}"
        wget \
        -O "{output.db}" \
        --tries=3 \
        --no-clobber \
        "{params.url}" \
        2> "{log.errout}"
        """

# Classify viral vs. non-viral contigs using viralVerify HMM profiles
rule viral_verify:
    input:
        genome = get_genome_fasta,
        db = rules.viral_verify_database.output.db,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/viral_verify"),
    threads:
        config["threads"]["viral_verify"],
    log:
        errout = f"{LOG_DIR}/viral_verify/{{genome}}.log",
    conda:
        f"{ENV_DIR}/viral_verify.yaml",
    shell:
        """
        python -m workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."
        mkdir -p "{output.outdir}"
        viralverify \
        -f "{input.genome}" \
        -o "{output.outdir}" \
        --hmm "{input.db}" \
        -t {threads} \
        2> "{log.errout}"
        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        python -m workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        """

