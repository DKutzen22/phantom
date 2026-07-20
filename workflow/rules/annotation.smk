
rule pharokka:
    input:
        genome = "Input/{genome}.fasta"
    output:
        outdir = directory("Output/{genome}/pharokka"),
        gbk = "Output/{genome}/pharokka/pharokka.gbk"
    params:
        db = config["databases"]["pharokka"]
    threads:
        config["threads"]["pharokka"]
    log:
        "logs/pharokka/{genome}.log"
    conda:
        "workflow/envs/pharokka.yaml"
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
        gbk = "Output/{genome}/pharokka/pharokka.gbk"
    output:
        outdir = directory("Output/{genome}/phold"),
        gbk = "Output/{genome}/phold/phold.gbk"
    params:
        db = config["databases"]["phold"]
    threads:
        config["threads"]["phold"]
    log:
        "logs/phold/{genome}.log"
    conda:
        "workflow/envs/phold.yaml"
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
        gbk = "Output/{genome}/phold/phold.gbk"
    output:
        outdir = directory("Output/{genome}/phynteny")
    params:
        db = config["databases"]["phynteny"]
    threads:
        config["threads"]["phynteny"]
    log:
        "logs/phynteny/{genome}.log"
    conda:
        "workflow/envs/phynteny.yaml"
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