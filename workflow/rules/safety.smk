"""
Phage therapy safety and lifestyle screening rules.

Includes BACPHLIP (virulent vs. temperate lifestyle prediction) and
DefenseFinder (bacterial anti-phage defense system detection).
"""

# Predict phage lifestyle (temperate vs. virulent); copies input FASTA into outdir
# because bacphlip writes output files alongside the input path.
rule bacphlip:
    input:
        genome = get_genome_fasta,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/bacphlip"),
        input = f"{OUTPUT_DIR}/{{genome}}/bacphlip/{{genome}}.fasta",
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/bacphlip/bacphlip.log",
        errout = f"{LOG_DIR}/bacphlip/{{genome}}.log",
    conda:
        f"{ENV_DIR}/bacphlip.yaml",
    shell:
        """
        python -m workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."
        mkdir -p "{output.outdir}"
        cp "{input.genome}" "{output.input}"
        bacphlip \
        -i "{output.input}" \
        -f \
        1> "{log.stdout}" \
        2> "{log.errout}"
        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        python -m workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        """

rule install_defense_finder:
    output:
        db = directory(config["database"]["defense_finder"])
    log:
        errout = f"{LOG_DIR}/defense_finder/install_databases.log",
    conda:
        f"{ENV_DIR}/defense_finder.yaml",
    shell:
        """
        mkdir -p "{output.db}"
        defense-finder update \
        --models-dir "{output.db}" \
        2> "{log.errout}"
        """

# Screen phage genomes for known anti-phage defense systems using DefenseFinder
rule defense_finder:
    input:
        genome = get_genome_fasta,
        db = rules.install_defense_finder.output.db,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/defense_finder"),
    threads:
        config["threads"]["defense_finder"],
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/defense_finder/defense_finder.log",
        errout = f"{LOG_DIR}/defense_finder/{{genome}}.log",
    conda:
        f"{ENV_DIR}/defense_finder.yaml",
    shell:
        """
        python -m workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."
        mkdir -p "{output.outdir}"
        defense-finder run \
        "{input.genome}" \
        -w {threads} \
        -o "{output.outdir}" \
        --models-dir "{input.db}" \
        1> "{log.stdout}" \
        2> "{log.errout}"
        echo -e "[Phantom-Hook] COMPLETE | {rule} | {wildcards.genome} | {rule} Complete for {wildcards.genome}"
        python -m workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        """