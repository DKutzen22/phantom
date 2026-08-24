INPUT_DIR = config["directories"]["input"]
OUTPUT_DIR = config["directories"]["output"]
LOG_DIR = config["directories"]["logs"]
ENV_DIR = config["directories"]["environments"]
GENOMES = glob_wildcards("Input/{genome}.fasta").genome

rule install_pharokka:
    output:
        db = directory(config["database"]["pharokka"]),
    threads:
        config["threads"]["pharokka"],
    log:
        errout = f"{LOG_DIR}/pharokka/install_databases.log",
    conda:
        f"{ENV_DIR}/pharokka.yaml",
    shell:
        """
        echo -e "\033[1;36m[Phantom] START | pharokka | database | Installing Pharokka Database...\033[0m"

        mkdir -p {output.db}
        pharokka install \
        -o {output.db} \
        2> {log.errout}
        
        echo -e "\033[1;36m[Phantom] COMPLETE | pharokka | database | Pharokka Database Installed\033[0m"
        """

rule pharokka:
    input:
        genome = f"{INPUT_DIR}/{{genome}}.fasta",
        db = rules.install_pharokka.output.db,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/pharokka"),
        pht_faa = f"{OUTPUT_DIR}/{{genome}}/pharokka/phanotate.faa",
        pht_ffn = f"{OUTPUT_DIR}/{{genome}}/pharokka/phanotate.ffn",
        agn_gff = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_aragorn.gff",
        agn_txt = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_aragorn.txt",
        tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_cds_final_merged_output.tsv",
        cds_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_cds_functions.tsv",
        seq_info_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_length_gc_cds_density.tsv",
        mcd_txt = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_minced_spacers.txt",
        mcd_gff = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_minced.gff",
        mash_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka_top_hits_mash_inphared.tsv",
        gbk = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.gbk",
        gff = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.gff",
        tbl = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.tbl",
        terL_faa = f"{OUTPUT_DIR}/{{genome}}/pharokka/terL.faa",
        terL_ffn = f"{OUTPUT_DIR}/{{genome}}/pharokka/terL.ffn",
        card_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/top_hits_card.tsv",
        vfdb_tsv = f"{OUTPUT_DIR}/{{genome}}/pharokka/top_hits_vfdb.tsv",
        trna_gff = f"{OUTPUT_DIR}/{{genome}}/pharokka/trnascan_out.gff",
        trna_sec = f"{OUTPUT_DIR}/{{genome}}/pharokka/trnascan_out.sec",
    threads:
        config["threads"]["pharokka"],
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/pharokka/pharokka.log",
        errout = f"{LOG_DIR}/pharokka/{{genome}}.log",
    conda:
        f"{ENV_DIR}/pharokka.yaml",
    shell:
        """
        echo -e "\033[1;36m[Phantom] START | pharokka | {wildcards.genome} | Starting Pharokka for {wildcards.genome}...\033[0m"

        mkdir -p {output.outdir}
        pharokka run \
        -i {input.genome} \
        -o {output.outdir} \
        -f \
        -d {input.db} \
        -t {threads} \
        1> {log.stdout} \
        2> {log.errout}
        
        echo -e "\033[1;36m[Phantom] COMPLETE | pharokka | {wildcards.genome} | Pharokka Complete for {wildcards.genome}\033[0m"
        """

rule pharokka_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/pharokka", genome=GENOMES),

rule install_phold:
    output:
        db = directory(config["database"]["phold"]),
    threads:
        config["threads"]["phold"],
    log:
        errout = f"{LOG_DIR}/phold/install_databases.log",
    conda:
        f"{ENV_DIR}/phold.yaml",
    shell:
        """
        echo -e "\033[1;36m[Phantom] START | phold | database | Installing Phold Database...\033[0m"

        mkdir -p {output.db}
        phold install \
        -d {output.db} \
        2> {log.errout} 

        echo -e "\033[1;36m[Phantom] Complete | phold | database | Phold Database Installed\033[0m"
        """

rule phold:
    input:
        gbk = rules.pharokka.output.gbk,
        db = rules.install_phold.output.db,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/phold"),
        struct = f"{OUTPUT_DIR}/{{genome}}/phold/phold_3di.fasta",
        aa = f"{OUTPUT_DIR}/{{genome}}/phold/phold_aa.fasta",
        all_cds = f"{OUTPUT_DIR}/{{genome}}/phold/phold_all_cds_functions.tsv",
        per_cds = f"{OUTPUT_DIR}/{{genome}}/phold/phold_per_cds_predictions.tsv",
        struct_all_prob = f"{OUTPUT_DIR}/{{genome}}/phold/phold_prostT5_3di_all_probabilities.json",
        struct_mean_prob = f"{OUTPUT_DIR}/{{genome}}/phold/phold_prostT5_3di_mean_probabilities.csv",
        gbk = f"{OUTPUT_DIR}/{{genome}}/phold/phold.gbk",
    threads:
        config["threads"]["phold"],
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/phold/phold.log",
        errout = f"{LOG_DIR}/phold/{{genome}}.log",
    conda:
        f"{ENV_DIR}/phold.yaml",
    shell:
        """
        echo -e "\033[1;36m[Phantom] START | phold | {wildcards.genome} | Starting Phold for {wildcards.genome}...\033[0m"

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
        
        echo -e "\033[1;36m[Phantom] COMPLETE | phold | {wildcards.genome} | Phold Complete for {wildcards.genome}\033[0m"
        """

rule phold_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/phold", genome=GENOMES),

rule install_phynteny:
    output:
        db = directory(config["database"]["phynteny"]),
    threads:
        config["threads"]["phynteny"],
    log:
        errout = f"{LOG_DIR}/phynteny/install_databases.log",
    conda:
        f"{ENV_DIR}/phynteny.yaml",
    params:
        outdir = subpath(output.db, parent=True),
    shell:
        """
        echo -e "\033[1;36m[Phantom] START | phynteny | database | Installing Phynteny Database...\033[0m"

        mkdir -p {params.outdir}
        install_models \
        -o {params.outdir} \
        2> {log.errout}
        
        echo -e "\033[1;36m[Phantom] COMPLETE | phynteny | database | Phynteny Database Installed\033[0m"
        """

rule phynteny:
    input:
        gbk = rules.phold.output.gbk,
        db = rules.install_phynteny.output.db,
    output:
        outdir = directory(f"{OUTPUT_DIR}/{{genome}}/phynteny"),
        fasta = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.fasta",
        gbk = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.gbk",
        tsv = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.tsv",
    threads:
        config["threads"]["phynteny"],
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/phynteny/phynteny.log",
        errout = f"{LOG_DIR}/phynteny/{{genome}}.log",
    conda:
        f"{ENV_DIR}/phynteny.yaml",
    shell:
        """
        echo -e "\033[1;36m[Phantom] START | phynteny | {wildcards.genome} | Starting Phynteny for {wildcards.genome}...\033[0m"

        mkdir -p {output.outdir}
        phynteny_transformer \
        {input.gbk} \
        -o {output.outdir} \
        -m {input.db} \
        -f \
        1> {log.stdout} \
        2> {log.errout}
        
        echo -e "\033[1;36m[Phantom] END | phynteny | {wildcards.genome} | Phynteny Complete for {wildcards.genome}\033[0m"
        """

rule phynteny_all:
    input:
        expand(f"{OUTPUT_DIR}/{{genome}}/phynteny", genome=GENOMES)