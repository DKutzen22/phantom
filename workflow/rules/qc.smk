rule seqkit:
    input:
        genome = f"{INPUT_DIR}/{{genome}}.fasta",
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/seqkit"),
        file = f"{OUTPUT_DIR}/{{genome}}/seqkit/seqkit.tsv",
    log:
        errout = f"{LOG_DIR}/seqkit/{{genome}}.log",
    conda:
        f"{ENV_DIR}/seqkit.yaml",
    shell:
        HOOK_START +
        """
        echo -e "[Phantom-Hook] START | {rule} | {wildcards.genome} | Starting {rule} for {wildcards.genome}..."
        mkdir -p {output.outdir}
        seqkit stats --tabular --all {input.genome} \
        1> {output.file} \
        2> {log.errout}
        """ +
        HOOK_COMPLETE

rule checkv:

rule viral_verify:

rule vibrant:

rule install_virsorter:

rule virsorter:

rule genomad:

