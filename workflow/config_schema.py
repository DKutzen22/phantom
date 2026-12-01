"""
phantom/workflow/config_schema.py
Strict configuration schema and validation for PHANTOM.
"""
from pathlib import Path
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class ThreadAllocation(BaseModel):
    """Per-tool CPU thread allocations."""

    pharokka: int = Field(default=2, ge=1)
    phold: int = Field(default=2, ge=1)
    phynteny: int = Field(default=2, ge=1)
    defense_finder: int = Field(default=2, ge=1)
    checkv: int = Field(default=2, ge=1)
    viral_verify: int = Field(default=2, ge=1)
    genemarks: int = Field(default=2, ge=1)


class DirectoryConfig(BaseModel):
    input_dir: str = Field(description="Directory containing FASTA inputs or staged single fasta")
    output_dir: str = Field(description="Destination directory for pipeline artifacts")
    logs_dir: str = Field(default="logs")
    environments_dir: str = Field(default="envs")


class DatabaseConfig(BaseModel):
    pharokka: str = Field(default="workflow/databases/pharokka")
    phold: str = Field(default="workflow/databases/phold")
    phynteny: str = Field(default="workflow/databases/phynteny/models")
    defense_finder: str = Field(default="workflow/databases/defense_finder")
    checkv: str = Field(default="workflow/databases/checkv/checkv-db-v1.5")
    viral_verify: str = Field(default="workflow/databases/viral_verify/nbc_hmms.hmm.gz")


class PharokkaSettings(BaseModel):
    gene_predictor: Literal["phanotate", "prodigal"] = "phanotate"
    genetic_code: int = Field(default=11, ge=1, le=25)
    evalue: float = Field(default=1e-5, gt=0.0)
    meta_mode: bool = False
    split: bool = False
    terminase_strand: Literal["pos", "neg", "none"] = "pos"


class PholdSettings(BaseModel):
    evalue: float = Field(default=1e-3, gt=0.0)
    bitscore: float = Field(default=50.0, ge=0.0)
    sensitivity: float = Field(default=0.6, gt=0.0, le=1.0)
    device: Literal["cpu", "cuda", "auto"] = "auto"


class PhyntenySettings(BaseModel):
    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    device: Literal["cpu", "cuda", "auto"] = "auto"


class SafetySettings(BaseModel):
    bacphlip: bool = True
    defense_finder: bool = True


class QCSettings(BaseModel):
    checkv: bool = True
    viral_verify: bool = True
    seqkit: bool = True


class GeneMarkSSettings(BaseModel):
    """Configuration for optional GeneMarkS / GeneMarkS-2 gene calling."""

    enabled: bool = False
    mode: Literal["gms2", "gmsn", "gms"] = "gms2"


class BiologicalSettings(BaseModel):
    pharokka: PharokkaSettings = Field(default_factory=PharokkaSettings)
    phold: PholdSettings = Field(default_factory=PholdSettings)
    phynteny: PhyntenySettings = Field(default_factory=PhyntenySettings)
    safety: SafetySettings = Field(default_factory=SafetySettings)
    qc: QCSettings = Field(default_factory=QCSettings)
    genemarks: GeneMarkSSettings = Field(default_factory=GeneMarkSSettings)


class NCBIConfig(BaseModel):
    email: str = Field(default="")
    api_key: str = Field(default="")


class PipelineConfig(BaseModel):
    sample_ids: List[str] = Field(description="Sample/isolate wildcards to execute")
    directories: DirectoryConfig
    threads: ThreadAllocation = Field(default_factory=ThreadAllocation)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    ncbi: NCBIConfig = Field(default_factory=NCBIConfig)
    settings: BiologicalSettings = Field(default_factory=BiologicalSettings)
    target_program: Literal["all", "pharokka", "phold", "phynteny", "qc", "safety", "genemarks"] = "all"
    device: Literal["cpu", "cuda", "auto"] = "auto"

    @model_validator(mode="after")
    def resolve_devices(self) -> "PipelineConfig":
        """Cascade root device setting down to individual tools if set to non-auto."""
        if self.device in ("cpu", "cuda"):
            self.settings.phold.device = self.device
            self.settings.phynteny.device = self.device
        return self
