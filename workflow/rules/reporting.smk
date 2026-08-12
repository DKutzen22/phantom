INPUT_DIR = config["input_dir"]
OUTPUT_DIR = config["output_dir"]
LOG_DIR = config["log_dir"]

rule render_annotation_report:
    input:
        pharokka_tsv = "results/{sample}/pharokka/{sample}_cds_final_merged_output.tsv",
        pharokka_gff = "results/{sample}/pharokka/{sample}.gff",
        phold_tsv = "results/{sample}/phold/phold_per_cds_predictions.tsv",
        phynteny_tsv = "results/{sample}/phynteny/phynteny_predictions.tsv",
        qmd = "reports/phage_annotation_overview.qmd",
    output:
        html = "results/reports/samples/{sample}.html",
    log:
        "logs/reporting/{sample}.log",
    conda:
        "../envs/reporting.yaml"
    shell:
        r"""
        mkdir -p $(dirname {output.html})

        quarto render {input.qmd} \
          --to html \
          --output {output.html} \
          -P sample_id:{wildcards.sample} \
          -P pharokka_tsv:{input.pharokka} \
          -P phold_tsv:{input.phold} \
          -P phynteny_tsv:{input.phynteny} \
          -P pharokka_gff:{input.pharokka_gff} \
          > {log} 2>&1
        """