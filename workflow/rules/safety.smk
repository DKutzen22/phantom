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
rule defense_finder:
    input:
        genome = "Input/{genome}.fasta"
    output:
        outdir = directory("Output/{genome}/defense_finder")
    params:
        db = config["databases"]["defense_finder"]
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
        --models-dir {params.db} \
        2> {log}
        """
