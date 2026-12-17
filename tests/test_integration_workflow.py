import json
import subprocess
import sys
from pathlib import Path
import pytest
from phantom.workflow.scripts.generate_manifest import generate_manifest
from phantom.workflow.scripts.emit_event import emit_event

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
    assert data["version"] == "1.1"
    assert data["sample_id"] == "test_phage"
    assert data["pipeline_status"] == "completed"
    assert data["summary_metrics"]["total_length"] == 45000
    assert data["summary_metrics"]["gc_content"] == 50.5
    assert data["summary_metrics"]["total_cds"] == 2
    assert data["summary_metrics"]["functional_assignments"] == 1
    assert "pharokka_tsv" in data["artifacts"]
    assert "pharokka_tsv" in data["completed_tools"]


def test_generate_manifest_v11_all_tools(tmp_path):
    sample_dir = tmp_path / "phage_v11"
    sample_dir.mkdir(parents=True)
    for sub, fname, content in [
        ("pharokka", "pharokka.gbk", "LOCUS phage_v11 100 bp\n//\n"),
        ("phold", "phold.gbk", "LOCUS phage_v11 100 bp\n//\n"),
        ("phold", "phold_per_cds_predictions.tsv", "cds_id\tproduct\n1\tportal\n"),
        ("phynteny", "phynteny.tsv", "cds_id\tfunction\n1\thead and packaging\n"),
        ("bacphlip", "phage_v11.fasta.bacphlip", "\tVirulent\tTemperate\nphage_v11\t0.1\t0.9\n"),
        ("viral_verify", "phage_v11_result_table.csv", "Contig name,Prediction,Score\nphage_v11,Virus,40\n"),
        ("checkv", "quality_summary.tsv", "contig_id\tcheckv_quality\nphage_v11\tComplete\n"),
        ("defense_finder", "defense_finder_systems.tsv", "sys_id\ttype\nS1\tRM\n"),
    ]:
        (sample_dir / sub).mkdir(parents=True, exist_ok=True)
        (sample_dir / sub / fname).write_text(content)
    (tmp_path / "phage_v11.html").write_text("<html></html>")

    manifest_out = sample_dir / "pharos_manifest.json"
    generate_manifest("phage_v11", str(sample_dir), str(manifest_out))
    data = json.loads(manifest_out.read_text())

    assert data["artifacts"]["genbank_final"] == "phold/phold.gbk"
    assert data["artifacts"]["bacphlip"] == "bacphlip/phage_v11.fasta.bacphlip"
    assert data["artifacts"]["viral_verify"] == "viral_verify/phage_v11_result_table.csv"
    assert data["artifacts"]["checkv_quality"] == "checkv/quality_summary.tsv"
    assert data["artifacts"]["html_report"] == "../phage_v11.html"
    assert data["summary_metrics"]["defense_systems_count"] == 1
    assert set(["bacphlip", "viral_verify", "phynteny_tsv", "html_report"]).issubset(data["completed_tools"])


@pytest.mark.parametrize("rule,status,expected_progress", [
    ("seqkit", "start", 0.01),
    ("pharokka", "complete", 0.30),
    ("bacphlip", "complete", 0.89),
    ("viral_verify", "complete", 0.97),
    ("render_annotation_report", "complete", 1.0),
    ("unknown_rule", "start", 0.0),
])
def test_emit_event_writes_jsonl(tmp_path, rule, status, expected_progress):
    emit_event(status, rule, "phage_e", str(tmp_path))
    lines = (tmp_path / "events.jsonl").read_text().strip().splitlines()
    assert len(lines) == 1
    ev = json.loads(lines[0])
    assert ev["rule"] == rule
    assert ev["status"] == status
    assert ev["progress"] == expected_progress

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
