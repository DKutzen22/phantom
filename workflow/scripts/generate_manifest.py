"""
Pharos bundle manifest generator for PHANTOM.

Inspects a sample's output directory for completed annotation, QC, and safety
artifacts, extracts summary metrics, and writes `pharos_manifest.json`.
"""
import sys
import json
import time
import argparse
from pathlib import Path

def generate_manifest(sample_id: str, run_dir: str, output_path: str):
    """
    Discover available pipeline artifacts and write `pharos_manifest.json`.

    Resolves preferred artifact paths (e.g., `phold/phold.gbk` over
    `pharokka/pharokka.gbk`), parses summary metrics from `seqkit.tsv`,
    `pharokka_cds_final_merged_output.tsv`, and `defense_finder_systems.tsv`
    when present, and serializes the v1.0 manifest JSON.
    """
    dir_path = Path(run_dir)
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    # Check for expected artifact paths relative to sample dir
    artifacts = {}
    
    candidates = {
        "genbank_final": ["phold/phold.gbk", "pharokka/pharokka.gbk"],
        "cds_annotations": ["phold/phold_per_cds_predictions.tsv", "pharokka/pharokka_cds_final_merged_output.tsv"],
        "pharokka_tsv": ["pharokka/pharokka_cds_final_merged_output.tsv"],
        "phold_tsv": ["phold/phold_per_cds_predictions.tsv"],
        "phynteny_tsv": ["phynteny/phynteny.tsv"],
        "qc_summary": ["seqkit/seqkit.tsv"],
        "checkv_quality": ["checkv/quality_summary.tsv"],
        "checkv_summary": ["checkv/completeness.tsv"],
        "defense_systems": ["defense_finder/defense_finder_systems.tsv"],
        "defense_genes": ["defense_finder/defense_finder_genes.tsv"],
    }

    for key, rel_paths in candidates.items():
        for rp in rel_paths:
            if (dir_path / rp).exists():
                artifacts[key] = rp
                break

    # Dynamic globbed outputs for bacphlip, viral_verify, and html report
    bacphlip_files = sorted((dir_path / "bacphlip").glob("*.bacphlip")) if (dir_path / "bacphlip").is_dir() else []
    if bacphlip_files:
        artifacts["bacphlip"] = f"bacphlip/{bacphlip_files[0].name}"

    vv_files = sorted((dir_path / "viral_verify").glob("*_result_table.csv")) if (dir_path / "viral_verify").is_dir() else []
    if vv_files:
        artifacts["viral_verify"] = f"viral_verify/{vv_files[0].name}"

    html_report = dir_path.parent / f"{sample_id}.html"
    if html_report.exists():
        artifacts["html_report"] = f"../{sample_id}.html"

    # Extract basic summary metrics if available
    total_length = 0
    gc_content = 0.0
    total_cds = 0
    functional_assignments = 0
    defense_systems_count = 0

    seqkit_tsv = dir_path / "seqkit" / "seqkit.tsv"
    if seqkit_tsv.exists():
        try:
            with open(seqkit_tsv, "r", encoding="utf-8") as f:
                lines = [l.strip().split("\t") for l in f if l.strip()]
                if len(lines) >= 2:
                    header = lines[0]
                    vals = lines[1]
                    hmap = {h: v for h, v in zip(header, vals)}
                    if "sum_len" in hmap:
                        total_length = int(hmap["sum_len"])
                    elif "length" in hmap:
                        total_length = int(hmap["length"])
                    if "AvgQual" in hmap and "GC(%)" in hmap:
                        gc_content = float(hmap["GC(%)"])
                    elif "GC" in hmap:
                        gc_content = float(hmap["GC"])
        except Exception:
            pass

    # Check pharokka / phold CDS metrics
    pharokka_tsv = dir_path / "pharokka" / "pharokka_cds_final_merged_output.tsv"
    if pharokka_tsv.exists():
        try:
            with open(pharokka_tsv, "r", encoding="utf-8") as f:
                header = next(f, None)
                for line in f:
                    if line.strip():
                        total_cds += 1
                        parts = line.split("\t")
                        if len(parts) > 2 and parts[2].strip() not in ("hypothetical protein", "unknown function", ""):
                            functional_assignments += 1
        except Exception:
            pass

    defense_tsv = dir_path / "defense_finder" / "defense_finder_systems.tsv"
    if defense_tsv.exists():
        try:
            with open(defense_tsv, "r", encoding="utf-8") as f:
                lines = [l for l in f if l.strip()]
                defense_systems_count = max(0, len(lines) - 1)
        except Exception:
            pass

    manifest = {
        "version": "1.1",
        "sample_id": sample_id,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "pipeline_status": "completed",
        "completed_tools": sorted(artifacts.keys()),
        "artifacts": artifacts,
        "summary_metrics": {
            "total_length": total_length,
            "gc_content": gc_content,
            "total_cds": total_cds,
            "functional_assignments": functional_assignments,
            "defense_systems_count": defense_systems_count
        }
    }

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

def main():
    """Parse CLI arguments and generate the Pharos manifest JSON file."""
    parser = argparse.ArgumentParser(description="Generate Pharos bundle manifest")
    parser.add_argument("--sample-id", required=True)
    parser.add_argument("--dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    generate_manifest(args.sample_id, args.dir, args.output)

if __name__ == "__main__":
    main()
