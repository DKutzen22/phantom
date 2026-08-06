
rule pharokka_all:
    input:
        expand("Output/{genome}/pharokka", genome=GENOMES)
    output:
        outdir = directory("Output/{genome}/pharokka"),
        gbk = "Output/{genome}/pharokka/pharokka.gbk"
    params:
        db = config["databases"]["pharokka"]
    threads:
        config["threads"]["pharokka"]
    log:
        errout = "logs/pharokka/{genome}.log",
        stdout = "Output/{genome}/phold/phold.log"
    conda:
        ENV["pharokka"]
    shell:
        """
        mkdir -p {output.outdir}
        pharokka run \
        -i {input.genome} \
        -o {output.outdir} \
        -f \
        -d {params.db} \
        -t {threads} \
        > {log.stdout} \
        2> {log.errout}
        """


rule phold_all:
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
        errout = "logs/phold/{genome}.log",
        stdout = "Output/{genome}/phold/phold.log"
    conda:
        ENV["phold"]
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
        1> {log.stdout} \
        2> {log.errout}
        """

rule phynteny_all:
    input:
        gbk = "Output/{genome}/phold/phold.gbk"
    output:
        outdir = directory("Output/{genome}/phynteny")
    params:
        db = config["databases"]["phynteny"]
    threads:
        config["threads"]["phynteny"]
    log:
        errout = "logs/phynteny/{genome}.log",
        stdout = "Output/{genome}/phynteny/phynteny.log"
    conda:
        ENV["phynteny"]
    shell:
        """
        mkdir -p {output.outdir}
        phynteny_transformer \
        {input.gbk} \
        -o {output.outdir} \
        -m {params.db} \
        -f \
        1> {log.stdout} \
        2> {log.errout}
        """
