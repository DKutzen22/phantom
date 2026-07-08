
rule pharokka:
    input:
        genome = "workflow/data/genomes/{genome}.fasta"
    output:
        outdir = directory("results/annotation/{genome}")
    params:
        db = config["databases"]["pharokka"]
    threads:
        config["threads"]["pharokka"]
    log:
        "workflow/logs/pharokka/{genome}.log"
    conda:
        "envs/annotation.yaml"
    shell:
        """
        mkdir -p {output.outdir}
        pharokka run \
        -i {input.genome} \
        -o {output.outdir} \
        -f \
        -d {params.db} \
        -t {threads}
        > {log} 2>&1
        """
