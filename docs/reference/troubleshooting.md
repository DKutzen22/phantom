---
title: Troubleshooting
description: Common issues and solutions for Snakemake locks, incomplete runs, Conda environments, offline ProstT5 caching, and Pharokka/MMseqs2 errors.
sidebar:
  label: Troubleshooting
  order: 3
---

## Inspecting Logs

When a run fails, `UI/cli.py` prints the last 20 lines of `most_recent_phantom_run.log` and points to the full log:

- **Latest Snakemake log**: `<output_dir>/logs/phantom_run/most_recent_phantom_run.log`
- **Historical Snakemake logs**: `<output_dir>/logs/phantom_run/phantom_run_<timestamp>.log`
- **Per-tool stderr logs**: `<output_dir>/logs/<tool>/<genome>.log`
- **Per-tool stdout logs**: `<output_dir>/<genome>/<tool>/<tool>.log`

---

## Snakemake Directory Locked

**Symptom**: `Error: Directory cannot be locked. Please make sure that no other Snakemake process is running on this directory.`

**Cause**: A previous `phantom` or `snakemake` process was killed (`SIGKILL` / `Ctrl+C` / SLURM timeout) before releasing `.snakemake/locks/`.

**Fix**: Forward `--unlock` through `phantom` using the exact same `-i` and `-o` flags (for example, from `~/.local/share/phantom`), then re-run:

```bash
phantom -i Input/289.fasta -o Output --unlock
phantom -i Input/289.fasta -o Output -t 4
```

---

## Incomplete Output Files After an Interrupted Run

**Symptom**: Snakemake reports incomplete output files from a crashed job.

**Fix**: The `local` and `slurm/config.v8+.yaml` profiles set `rerun-incomplete: true` by default. If you are using a custom profile without it, pass `--rerun-incomplete`:

```bash
phantom -i Input/289.fasta -o Output --rerun-incomplete
```

---

## Missing Core Databases (`pharokka`, `phold`, `phynteny`)

**Symptom**: `[ERROR] Pharokka database not found at '...'. Run 'phantom db install' first.` (or similar for `phold` / `phynteny`).

**Fix**:
1. Run `phantom db install` (or `phantom db install --db-dir /your/path` if using a custom `database.db_dir`).
2. Verify `database.db_dir` and `database.db_version` in your `-c` config file match where the bundle was installed.

---

## Conda / Mamba Environment & `snakemake` Not Found

**Symptom**: `Error: 'snakemake' executable not found. Please activate the correct Conda environment.`

**Fix**:
1. Activate `phantom_env`:
   ```bash
   conda activate phantom_env
   ```
2. Ensure `~/.local/bin` is on your `PATH` if you used `scripts/install_phantom.sh`.
3. If `mamba` is not installed and environment creation is slow, Snakemake falls back to `conda`. Installing `mamba` in base/Miniforge speeds up per-rule environment solving significantly.

---

## `transformers` / ProstT5 Offline Cache Errors in Phold

**Symptom**: `phold` fails with HuggingFace Hub connection errors or missing ProstT5 model files on an offline node.

**Cause**: `workflow/rules/annotation.smk` sets `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`, requiring the ProstT5 weights to be present inside `<db_dir>/<db_version>/phold/`.

**Fix**:
- Ensure the `phold/` directory was provisioned via `phantom db install` (which includes the pre-cached ProstT5 weights and padded Foldseek database).
- If the directory is corrupted or incomplete, re-install with:
  ```bash
  phantom db install --force
  ```

---

## Pharokka / MMseqs2 Failures

**Symptom**: `pharokka` fails with an MMseqs2 error or out-of-memory crash.

**Fix**:
- Check `<output_dir>/logs/pharokka/<genome>.log` and `<output_dir>/<genome>/pharokka/pharokka.log`.
- If running locally, `workflow/profiles/local/config.yaml` caps `default-resources` at `mem_mb=8000`. Increase memory in a custom profile or on SLURM (where `workflow/profiles/slurm/config.v8+.yaml` allocates `16000 MB` for `pharokka`).
- Ensure your input FASTA headers and filenames match the strict wildcard constraint `[a-zA-Z0-9_\.\-]+` (no spaces or slashes in sample filenames).

---

## Phold CUDA / GPU Fallback

**Symptom**: You passed `-d cuda`, but PyTorch cannot access a CUDA GPU on the current machine/node.

**Fix**:
- Use `-d auto` (default) so `get_phold_device_flag` probes `torch.cuda.is_available()` and automatically falls back to `--cpu` when no GPU is detected.
- In Apptainer/Singularity, remember to pass `--nv` (`apptainer run --nv ...`) so the container can see host NVIDIA GPUs.
- On SLURM, use `workflow/profiles/slurm/config.v8+.yaml`, which routes `phold` and `phynteny` to `slurm_partition: "gpu"` with `gpu: 1`.
