"""
Rules for emitting structured progress events and generating the Pharos manifest bundle.
"""
from pathlib import Path

def get_emit_event_cmd(status, rule, sample_id, outdir):
    """Build a shell command to emit a progress event, supporting both repo-local and installed package imports."""
    return f"python -m workflow.scripts.emit_event {status} {rule} {sample_id} {outdir} 2>/dev/null || python -m phantom.workflow.scripts.emit_event {status} {rule} {sample_id} {outdir} 2>/dev/null || true"

# Aggregate required annotation and QC outputs into pharos_manifest.json and signal bundle completion
rule pharos_bundle:
    input:
        pharokka_gbk = str(OUTPUT_DIR / "{genome}" / "pharokka" / "pharokka.gbk"),
        pharokka_tsv = str(OUTPUT_DIR / "{genome}" / "pharokka" / "pharokka_cds_final_merged_output.tsv"),
        phold_gbk = str(OUTPUT_DIR / "{genome}" / "phold" / "phold.gbk"),
        phold_per_cds = str(OUTPUT_DIR / "{genome}" / "phold" / "phold_per_cds_predictions.tsv"),
        seqkit_tsv = str(OUTPUT_DIR / "{genome}" / "seqkit" / "seqkit.tsv"),
    output:
        manifest = str(OUTPUT_DIR / "{genome}" / "pharos_manifest.json")
    params:
        genome = "{genome}",
        outdir = str(OUTPUT_DIR / "{genome}")
    shell:
        """
        python -m workflow.scripts.generate_manifest \
            --sample-id {params.genome} \
            --dir {params.outdir} \
            --output {output.manifest} 2>/dev/null || \
        python -m phantom.workflow.scripts.generate_manifest \
            --sample-id {params.genome} \
            --dir {params.outdir} \
            --output {output.manifest}
        
        python -m workflow.scripts.emit_event complete pharos_bundle {params.genome} {params.outdir} 2>/dev/null || \
        python -m phantom.workflow.scripts.emit_event complete pharos_bundle {params.genome} {params.outdir} 2>/dev/null || true
        """
