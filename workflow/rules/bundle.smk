"""
Rules for emitting structured progress events and generating the Pharos manifest bundle.
"""
from pathlib import Path

def get_emit_event_cmd(status, rule, sample_id, outdir):
    """Build a shell command to emit a progress event, supporting both repo-local and installed package imports."""
    return f"python -m workflow.scripts.emit_event {status} {rule} {sample_id} {outdir} 2>/dev/null || python -m phantom.workflow.scripts.emit_event {status} {rule} {sample_id} {outdir} 2>/dev/null || true"

def get_bundle_inputs(wildcards):
    """Collect enabled annotation, QC, and safety outputs for pharos_bundle."""
    g = wildcards.genome
    inputs = {
        "pharokka_gbk": str(OUTPUT_DIR / g / "pharokka" / "pharokka.gbk"),
        "pharokka_tsv": str(OUTPUT_DIR / g / "pharokka" / "pharokka_cds_final_merged_output.tsv"),
        "phold_gbk": str(OUTPUT_DIR / g / "phold" / "phold.gbk"),
        "phold_per_cds": str(OUTPUT_DIR / g / "phold" / "phold_per_cds_predictions.tsv"),
        "phynteny_tsv": str(OUTPUT_DIR / g / "phynteny" / "phynteny.tsv"),
    }
    settings = config.get("settings", {})
    qc_cfg = settings.get("qc", {}) if isinstance(settings, dict) else {}
    safety_cfg = settings.get("safety", {}) if isinstance(settings, dict) else {}

    if qc_cfg.get("seqkit", True):
        inputs["seqkit_tsv"] = str(OUTPUT_DIR / g / "seqkit" / "seqkit.tsv")
    if qc_cfg.get("checkv", True):
        inputs["checkv_dir"] = str(OUTPUT_DIR / g / "checkv")
    if qc_cfg.get("viral_verify", True):
        inputs["viral_verify_dir"] = str(OUTPUT_DIR / g / "viral_verify")
    if safety_cfg.get("bacphlip", True):
        inputs["bacphlip_dir"] = str(OUTPUT_DIR / g / "bacphlip")
    if safety_cfg.get("defense_finder", True):
        inputs["defense_finder_dir"] = str(OUTPUT_DIR / g / "defense_finder")
    return inputs


# Aggregate required annotation and QC outputs into pharos_manifest.json and signal bundle completion
rule pharos_bundle:
    input:
        unpack(get_bundle_inputs),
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
