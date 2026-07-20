rule install_pharokka:
    output:
        outdir = directory("workflow/databases/pharokka")
    threads:
        config["threads"]["pharokka"]
    log:
        "logs/pharokka/install_databases.log"
    conda:
        "workflow/envs/pharokka.yaml"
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
        "workflow/envs/phold.yaml"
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
        "workflow/envs/phynteny.yaml"
    shell:
        """
        mkdir -p {output.outdir}
        install_models \
        -o {output.outdir} \
        2> {log}
        """