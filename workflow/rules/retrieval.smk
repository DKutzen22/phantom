rule get_fasta_from_genbank:
    input:
        id = {genome}
    output:
        fasta = "Input/{genome}.fasta"
    logs:
    conda:
        ENV["entrez"]
    params:
        email = config["ncbi"]["email"]
        api_key = config["ncbi"]["api_key"]
        db = "nuccore"
        format = "fasta"
    shell:
        """

        export EMAIL="{params.email}"
        export NCBI_API_KEY="{params.api_key}"

        efetch  -db {params.db} \
                -id {input.id} \
                -format {params.format} \
                > {output.gbk} \
                2> {log}

        """

rule get_gbk_from_genbank:
    input:
        id = {genome}
    output:
        gbk = "Input/{genome}.gbk"
    logs:
    conda:
        ENV["entrez"]
    params:
        email = config["ncbi"]["email"]
        api_key = config["ncbi"]["api_key"]
        db = "nuccore"
        format = "gb"
    shell:
        """

        export EMAIL="{params.email}"
        export NCBI_API_KEY="{params.api_key}"

        efetch  -db {params.db} \
                -id {input.id} \
                -format {params.format} \
                > {output.gbk} \
                2> {log}

        """