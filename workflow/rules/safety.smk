rule bacphlip:
    input:
        genome = "Input/{genome}.fasta"
    output:
        outdir = directory("Output/{genome}/bacphlip"),
        input = "Output/{genome}/bacphlip/{genome}.fasta"
    log:
        "logs/bacphlip/{genome}.log"
    conda:
        ENV["bacphlip"]
    shell:
        """
        mkdir -p {output.outdir}
        cp {input.genome} {output.input}
        bacphlip \
        -i {output.input} \
        -f \
        2> {log}
        """