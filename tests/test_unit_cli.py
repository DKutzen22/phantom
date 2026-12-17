import argparse
import json
import sys
from pathlib import Path
import pytest
from phantom.UI.cli import (
    add_arguments,
    build_db_parser,
    build_snakemake_command,
    prepare_run_config,
    resolve_inputs_and_samples,
    resolve_target_program,
    run_db_command,
    run_schema_command,
    should_suppress_animation,
)
from phantom.workflow.scripts.db_installer import DEFAULT_DB_BASE_URL


def test_cli_argument_parsing():
    parser = argparse.ArgumentParser()
    add_arguments(parser)
    args = parser.parse_args([
        "-i", "/path/to/my_phage.fasta",
        "-o", "/path/to/output",
        "-t", "8",
        "-d", "cuda",
        "-p", "phold",
        "--quiet",
        "-n",
    ])
    assert args.input == ["/path/to/my_phage.fasta"]
    assert args.output_dir == "/path/to/output"
    assert args.threads == 8
    assert args.device == "cuda"
    assert args.program == "phold"
    assert args.quiet is True
    assert args.dry_run is True


@pytest.mark.parametrize("isatty,quiet,env_key,expected", [
    (False, False, None, True),
    (True, False, None, False),
    (True, True, None, True),
    (True, False, "PHAROS_RUN", True),
])
def test_should_suppress_animation(monkeypatch, make_cli_args, isatty, quiet, env_key, expected):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: isatty)
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("PHAROS_RUN", raising=False)
    if env_key:
        monkeypatch.setenv(env_key, "1")
    args = make_cli_args(quiet=quiet)
    assert should_suppress_animation(args) is expected


@pytest.mark.parametrize("overrides,expected", [
    ({"program": "pharokka"}, "pharokka"),
    ({"program": "phold_phynteny"}, "phold_phynteny"),
    ({"phynteny": True}, "phynteny"),
    ({"phold": True}, "phold"),
    ({}, "all"),
])
def test_resolve_target_program(make_cli_args, overrides, expected):
    assert resolve_target_program(make_cli_args(**overrides)) == expected


def test_resolve_inputs_and_samples(tmp_path, make_cli_args):
    f = tmp_path / "phage_sample.fasta"
    f.write_text(">phage\nATGC")

    input_dir, samples = resolve_inputs_and_samples(make_cli_args(input=[str(f)]))
    assert samples == ["phage_sample"]
    assert input_dir == tmp_path


def test_prepare_run_config_and_build_snakemake_command(tmp_path, make_cli_args):
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()
    args = make_cli_args(threads=4, device="cpu", program="phold_phynteny", dry_run=True, quiet=True)
    cfg_path = prepare_run_config(args, in_dir, out_dir, ["p1"], "phold_phynteny")
    cfg_data = json.loads(cfg_path.read_text())
    assert cfg_data["target_program"] == "phold_phynteny"

    cmd = build_snakemake_command(args, ["--unlock"], cfg_path, out_dir, ["p1"], "phold_phynteny")
    assert "--cores=4" in cmd
    assert "--dry-run" in cmd
    assert "--unlock" in cmd
    assert str(out_dir / "p1" / "phold_phynteny") in cmd


def test_run_schema_command(tmp_path):
    out_file = tmp_path / "schema.json"
    rc = run_schema_command(["-o", str(out_file)])
    assert rc == 0
    schema = json.loads(out_file.read_text())
    assert "properties" in schema
    assert "settings" in schema["properties"]


def test_db_install_cli_parsing_and_dispatch(tmp_path, monkeypatch):
    parser = build_db_parser()
    args = parser.parse_args([
        "install",
        "--db-dir", str(tmp_path),
        "--db-version", "v1.0.0",
        "--db-base-url", DEFAULT_DB_BASE_URL,
        "--force",
        "--quiet",
    ])
    assert args.db_action == "install"
    assert args.db_dir == str(tmp_path)
    assert args.db_version == "v1.0.0"
    assert args.force is True
    assert args.quiet is True

    called = {}

    def fake_install_databases(**kwargs):
        called.update(kwargs)
        return tmp_path / "v1.0.0"

    monkeypatch.setattr("phantom.workflow.scripts.db_installer.install_databases", fake_install_databases)
    rc = run_db_command([
        "install",
        "--db-dir", str(tmp_path),
        "--db-version", "v1.0.0",
        "--quiet",
    ])
    assert rc == 0
    assert called["db_dir"] == str(tmp_path)
    assert called["db_version"] == "v1.0.0"
    assert called["quiet"] is True
