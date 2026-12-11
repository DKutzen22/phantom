import argparse
import json
import sys
from pathlib import Path
import pytest
from phantom.UI.cli import (
    add_arguments,
    build_db_parser,
    should_suppress_animation,
    resolve_inputs_and_samples,
    resolve_target_program,
    prepare_run_config,
    run_db_command,
)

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
        "-n"
    ])
    assert args.input == ["/path/to/my_phage.fasta"]
    assert args.output_dir == "/path/to/output"
    assert args.threads == 8
    assert args.device == "cuda"
    assert args.program == "phold"
    assert args.quiet is True
    assert args.dry_run is True

def test_should_suppress_animation(monkeypatch):
    class Args:
        quiet = False
        no_logo = False
        no_banner = False

    args = Args()
    monkeypatch.setattr(sys.stdout, "isatty", lambda: False)
    assert should_suppress_animation(args) is True

    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    assert should_suppress_animation(args) is False

    args.quiet = True
    assert should_suppress_animation(args) is True

def test_resolve_target_program():
    class Args:
        program = "pharokka"
        phynteny = False
        phold = False
        pharokka = False
        gb_fasta = False
        gb_gbk = False

    assert resolve_target_program(Args()) == "pharokka"

    Args.program = None
    Args.phynteny = True
    assert resolve_target_program(Args()) == "phynteny"

    Args.phynteny = False
    Args.phold = True
    assert resolve_target_program(Args()) == "phold"

def test_resolve_inputs_and_samples(tmp_path):
    f = tmp_path / "phage_sample.fasta"
    f.write_text(">phage\nATGC")

    class Args:
        input = [str(f)]

    input_dir, samples = resolve_inputs_and_samples(Args())
    assert samples == ["phage_sample"]
    assert input_dir == tmp_path


def test_db_install_cli_parsing_and_dispatch(tmp_path, monkeypatch):
    parser = build_db_parser()
    args = parser.parse_args([
        "install",
        "--db-dir", str(tmp_path),
        "--db-version", "v1.0.0",
        "--db-base-url", "https://db.kutzen.org/phantom",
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
