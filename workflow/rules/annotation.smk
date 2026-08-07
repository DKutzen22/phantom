GENOMES = glob_wildcards("Input/{genome}.fasta").genome

rule install_pharokka:
    output:
        db = directory("workflow/databases/pharokka")
    threads:
        config["threads"]["pharokka"]
    log:
        "logs/pharokka/install_databases.log"
    conda:
        ENV["pharokka"]
    shell:
        """
        mkdir -p {output.db}
        pharokka install \
        -o {output.db} \
        2> {log}
        """

rule pharokka:
    input:
        genome = "Input/{genome}.fasta",
        db = rules.install_pharokka.output.db
    output:
        outdir = directory("Output/{genome}/pharokka"),
        gbk = "Output/{genome}/pharokka/pharokka.gbk"
    threads:
        config["threads"]["pharokka"]
    log:
        errout = "logs/pharokka/{genome}.log",
        stdout = "Output/{genome}/pharokka/pharokka.log"
    conda:
        ENV["pharokka"]
    shell:
        """
        mkdir -p {output.outdir}
        pharokka run \
        -i {input.genome} \
        -o {output.outdir} \
        -f \
        -d {input.db} \
        -t {threads} \
        > {log.stdout} \
        2> {log.errout}
        """

rule pharokka_all:
    input:
        expand("Output/{genome}/pharokka", genome=GENOMES)

rule install_phold:
    output:
        db = directory("workflow/databases/phold")
    threads:
        config["threads"]["phold"]
    log:
        "logs/phold/install_databases.log"
    conda:
        ENV["phold"]
    shell:
        """
        mkdir -p {output.db}
        phold install \
        -d {output.db} \
        2> {log}
        """

rule phold:
    input:
        gbk = "Output/{genome}/pharokka/pharokka.gbk",
        db = rules.install_phold.output.db
    output:
        outdir = directory("Output/{genome}/phold"),
        gbk = "Output/{genome}/phold/phold.gbk"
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
        -d {input.db} \
        -f \
        --cpu \
        1> {log.stdout} \
        2> {log.errout}
        """

rule phold_all:
    input:
        expand("Output/{genome}/phold", genome=GENOMES)

rule install_phynteny:
    output:
        db = directory("workflow/databases/phynteny/models")
    threads:
        config["threads"]["phynteny"]
    log:
        "logs/phynteny/install_databases.log"
    conda:
        ENV["phynteny"]
    params:
        outdir = subpath(output.db, parent=True)
    shell:
        """
        mkdir -p {params.outdir}
        install_models \
        -o {params.outdir} \
        2> {log}
        """

rule phynteny:
    input:
        gbk = "Output/{genome}/phold/phold.gbk",
        db = rules.install_phynteny.output.db
    output:
        outdir = directory("Output/{genome}/phynteny")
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
        -m {input.db} \
        -f \
        1> {log.stdout} \
        2> {log.errout}
        """

rule phynteny_all:
    input:
        expand("Output/{genome}/phynteny", genome=GENOMES)