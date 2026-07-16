
rule pharokka:
    input:
        genome = "workflow/data/genomes/{genome}.fasta"
    output:
        outdir = directory("results/{genome}/pharokka"),
        gbk = "results/{genome}/pharokka/pharokka.gbk"
    params:
        db = config["databases"]["pharokka"]
    threads:
        config["threads"]["pharokka"]
    log:
        "logs/pharokka/{genome}.log"
    conda:
        "envs/pharokka.yaml"
    shell:
        """
        mkdir -p {output.outdir}
        pharokka run \
        -i {input.genome} \
        -o {output.outdir} \
        -f \
        -d {params.db} \
        -t {threads}
        2> {log}
        """

rule phold:
    input:
        gbk = "results/{genome}/pharokka/pharokka.gbk"
    output:
        outdir = directory("results/{genome}/phold"),
        gbk = "results/{genome}/phold/phold.gbk"
    params:
        db = config["databases"]["phold"]
    threads:
        config["threads"]["phold"]
    log:
        "logs/phold/{genome}.log"
    conda:
        "envs/phold.yaml"
    shell:
        """
        mkdir -p {output.outdir}
        phold run \
            -i {input.gbk} \
            -o {output.outdir} \
            -t {threads} \
            -d {params.db} \
            -f \
            --cpu \
            2> {log}
        """

rule phynteny:
    input:
        gbk = "results/{genome}/phold/phold.gbk"
    output:
        outdir = directory("results/{genome}/phynteny")
    params:
        db = config["databases"]["phynteny"]
    threads:
        config["threads"]["phynteny"]
    log:
        "logs/phynteny/{genome}.log"
    conda:
        "envs/phynteny.yaml"
    shell:
        """
        mkdir -p {output.outdir}
        phynteny_transformer \
            {input.gbk} \
            -o {output.outdir} \
            -m {params.db} \
            -f \
            2> {log}
        """