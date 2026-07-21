rule install_pharokka:
    output:
        outdir = directory("workflow/databases/pharokka")
    threads:
        config["threads"]["pharokka"]
    log:
        "logs/pharokka/install_databases.log"
    conda:
        ENV["pharokka"]
    shell:
        """
        mkdir -p {output.outdir}
        pharokka install \
        -o {output.outdir} \
        2> {log}
        """

rule install_phold:
    output:
        outdir = directory("workflow/databases/phold")
    threads:
        config["threads"]["phold"]
    log:
        "logs/phold/install_databases.log"
    conda:
        ENV["phold"]
    shell:
        """
        mkdir -p {output.outdir}
        phold install \
        -d {output.outdir} \
        2> {log}
        """

rule install_phynteny:
    output:
        outdir = directory("workflow/databases/phynteny")
    threads:
        config["threads"]["phynteny"]
    log:
        "logs/phynteny/install_databases.log"
    conda:
        ENV["phynteny"]
    shell:
        """
        mkdir -p {output.outdir}
        install_models \
        -o {output.outdir} \
        2> {log}
        """

rule install_defense_finder:
    output:
        outdir = directory("workflow/databases/defense_finder")
    log:
        "logs/defense_finder/install_databases.log"
    conda:
        ENV["defense_finder"]
    shell:
        """
        mkdir -p {output.outdir}
        defense-finder update \
        --models-dir {output.outdir} \
        2> {log}
        """