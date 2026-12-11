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
    assert cfg.database.db_dir == "workflow/databases"
    assert cfg.database.db_version == "v1.0.0"
    assert cfg.database.db_base_url == "https://db.kutzen.org/phantom"
    assert cfg.database.pharokka == "workflow/databases/v1.0.0/pharokka"
    assert cfg.database.phold == "workflow/databases/v1.0.0/phold"
    assert cfg.database.phynteny == "workflow/databases/v1.0.0/phynteny"


def test_database_config_version_resolution():
    db_cfg = DatabaseConfig(db_dir="/data/phantom_db", db_version="1.2.0")
    assert db_cfg.db_version == "v1.2.0"
    assert db_cfg.pharokka == "/data/phantom_db/v1.2.0/pharokka"
    assert db_cfg.phold == "/data/phantom_db/v1.2.0/phold"
    assert db_cfg.phynteny == "/data/phantom_db/v1.2.0/phynteny"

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
