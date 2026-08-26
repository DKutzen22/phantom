INPUT_DIR = config["directories"]["input"]
OUTPUT_DIR = config["directories"]["output"]
LOG_DIR = config["directories"]["logs"]
ENV_DIR = config["directories"]["environments"]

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
        """
        mkdir -p {output.outdir}
        seqkit stats --tabular --all {input.genome} \
        1> {output.file} \
        2> {log.errout}
        """

rule checkv:

rule viral_verify:

rule vibrant:

rule install_virsorter:

rule virsorter:

rule genomad:

