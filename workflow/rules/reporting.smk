"""
HTML report generation rules using Quarto.
"""

# Render a per-sample HTML annotation summary from Pharokka, Phold, and Phynteny TSV outputs
rule render_annotation_report:
    input:
        pharokka_tsv = rules.pharokka.output.tsv,
        phold_tsv = rules.phold.output.per_cds,
        phynteny_tsv = rules.phynteny.output.tsv,
        qmd = "workflow/reports/phage_annotation_draft.qmd",
    output:
        html = f"{OUTPUT_DIR}/{{genome}}.html",
    log:
        stdout = f"{OUTPUT_DIR}/{{genome}}/reporting/reporting.log",
        errout = f"{LOG_DIR}/reporting/{{genome}}.log",
    conda:
        f"{ENV_DIR}/quarto.yaml",
    shell:
        r"""
        python -m workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event start {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        mkdir -p "$(dirname "{output.html}")"

        quarto render "{input.qmd}" \
          --to html \
          --output "{output.html}" \
          -P genome_id:{wildcards.genome} \
          -P "pharokka_tsv:{input.pharokka_tsv}" \
          -P "phold_tsv:{input.phold_tsv}" \
          -P "phynteny_tsv:{input.phynteny_tsv}" \
          > "{log.stdout}" 2> "{log.errout}"

        python -m workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete {rule} {wildcards.genome} {OUTPUT_DIR}/{wildcards.genome} 2>/dev/null || true
        """