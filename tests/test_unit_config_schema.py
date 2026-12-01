import pytest
from pydantic import ValidationError
from phantom.workflow.config_schema import (
    PipelineConfig,
    ThreadAllocation,
    DirectoryConfig,
    DatabaseConfig,
    BiologicalSettings,
)

def test_pipeline_config_defaults():
    cfg = PipelineConfig(
        sample_ids=["phage1"],
        directories=DirectoryConfig(input_dir="/tmp/in", output_dir="/tmp/out")
    )
    assert cfg.sample_ids == ["phage1"]
    assert cfg.directories.input_dir == "/tmp/in"
    assert cfg.directories.output_dir == "/tmp/out"
    assert cfg.threads.pharokka == 2
    assert cfg.settings.pharokka.gene_predictor == "phanotate"
    assert cfg.device == "auto"
    assert cfg.settings.phold.device == "auto"

def test_pipeline_config_device_cascade():
    cfg = PipelineConfig(
        sample_ids=["phage1"],
        directories=DirectoryConfig(input_dir="/tmp/in", output_dir="/tmp/out"),
        device="cuda"
    )
    assert cfg.device == "cuda"
    assert cfg.settings.phold.device == "cuda"
    assert cfg.settings.phynteny.device == "cuda"

    cfg_cpu = PipelineConfig(
        sample_ids=["phage1"],
        directories=DirectoryConfig(input_dir="/tmp/in", output_dir="/tmp/out"),
        device="cpu"
    )
    assert cfg_cpu.device == "cpu"
    assert cfg_cpu.settings.phold.device == "cpu"
    assert cfg_cpu.settings.phynteny.device == "cpu"

def test_thread_allocation_validation():
    with pytest.raises(ValidationError):
        ThreadAllocation(pharokka=0)

    alloc = ThreadAllocation(pharokka=8, phold=4)
    assert alloc.pharokka == 8
    assert alloc.phold == 4

def test_pharokka_settings_validation():
    with pytest.raises(ValidationError):
        BiologicalSettings(pharokka={"gene_predictor": "invalid_predictor"})

    with pytest.raises(ValidationError):
        BiologicalSettings(pharokka={"genetic_code": 99})


def test_genemarks_config_schema():
    cfg = PipelineConfig(
        sample_ids=["phage1"],
        directories=DirectoryConfig(input_dir="/tmp/in", output_dir="/tmp/out"),
        target_program="genemarks",
    )
    assert cfg.threads.genemarks == 2
    assert cfg.settings.genemarks.enabled is False
    assert cfg.settings.genemarks.mode == "gms2"
    assert cfg.target_program == "genemarks"

    with pytest.raises(ValidationError):
        ThreadAllocation(genemarks=0)

    with pytest.raises(ValidationError):
        BiologicalSettings(genemarks={"mode": "invalid_mode"})
