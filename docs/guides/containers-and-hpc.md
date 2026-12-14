---
title: Containers & HPC
description: Run PHANTOM with Apptainer/Singularity containers, SLURM clusters, and Kubernetes in online or air-gapped HPC environments.
sidebar:
  label: Containers & HPC
  order: 4
---

PHANTOM is designed for reproducible execution on local workstations, institutional SLURM clusters, and Kubernetes, with first-class support for offline compute nodes.

## Apptainer / Singularity (`containers/phantom.def`)

The container definition at `containers/phantom.def` builds an all-in-one image from `mambaorg/micromamba:1.5.8-lunar` with a unified `phantom` Conda environment containing:

- `python=3.10`, `snakemake>=7.32.4`, `pydantic>=2.0.0`, `rich`, `pyyaml`
- `pharokka=1.10.1`, `mmseqs2=18.*`
- `phold=1.3.0`, `transformers>=4.38,<5`, `pytorch-gpu`
- `phynteny_transformer=0.1.3`
- `defense-finder=3.0.0`, `checkv=1.1.1`, `viralverify=1.1`, `seqkit>=2.5.0`

It also sets `PHANTOM_DB_DIR="/databases"`, `HF_HUB_OFFLINE=1`, and `TRANSFORMERS_OFFLINE=1` in `%environment`, and sets the `%runscript` entrypoint to `/opt/conda/envs/phantom/bin/phantom "$@"`.

### Building and Running the Image

```bash
# Build the Apptainer SIF image
apptainer build phantom.sif containers/phantom.def

# Run with GPU passthrough (--nv) and read-only database bind mount
apptainer run --nv \
  --bind workflow/databases:/databases:ro \
  phantom.sif -i Input/phage.fasta -o Output -t 8
```

:::tip[Bind-Mounting Shared Databases]
If your databases are installed at `/shared/phantom_db` on an HPC filesystem, point `database.db_dir` in a custom config file to `/databases` and bind-mount `/shared/phantom_db:/databases:ro` when invoking `apptainer run`.
:::

---

## SLURM Cluster Execution

PHANTOM includes two SLURM profiles under `workflow/profiles/slurm/`:

### 1. Snakemake 8+ / 7.32+ Profile (`workflow/profiles/slurm/config.v8+.yaml`)

Recommended for modern SLURM clusters with GPU partitions:
- `executor: slurm`, `jobs: 64`, `latency-wait: 60`, `retries: 2`, `rerun-incomplete: true`
- `apptainer-args: "--bind workflow/databases:workflow/databases:ro"`
- Default resources: `slurm_partition: "standard"`, `mem_mb: 8000`, `runtime: 120`, `threads: 4`
- Per-rule resource scaling (`set-resources`):
  - `pharokka`: `16000 MB`, `180 min`, `8 threads`
  - `phold`: `slurm_partition: "gpu"`, `gpu: 1`, `32000 MB`, `240 min`, `8 threads`
  - `phynteny`: `slurm_partition: "gpu"`, `gpu: 1`, `16000 MB`, `90 min`, `4 threads`
  - `checkv`: `16000 MB`, `60 min`, `8 threads`

### 2. Legacy SLURM Profile (`workflow/profiles/slurm/config.yaml`)

- `executor: slurm`, `jobs: 50`, `retries: 3`
- `singularity-args: "--bind workflow/databases:workflow/databases:ro"`
- Default resources: `slurm_partition: "standard"`, `slurm_account: "my_account"`, `mem_mb: 8000`, `runtime: 120`

### Submitting to SLURM

```bash
# Using the v8+ profile with GPU scaling
phantom -i Input/ -o Output -c custom_config.yaml \
  --profile workflow/profiles/slurm/config.v8+.yaml

# Or using the executor shorthand (-e slurm loads workflow/profiles/slurm/config.yaml)
phantom -i Input/ -o Output -e slurm
```

---

## Offline / Air-Gapped Compute Nodes

Compute nodes on HPC clusters often lack outbound internet access. PHANTOM supports fully offline execution:

1. **Pre-provision databases on a login or data-transfer node**:
   ```bash
   phantom db install --db-dir /shared/phantom_db --db-version v1.0.0
   ```
   The `phold/` directory in the bundle includes pre-cached ProstT5 weights and the padded Foldseek database.
2. **Pre-provision Snakemake-managed databases** (if running `checkv`, `defense_finder`, or `viral_verify` on offline nodes) by running those database rules once on a node with internet access:
   ```bash
   snakemake -s workflow/Snakefile --use-conda --cores 1 \
     checkv_database install_defense_finder viral_verify_database
   ```
3. **Offline Transformers Enforcement**: `workflow/rules/annotation.smk` explicitly sets `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1` before running `phold run`, ensuring HuggingFace never attempts network requests on compute nodes.

---

## Kubernetes Execution (`workflow/profiles/k8s/config.yaml`)

For Kubernetes clusters, use `-e k8s`:

```bash
phantom -i Input/ -o Output -e k8s
```

The default profile (`workflow/profiles/k8s/config.yaml`) configures:
- `executor: kubernetes`
- `jobs: 20`
- `container-image: "snakemake/snakemake:latest"`
- `k8s-namespace: "phantom-jobs"`
- `default-resources: mem_mb=8000`

### PersistentVolumeClaims (PVCs) & Volume Mounts

Because Kubernetes pods are ephemeral and Snakemake's Kubernetes executor spawns separate pods per job, store `Input/`, `Output/`, and `/databases` on shared `ReadWriteMany` (RWX) PersistentVolumeClaims (or object storage) so all worker pods can read inputs/databases and write outputs.

Example PVC and pod volume mount layout in the `phantom-jobs` namespace:

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: phantom-workspace-pvc
  namespace: phantom-jobs
spec:
  accessModes:
    - ReadWriteMany
  resources:
    requests:
      storage: 100Gi
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: phantom-db-pvc
  namespace: phantom-jobs
spec:
  accessModes:
    - ReadOnlyMany
  resources:
    requests:
      storage: 50Gi
```

Mount `Input/`, `Output/`, and `/databases` in your controller/worker pod spec:

```yaml
volumeMounts:
  - name: workspace
    mountPath: /workspace/Input
    subPath: Input
  - name: workspace
    mountPath: /workspace/Output
    subPath: Output
  - name: databases
    mountPath: /databases
    readOnly: true
volumes:
  - name: workspace
    persistentVolumeClaim:
      claimName: phantom-workspace-pvc
  - name: databases
    persistentVolumeClaim:
      claimName: phantom-db-pvc
```

Point `database.db_dir` (and `checkv` / `defense_finder` / `viral_verify` if pre-populated) in a custom `-c` config file to `/databases`:

```bash
phantom -i /workspace/Input -o /workspace/Output -c custom_k8s_config.yaml -e k8s
```
