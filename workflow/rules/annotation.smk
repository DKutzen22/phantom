GENOMES = glob_wildcards("Input/{genome}.fasta").genome


rule install_pharokka:
    output:
        db = directory(config["database"]["pharokka"])
    threads:
        config["threads"]["pharokka"]
    log:
        f"{config["log"]["error_directory"]}/pharokka/install_databases.log"
    conda:
        ENV["pharokka"]
    shell:
        """
        echo -e "\033[1;36m[Phantom] Installing Pharokka Database...\033[0m"

        mkdir -p {output.db}
        pharokka install \
        -o {output.db} \
        2> {log}
        
        echo -e "\033[1;36m[Phantom] Pharokka Database Installed\033[0m"
        """

rule pharokka:
    input:
        genome = config["input"]["pharokka"],
        db = rules.install_pharokka.output.db
    output:
        outdir = directory(config["output"]["pharokka_dir"]),
        gbk = config["output"]["pharokka_gbk"]
    threads:
        config["threads"]["pharokka"]
    log:
        errout = f"{config["log"]["error_directory"]}/pharokka/{{genome}}.log",
        stdout = f"{config["log"]["standard_directory"]}/pharokka/pharokka.log"
    conda:
        ENV["pharokka"]
    shell:
        """
        echo -e "\033[1;36m[Phantom]Starting Pharokka for {wildcards.genome}...\033[0m"

        mkdir -p {output.outdir}
        pharokka run \
        -i {input.genome} \
        -o {output.outdir} \
        -f \
        -d {input.db} \
        -t {threads} \
        > {log.stdout} \
        2> {log.errout}
        
        echo -e "\033[1;36m[Phantom] Pharokka Complete\033[0m"
        """

rule pharokka_all:
    input:
        expand("Output/{genome}/pharokka", genome=GENOMES)

rule install_phold:
    output:
        db = directory(config["database"]["phold"])
    threads:
        config["threads"]["phold"]
    log:
        f"{config["log"]["error_directory"]}/phold/install_databases.log"
    conda:
        ENV["phold"]
    shell:
        """
        echo -e "\033[1;36m[Phantom] Installing Phold Database...\033[0m"

        mkdir -p {output.db}
        phold install \
        -d {output.db} \
        2> {log} 

        echo -e "\033[1;36m[Phantom] Phold Database Installed\033[0m"
        """

rule phold:
    input:
        gbk = config["input"]["phold"],
        db = rules.install_phold.output.db
    output:
        outdir = directory(config["output"]["phold_dir"]),
        gbk = config["output"]["phold_gbk"]
    threads:
        config["threads"]["phold"]
    log:
        errout = f"{config["log"]["error_directory"]}/phold/{{genome}}.log",
        stdout = f"{config["log"]["standard_directory"]}/phold/phold.log"
    conda:
        ENV["phold"]
    shell:
        """
        echo -e "\033[1;36m[Phantom] Starting Phold for {wildcards.genome}...\033[0m"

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
        
        echo -e "\033[1;36m[Phantom] Phold Complete\033[0m"
        """

rule phold_all:
    input:
        expand("Output/{genome}/phold", genome=GENOMES)

rule install_phynteny:
    output:
        db = directory(config["database"]["phynteny"])
    threads:
        config["threads"]["phynteny"]
    log:
        f"{config["log"]["error_directory"]}/phynteny/install_databases.log"
    conda:
        ENV["phynteny"]
    params:
        outdir = subpath(output.db, parent=True)
    shell:
        """
        echo -e "\033[1;36m[Phantom] Installing Phynteny Database...\033[0m"

        mkdir -p {params.outdir}
        install_models \
        -o {params.outdir} \
        2> {log}
        
        echo -e "\033[1;36m[Phantom] Phynteny Database Installed\033[0m"
        """

rule phynteny:
    input:
        gbk = config["input"]["phynteny"],
        db = rules.install_phynteny.output.db
    output:
        outdir = directory(config["output"]["phynteny_dir"])
    threads:
        config["threads"]["phynteny"]
    log:
        errout = f"{config["log"]["error_directory"]}/phynteny/{{genome}}.log",
        stdout = f"{config["log"]["standard_directory"]}/phynteny/phynteny.log"
    conda:
        ENV["phynteny"]
    shell:
        """
        echo -e "\033[1;36m[Phantom] Starting Phynteny for {wildcards.genome}...\033[0m"

        mkdir -p {output.outdir}
        phynteny_transformer \
        {input.gbk} \
        -o {output.outdir} \
        -m {input.db} \
        -f \
        1> {log.stdout} \
        2> {log.errout}
        
        echo -e "\033[1;36m[Phantom] Phynteny Complete\033[0m"
        """

rule phynteny_all:
    input:
        expand("Output/{genome}/phynteny", genome=GENOMES)