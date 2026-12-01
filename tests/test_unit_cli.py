import argparse
import json
import sys
from pathlib import Path
import pytest
from phantom.UI.cli import (
    add_arguments,
    should_suppress_animation,
    resolve_inputs_and_samples,
    resolve_target_program,
    prepare_run_config,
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


def test_prepare_run_config_preserves_genemarks(tmp_path):
    custom_cfg = tmp_path / "custom.yaml"
    custom_cfg.write_text(
        "settings:\n"
        "  genemarks:\n"
        "    enabled: true\n"
        "    mode: gms\n"
    )
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()

    parser = argparse.ArgumentParser()
    add_arguments(parser)
    args = parser.parse_args([
        "-i", str(in_dir),
        "-o", str(out_dir),
        "-c", str(custom_cfg),
        "-t", "6",
        "-p", "genemarks",
    ])
    target_prog = resolve_target_program(args)
    assert target_prog == "genemarks"

    run_cfg_path = prepare_run_config(args, in_dir, out_dir, ["phage1"], target_prog)
    data = json.loads(run_cfg_path.read_text())
    assert data["settings"]["genemarks"]["enabled"] is True
    assert data["settings"]["genemarks"]["mode"] == "gms"
    assert data["threads"]["genemarks"] == 6
    assert data["target_program"] == "genemarks"
