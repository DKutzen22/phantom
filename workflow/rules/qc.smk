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

rule install_checkv:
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
        mkdir -p {params.outdir}
        checkv download_database \
        {params.outdir} \
        2> {log.errout}
        """

rule checkv:
    input:
        genome = f"{INPUT_DIR}/{{genome}}.fasta",
        db = rules.install_checkv.output.db,
        genomes_tsv = f"{OUTPUT_DIR}/{{genome}}/checkv/complete_genomes.tsv",
        comp_tsv = f"{OUTPUT_DIR}/{{genome}}/checkv/completeness.tsv",
        cont_tsv = f"{OUTPUT_DIR}/{{genome}}/checkv/contamination.tsv",
        provirus_fna = f"{OUTPUT_DIR}/{{genome}}/checkv/provirus.fna",
        quality_tsv = f"{OUTPUT_DIR}/{{genome}}/checkv/quality.tsv",
        virus_fna = f"{OUTPUT_DIR}/{{genome}}/checkv/virus.fna",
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
        export CHECKVDB="{input.db}"

        mkdir -p {output.outdir}
        checkv end_to_end \
        {input.genome} \
        {output.outdir} \
        -t {threads}

        """

rule viral_verify:

rule vibrant:

rule install_virsorter:

rule virsorter:

rule genomad:

