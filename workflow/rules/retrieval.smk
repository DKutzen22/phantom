INPUT_DIR = config["directories"]["input"]
OUTPUT_DIR = config["directories"]["output"]
LOG_DIR = config["directories"]["logs"]
ENV_DIR = config["directories"]["environments"]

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
        echo -e "\033[1;36m[Phantom] Starting GenBank (fasta) Download for {wildcards.genome}...\033[0m"

        export EMAIL="{params.email}" \
        export NCBI_API_KEY="{params.api_key}" \
        
        efetch  -db {params.db} \
                -id {wildcards.genome} \
                -format {params.format} \
                2> {log.errout} \
        | seqkit seq -w 0 \
                > {output.fasta} \
                2> {log.errout}

        echo -e "\033[1;36m[Phantom] GenBank (fasta) Download Finished for {wildcards.genome}...\033[0m"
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
        echo -e "\033[1;36m[Phantom] Starting GenBank (gbk) Download for {wildcards.genome}...\033[0m"

        export EMAIL="{params.email}" \
        export NCBI_API_KEY="{params.api_key}" \

        efetch  -db {params.db} \
                -id {wildcards.genome} \
                -format {params.format} \
                > {output.gbk} \
                2> {log.errout}

        echo -e "\033[1;36m[Phantom] GenBank (gbk) Download Finished for {wildcards.genome}...\033[0m"
        """