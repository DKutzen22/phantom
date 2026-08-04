rule bacphlip:
    input:
        genome = "Input/{genome}.fasta"
    output:
        outdir = directory("Output/{genome}/bacphlip"),
        input = "Output/{genome}/bacphlip/{genome}.fasta"
    log:
        "logs/bacphlip/{genome}.log"
    conda:
        ENV["bacphlip"]
    shell:
        """
        mkdir -p {output.outdir}
        cp {input.genome} {output.input}
        bacphlip \
        -i {output.input} \
        -f \
        2> {log}
        """

rule install_defense_finder:
    output:
        db = directory("workflow/databases/defense_finder")
    log:
        "logs/defense_finder/install_databases.log"
    conda:
        ENV["defense_finder"]
    shell:
        """
        mkdir -p {output.db}
        defense-finder update \
        --models-dir {output.db} \
        2> {log}
        """

rule defense_finder:
    input:
        genome = "Input/{genome}.fasta",
        db = rules.install_defense_finder.output.db
    output:
        outdir = directory("Output/{genome}/defense_finder")
    threads:
        config["threads"]["defense_finder"]
    log:
        "logs/defense_finder/{genome}.log"
    conda:
        ENV["defense_finder"]
    shell:
        """
        mkdir -p {output.outdir}
        defense-finder run \
        {input.genome} \
        -w {threads} \
        -o {output.outdir} \
        --models-dir {input.db} \
        2> {log}
        """
