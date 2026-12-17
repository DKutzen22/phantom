import types
import pytest
from phantom.workflow.config_schema import DirectoryConfig, PipelineConfig


@pytest.fixture
def make_cli_args():
    """Factory for lightweight CLI namespace objects matching UI.cli.add_arguments."""
    def _make(**overrides):
        defaults = dict(
            input=None,
            output_dir="Output",
            configfile=None,
            threads=4,
            device="auto",
            program=None,
            executor="local",
            profile=None,
            dry_run=False,
            quiet=False,
            no_logo=False,
            no_banner=False,
            verbose=False,
            gb_fasta=False,
            gb_gbk=False,
            pharokka=False,
            phold=False,
            phynteny=False,
        )
        defaults.update(overrides)
        return types.SimpleNamespace(**defaults)
    return _make


@pytest.fixture
def make_pipeline_config():
    """Factory for valid PipelineConfig instances."""
    def _make(**overrides):
        defaults = dict(
            sample_ids=["phage1"],
            directories=DirectoryConfig(input_dir="/tmp/in", output_dir="/tmp/out"),
        )
        defaults.update(overrides)
        return PipelineConfig(**defaults)
    return _make
