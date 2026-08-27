rule get_fasta_from_genbank:
    output:
        fasta = f"{INPUT_DIR}/{{genome}}.fasta",
    log:
        errout = f"{LOG_DIR}/entrez/{{genome}}_fasta.log",
    conda:
        f"{ENV_DIR}/entrez.yaml",
    params:
        email = config["ncbi"]["email"],
        api_key = config["ncbi"]["api_key"],
        db = "nuccore",
        format = "fasta"
    shell:
        """
        echo -e "[Phantom-Hook] START | {rule} | genbank | Downloading {wildcards.genome}..."

        export EMAIL="{params.email}" \
        export NCBI_API_KEY="{params.api_key}" \
        
        efetch  -db {params.db} \
                -id {wildcards.genome} \
                -format {params.format} \
                2> {log.errout} \
        | seqkit seq -w 0 \
                > {output.fasta} \
                2> {log.errout}

        echo -e "[Phantom-Hook] COMPLETE | {rule} | genbank | {wildcards.genome} Downloaded"
        """

rule get_gbk_from_genbank:
    output:
        gbk = f"{INPUT_DIR}/{{genome}}.gbk",
    log:
        errout = f"{LOG_DIR}/entrez/{{genome}}_gbk.log",
    conda:
        f"{ENV_DIR}/entrez.yaml",
    params:
        email = config["ncbi"]["email"],
        api_key = config["ncbi"]["api_key"],
        db = "nuccore",
        format = "gb"
    shell:
        """
        echo -e "[Phantom-Hook] START | {rule} | genbank | Downloading {wildcards.genome}..."

        export EMAIL="{params.email}" \
        export NCBI_API_KEY="{params.api_key}" \

        efetch  -db {params.db} \
                -id {wildcards.genome} \
                -format {params.format} \
                > {output.gbk} \
                2> {log.errout}

        echo -e "[Phantom-Hook] COMPLETE | {rule} | genbank | {wildcards.genome} Downloaded"
        """