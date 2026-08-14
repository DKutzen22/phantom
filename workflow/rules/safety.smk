INPUT_DIR = config["directories"]["input"]
OUTPUT_DIR = config["directories"]["output"]
LOG_DIR = config["directories"]["logs"]
ENV_DIR = config["directories"]["environments"]

rule bacphlip:
    input:
        genome = f"{INPUT_DIR}/{{genome}}.fasta",
    output:
        outdir = directory(f"Output/{{genome}}/bacphlip"),
        input = f"{OUTPUT_DIR}/{{genome}}/bacphlip/{{genome}}.fasta",
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/bacphlip/bacphlip.log",
        errout = f"{LOG_DIR}/bacphlip/{{genome}}.log",
    conda:
        f"{ENV_DIR}/bacphlip.yaml",
    shell:
        """
        mkdir -p {output.outdir}
        cp {input.genome} {output.input}
        bacphlip \
        -i {output.input} \
        -f \
        1> {log.stdout} \
        2> {log.errout}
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
        mkdir -p {output.db}
        defense-finder update \
        --models-dir {output.db} \
        2> {log.errout}
        """

rule defense_finder:
    input:
        genome = f"{INPUT_DIR}/{{genome}}.fasta",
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
        mkdir -p {output.outdir}
        defense-finder run \
        {input.genome} \
        -w {threads} \
        -o {output.outdir} \
        --models-dir {input.db} \
        1> {log.stdout} \
        2> {log.errout}
        """