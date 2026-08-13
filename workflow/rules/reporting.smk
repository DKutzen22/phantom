INPUT_DIR = config["input_dir"]
OUTPUT_DIR = config["output_dir"]
LOG_DIR = config["log_dir"]

rule render_annotation_report:
    input:
        pharokka_tsv = rules.pharokka.output.tsv,
        phold_tsv = rules.phold.output.tsv,
        phynteny_tsv = rules.phynteny.output.tsv,
        qmd = "workflow/reports/phage_annotation.qmd",
    output:
        html = f"{OUTPUT_DIR}/{{genome}}.html",
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/reporting/reporting.log",
        errout = f"{LOG_DIR}/reporting/{{genome}}.log",
    conda:
        ENV["quarto"],
    shell:
        r"""
        mkdir -p $(dirname {output.html})

        quarto render {input.qmd} \
          --to html \
          --output {output.html} \
          -P genome_id:{wildcards.genome} \
          -P pharokka_tsv:{input.pharokka} \
          -P phold_tsv:{input.phold} \
          -P phynteny_tsv:{input.phynteny} \
          > {log} 2>&1
        """