import json
import subprocess
import sys
from pathlib import Path
import pytest
from phantom.workflow.scripts.generate_manifest import generate_manifest

def test_generate_manifest(tmp_path):
    sample_dir = tmp_path / "test_phage"
    sample_dir.mkdir(parents=True)
    manifest_out = sample_dir / "pharos_manifest.json"

    # Create dummy artifacts
    (sample_dir / "pharokka").mkdir()
    (sample_dir / "pharokka" / "pharokka_cds_final_merged_output.tsv").write_text(
        "gene\tlocus_tag\tproduct\n1\tcds1\tterminase\n2\tcds2\thypothetical protein\n"
    )

    (sample_dir / "seqkit").mkdir()
    (sample_dir / "seqkit" / "seqkit.tsv").write_text(
        "file\tformat\ttype\tnum_seqs\tsum_len\tmin_len\tavg_len\tmax_len\tGC\n"
        "genome.fasta\tFASTA\tDNA\t1\t45000\t45000\t45000\t45000\t50.5\n"
    )

    generate_manifest(
        sample_id="test_phage",
        run_dir=str(sample_dir),
        output_path=str(manifest_out)
    )

    assert manifest_out.exists()
    data = json.loads(manifest_out.read_text())
    assert data["sample_id"] == "test_phage"
    assert data["pipeline_status"] == "SUCCESS"
    assert data["summary_metrics"]["total_length"] == 45000
    assert data["summary_metrics"]["gc_content"] == 50.5
    assert data["summary_metrics"]["total_cds"] == 2
    assert data["summary_metrics"]["functional_assignments"] == 1
    assert "pharokka_tsv" in data["artifacts"]

def test_workflow_dag_dry_run(tmp_path):
    """
    Integration dry-run test: executes Snakemake on a fixture FASTA
    to verify DAG topology, wildcard resolution, and absence of AmbiguousRuleException.
    """
    in_dir = tmp_path / "input"
    out_dir = tmp_path / "output"
    in_dir.mkdir()
    out_dir.mkdir()

    fasta = in_dir / "fixture_phage.fasta"
    fasta.write_text(">fixture_phage\nATGCGATCGATCGATCGATCGATC\n")

    cmd = [
        sys.executable, "-m", "phantom.UI.cli",
        "-i", str(fasta),
        "-o", str(out_dir),
        "-t", "2",
        "-d", "cpu",
        "-n",
        "--quiet"
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"Dry-run failed with:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}"
    assert (out_dir / "run_config.json").exists()
