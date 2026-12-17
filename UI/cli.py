import sys
import subprocess
import argparse
import shutil
import time
import threading
import os
import json
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError

try:
    __version__ = version("phantom-pipeline")
except PackageNotFoundError:
    try:
        __version__ = version("phantom")
    except PackageNotFoundError:
        __version__ = "0.2.0-dev"

BASE_DIR = Path(__file__).resolve().parent.parent

def should_suppress_animation(args) -> bool:
    """
    Determines whether the ASCII logo animation should be suppressed.
    Suppressed if requested via flags, non-interactive tty, CI, or Pharos.
    """
    return (
        getattr(args, "quiet", False)
        or getattr(args, "no_logo", False)
        or getattr(args, "no_banner", False)
        or not sys.stdout.isatty()
        or os.environ.get("CI") is not None
        or os.environ.get("PHAROS_RUN") is not None
    )

def print_logo():
    """
    Prints the Phantom ASCII logo to the terminal.
    Uses a threaded delay to print characters sequentially for a visual animation effect.
    """
    logo = r"""
     ______  _                                 
    (_____ \| |                 _              
     _____) ) |__  _____ ____ _| |_ ___  ____  
    |  ____/|  _ \(____ |  _ (_   _) _ \|    \ 
    | |     | | | / ___ | | | || || |_| | | | |
    |_|     |_| |_\_____|_| |_| \__)___/|_|_|_|
                                           
    """
    time.sleep(0.5)
    for line in logo.strip("\n").split("\n"):
        for char in line:
            print(char, end="", flush=True)
            time.sleep(0.0025)
        print()
        sys.stdout.flush()
        time.sleep(0.25)
    time.sleep(1.0)

def get_minutes_seconds(duration):
    """
    Converts a raw duration in seconds into a tuple of minutes and seconds.
    """
    total_minutes = int(duration // 60)
    total_seconds = int(duration % 60)
    return total_minutes, total_seconds

def add_arguments(parser):
    """
    Configures the argparse options, flags, and help menus for the CLI wrapper.
    """
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"%(prog)s {__version__}"
    )

    # Input & Output flags
    parser.add_argument(
        "-i", "--input", "--phage-name",
        dest="input",
        nargs="+",
        help="Path to single FASTA file, directory containing FASTA files, or isolate name(s)."
    )
    parser.add_argument(
        "-o", "--output-dir",
        default="Output",
        help="Destination directory for pipeline artifacts (default: Output/)"
    )
    parser.add_argument(
        "-c", "--configfile",
        default=None,
        help="Path to custom config YAML/JSON overriding baseline config."
    )

    # Resource & Execution targets
    parser.add_argument(
        "-t", "--threads", "--cores",
        dest="threads",
        default=None,
        type=int,
        help="Integer CPU core limit for Snakemake execution (default: 4)"
    )
    parser.add_argument(
        "-d", "--device",
        choices=["auto", "cpu", "cuda"],
        default="auto",
        help="Acceleration device for deep-learning steps: auto, cpu, or cuda (default: auto)"
    )
    parser.add_argument(
        "-p", "--program",
        choices=["all", "pharokka", "phold", "phynteny", "qc", "safety", "phold_phynteny"],
        default=None,
        help="Specific sub-workflow target (default: all or phold_phynteny)"
    )
    parser.add_argument(
        "-e", "--executor",
        choices=["local", "slurm", "k8s"],
        default="local",
        help="Execution backend for Snakemake: 'local', 'slurm', or 'k8s' (default: local)"
    )
    parser.add_argument(
        "--profile",
        default=None,
        help="Custom Snakemake cluster profile path or profile name"
    )
    parser.add_argument(
        "-n", "--dry-run",
        action="store_true",
        help="Perform a dry run to see which steps will be executed without actually running them."
    )

    # Logging & Banner suppression
    parser.add_argument(
        "--quiet", "--no-logo", "--no-banner",
        action="store_true",
        dest="quiet",
        help="Suppress ASCII art animation and non-critical banner logs"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Emit full debug traces and unbuffered Snakemake outputs"
    )

    # Legacy sub-tool flags for backward compatibility
    parser.add_argument(
        "--gb-fasta",
        action="store_true",
        help="Deprecated: GenBank retrieval is handled natively in Pharos"
    )
    parser.add_argument(
        "--gb-gbk",
        action="store_true",
        help="Deprecated: GenBank retrieval is handled natively in Pharos"
    )
    parser.add_argument(
        "--pharokka",
        action="store_true",
        help="Run Pharokka"
    )
    parser.add_argument(
        "--phold",
        action="store_true",
        help="Run Phold"
    )
    parser.add_argument(
        "--phynteny",
        action="store_true",
        help="Run Phynteny"
    )


def build_db_parser() -> argparse.ArgumentParser:
    """Build the argument parser for `phantom db ...` subcommands."""
    db_parser = argparse.ArgumentParser(
        prog="phantom db",
        description="Manage PHANTOM reference databases."
    )
    subparsers = db_parser.add_subparsers(dest="db_action", required=True)

    install_parser = subparsers.add_parser(
        "install",
        help="Download, verify, and atomically install the PHANTOM database bundle."
    )
    install_parser.add_argument(
        "--db-dir",
        default=None,
        help="Target base directory for databases (default: from config.yaml or workflow/databases)"
    )
    install_parser.add_argument(
        "--db-version",
        default=None,
        help="Database bundle version tag, e.g. v1.0.0 (default: from config.yaml or v1.0.0)"
    )
    install_parser.add_argument(
        "--db-base-url",
        default=None,
        help="Mirror base URL (default: from config.yaml or https://db.kutzen.org/phantom)"
    )
    install_parser.add_argument(
        "-c", "--configfile",
        default=None,
        help="Optional custom YAML/JSON config file specifying database settings."
    )
    install_parser.add_argument(
        "-f", "--force",
        action="store_true",
        help="Re-download and atomically replace an existing database version."
    )
    install_parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output."
    )
    return db_parser


def _load_database_defaults(configfile: str | None = None) -> dict:
    """Load database settings from baseline config.yaml merged with optional configfile."""
    merged: dict = {}
    base_config_path = BASE_DIR / "workflow" / "config.yaml"
    if base_config_path.exists():
        import yaml
        with open(base_config_path, "r", encoding="utf-8") as f:
            merged = yaml.safe_load(f) or {}

    if configfile:
        custom_path = Path(configfile)
        if custom_path.exists():
            import yaml
            with open(custom_path, "r", encoding="utf-8") as f:
                custom = yaml.safe_load(f) or {}
            if isinstance(custom.get("database"), dict):
                merged.setdefault("database", {}).update(custom["database"])

    return merged.get("database", {}) if isinstance(merged.get("database"), dict) else {}


def run_db_command(argv: list[str]) -> int:
    """Execute `phantom db ...` subcommands and return an exit code."""
    try:
        from phantom.workflow.scripts.db_installer import (
            DEFAULT_DB_BASE_URL,
            DEFAULT_DB_DIR,
            DEFAULT_DB_VERSION,
            install_databases,
        )
    except ImportError:
        from workflow.scripts.db_installer import (
            DEFAULT_DB_BASE_URL,
            DEFAULT_DB_DIR,
            DEFAULT_DB_VERSION,
            install_databases,
        )

    parser = build_db_parser()
    args = parser.parse_args(argv)

    if args.db_action == "install":
        db_cfg = _load_database_defaults(args.configfile)
        db_dir = args.db_dir or db_cfg.get("db_dir", DEFAULT_DB_DIR)
        db_version = args.db_version or db_cfg.get("db_version", DEFAULT_DB_VERSION)
        db_base_url = args.db_base_url or db_cfg.get("db_base_url", DEFAULT_DB_BASE_URL)
        try:
            install_databases(
                db_dir=db_dir,
                db_version=db_version,
                db_base_url=db_base_url,
                force=args.force,
                quiet=args.quiet,
            )
            return 0
        except Exception as exc:
            print(f"[ERROR] Database installation failed: {exc}", file=sys.stderr)
            return 1

    return 1

def resolve_target_program(args) -> str:
    """
    Resolves the program target based on new or legacy flags.
    """
    if args.program:
        return args.program
    if args.phynteny:
        return "phynteny"
    elif args.phold:
        return "phold"
    elif args.pharokka:
        return "pharokka"
    elif args.gb_fasta or args.gb_gbk:
        print("[INFO] GenBank/NCBI retrieval has been deprecated in PHANTOM CLI as it is handled interactively in Pharos.")
        return "all"
    else:
        return "all"

def resolve_inputs_and_samples(args):
    """
    Resolves input_dir and sample_ids from args.input.
    Handles:
      - Single fasta file: extracts sample ID, staged or referenced.
      - Directory: discovers fasta files.
      - Legacy list of names (e.g., ['MN013074'] or ['MN013074,MN013075']): looks in default Input/ or stages.
    """
    sample_ids = []
    input_dir = None

    if not args.input:
        return Path(BASE_DIR / "Input").resolve(), []

    # If args.input is a list, check if it's a single item or multiple
    input_items = []
    for item in args.input:
        for sub_item in item.split(","):
            sub_item = sub_item.strip()
            if sub_item:
                input_items.append(sub_item)

    if len(input_items) == 1:
        path_candidate = Path(input_items[0])
        if path_candidate.is_file():
            # Single file provided
            input_dir = path_candidate.resolve().parent
            sample_ids = [path_candidate.stem]
            return input_dir, sample_ids
        elif path_candidate.is_dir():
            # Directory provided
            input_dir = path_candidate.resolve()
            for ext in ("*.fasta", "*.fa", "*.fna"):
                for f in input_dir.glob(ext):
                    sample_ids.append(f.stem)
            sample_ids = sorted(list(set(sample_ids)))
            return input_dir, sample_ids
        elif (Path.cwd() / path_candidate).is_file():
            res_path = (Path.cwd() / path_candidate).resolve()
            return res_path.parent, [res_path.stem]
        elif (Path.cwd() / path_candidate).is_dir():
            res_dir = (Path.cwd() / path_candidate).resolve()
            for ext in ("*.fasta", "*.fa", "*.fna"):
                for f in res_dir.glob(ext):
                    sample_ids.append(f.stem)
            sample_ids = sorted(list(set(sample_ids)))
            return res_dir, sample_ids
        else:
            # Could be a phage name in Input/ or GenBank accession
            sample_name = input_items[0]
            candidate_file = BASE_DIR / "Input" / f"{sample_name}.fasta"
            if candidate_file.exists():
                return Path(BASE_DIR / "Input").resolve(), [sample_name]
            else:
                # Still consider it a sample_id for retrieval or existing inputs
                return Path(BASE_DIR / "Input").resolve(), [sample_name]
    else:
        # Multiple items provided (e.g. isolate IDs or file paths)
        first_path = Path(input_items[0])
        if first_path.is_file():
            input_dir = first_path.resolve().parent
            sample_ids = [Path(p).stem for p in input_items]
        else:
            input_dir = Path(BASE_DIR / "Input").resolve()
            sample_ids = input_items
        return input_dir, sample_ids

def prepare_run_config(args, input_dir: Path, output_dir: Path, sample_ids: list, target_prog: str) -> Path:
    """
    Prepares and validates run_config.json using PipelineConfig schema.
    Returns path to the generated config file.
    """
    try:
        from phantom.workflow.config_schema import PipelineConfig
    except ImportError:
        from workflow.config_schema import PipelineConfig

    base_config = {}
    base_config_path = BASE_DIR / "workflow" / "config.yaml"
    if base_config_path.exists():
        import yaml
        with open(base_config_path, "r", encoding="utf-8") as f:
            base_config = yaml.safe_load(f) or {}

    # If user provided a custom config file, load and merge recursively
    if args.configfile:
        custom_cfg_path = Path(args.configfile)
        if custom_cfg_path.exists():
            import yaml

            def _deep_merge(dst: dict, src: dict) -> dict:
                for k, v in src.items():
                    if isinstance(v, dict) and isinstance(dst.get(k), dict):
                        _deep_merge(dst[k], v)
                    else:
                        dst[k] = v
                return dst

            with open(custom_cfg_path, "r", encoding="utf-8") as f:
                custom_cfg = yaml.safe_load(f) or {}
                _deep_merge(base_config, custom_cfg)

    cores = args.threads if args.threads is not None else 4
    device = args.device

    dirs = {
        "input_dir": str(input_dir),
        "output_dir": str(output_dir),
        "logs_dir": str(output_dir / "logs"),
        "environments_dir": str(BASE_DIR / "workflow" / "envs") if (BASE_DIR / "workflow" / "envs").exists() else "workflow/envs"
    }

    threads_alloc = {
        "pharokka": cores,
        "phold": cores,
        "phynteny": cores,
        "defense_finder": cores,
        "checkv": cores,
        "viral_verify": cores,
    }

    valid_targets = ["all", "pharokka", "phold", "phynteny", "qc", "safety", "phold_phynteny"]
    config_dict = {
        "sample_ids": sample_ids,
        "directories": dirs,
        "threads": threads_alloc,
        "device": device,
        "target_program": target_prog if target_prog in valid_targets else "all",
    }
    if isinstance(base_config.get("database"), dict):
        config_dict["database"] = base_config["database"]
    if isinstance(base_config.get("settings"), dict):
        config_dict["settings"] = base_config["settings"]
    if isinstance(base_config.get("ncbi"), dict):
        config_dict["ncbi"] = base_config["ncbi"]

    # Validate with Pydantic
    validated = PipelineConfig.model_validate(config_dict)

    # Write run_config.json
    output_dir.mkdir(parents=True, exist_ok=True)
    run_cfg_path = output_dir / "run_config.json"
    with open(run_cfg_path, "w", encoding="utf-8") as f:
        f.write(validated.model_dump_json(indent=2))

    return run_cfg_path

def build_snakemake_command(args, snakemake_flags, run_cfg_path: Path, output_dir: Path, sample_ids: list, target_prog: str):
    """
    Constructs the core Snakemake command list.
    """
    cmd = [
        "snakemake",
        "-s", str(BASE_DIR / "workflow" / "Snakefile"),
        "--configfile", str(run_cfg_path)
    ]

    if args.profile:
        cmd.append(f"--profile={args.profile}")
    else:
        profile_path = BASE_DIR / "workflow" / "profiles" / args.executor / "config.yaml"
        if profile_path.exists():
            cmd.append(f"--profile={profile_path}")

    cores = args.threads if args.threads is not None else 4
    cmd.append(f"--cores={cores}")

    if args.dry_run:
        cmd.append("--dry-run")

    if args.quiet:
        cmd.append("--quiet")

    # Target specification
    if target_prog == "all":
        pass  # Default target in Snakefile
    elif target_prog in ["pharokka", "phold", "phynteny", "qc", "safety", "phold_phynteny"]:
        if sample_ids:
            for s in sample_ids:
                cmd.append(str(output_dir / s / target_prog))
        else:
            cmd.append(f"{target_prog}_all")
    else:
        # Custom target
        cmd.append(target_prog)

    cmd.extend(snakemake_flags)
    return cmd

def print_to_log_and_stdout(process, log_path, historical_log, quiet=False, dry_run=False):
    """
    Streams the subprocess stdout to parse hidden telemetry hooks for UI timer displays, 
    while routing raw Snakemake outputs seamlessly to historical log files.
    """
    active_timers = {}

    with open(historical_log, "w", encoding="utf-8") as log_file, open(log_path, "w", encoding="utf-8") as recent_log_file:
        for line in process.stdout:
            log_file.write(line)
            recent_log_file.write(line)

            if "echo" in line:
                continue

            if "[Phantom-Hook]" in line:
                clean_line = line.strip()
                to_delete, found, rest = line.partition("[Phantom-Hook]")
                clean_line = found + rest

                parts = [p.strip() for p in clean_line.split("|")]
                if len(parts) == 4:
                    action = parts[0].replace("[Phantom-Hook]", "").strip()
                    tool = parts[1].strip()
                    target = parts[2].strip()
                    message = parts[3].strip()

                    timer_key = f"{tool}_{target}"
                    message = message.strip().replace("_", " ").title()

                    if action == "START":
                        active_timers[timer_key] = time.time()
                        print(f"\033[1;34m[Phantom] {message}\033[0m")
                    elif action == "COMPLETE":
                        if timer_key in active_timers:
                            duration = time.time() - active_timers.pop(timer_key)
                            min_s, sec = get_minutes_seconds(duration)
                            print(f"\033[1;32m[Phantom] {message} (Completed in {min_s}m {sec}s)\033[0m")
                        else:
                            print(f"\033[1;32m[Phantom] {message} (Completion time unknown)\033[0m")
            elif "[Phantom]" in line:
                print(line.strip(), flush=True)
            elif dry_run and not quiet:
                print(line, end="", flush=True)
            elif not quiet and ("Error" in line or "Exception" in line or "Job" in line):
                print(line.strip(), flush=True)

def final_print_summary(total_duration, process, log_path):
    """
    Evaluates the subprocess return code to print summary.
    """
    min_s, sec = get_minutes_seconds(total_duration)
    if process.returncode == 0:
        print(f"\n\033[1;32m[Phantom] Pipeline finished successfully in {min_s}m {sec}s!\033[0m\n")
    else:
        print(f"\n\033[1;31m[ERROR] Pipeline failed after {min_s}m {sec}s!\033[0m")
        print("\033[1;33m\n--- SNAKEMAKE ERROR TRACE ---\033[0m")
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                for log_line in lines[-20:]:
                    print(log_line, end="")
        except Exception as e:
            print(f"Could not read log file: {e}")
        print(f"\n\033[90m(For the full debug trace, check: {log_path})\033[0m\n")

def run_program(args, snakemake_flags):
    """
    Orchestrates execution.
    """
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    input_dir, sample_ids = resolve_inputs_and_samples(args)
    target_prog = resolve_target_program(args)

    run_cfg_path = prepare_run_config(args, input_dir, output_dir, sample_ids, target_prog)

    log_dir = output_dir / "logs" / "phantom_run"
    log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y-%m-%d_%H:%M:%S")
    historical_log = log_dir / f"phantom_run_{timestamp}.log"
    log_path = log_dir / "most_recent_phantom_run.log"

    cmd = build_snakemake_command(args, snakemake_flags, run_cfg_path, output_dir, sample_ids, target_prog)
    if not cmd:
        sys.exit(3)

    suppress = should_suppress_animation(args)
    if not suppress:
        logo_thread = threading.Thread(target=print_logo)
        logo_thread.start()

    custom_env = os.environ.copy()
    custom_env["FORCE_COLOR"] = "1"
    custom_env["PYTHONUNBUFFERED"] = "1"

    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        env=custom_env
    )

    if not suppress:
        logo_thread.join()

    print(f"\033[1;37m[INFO] Executing command: {' '.join(cmd)}\033[0m")

    start_time = time.time()
    is_dry_run = getattr(args, "dry_run", False)
    # Preserve dry-run DAG output on stdout in non-TTY runs unless --quiet was explicitly requested
    stream_quiet = getattr(args, "quiet", False) if is_dry_run else suppress
    print_to_log_and_stdout(process, log_path, historical_log, quiet=stream_quiet, dry_run=is_dry_run)

    process.wait()
    total_duration = time.time() - start_time
    final_print_summary(total_duration, process, log_path)

    sys.exit(process.returncode)

def _find_phantom_python():
    """Locate a Python interpreter that has both pydantic and snakemake available."""
    home = Path.home()
    repo_root = Path(__file__).resolve().parent.parent
    candidates = [
        repo_root / ".venv" / "bin" / "python",
        repo_root / ".venv" / "Scripts" / "python.exe",
    ]
    for root in (
        home / "miniforge3",
        home / "miniconda3",
        home / "mambaforge",
        home / "anaconda3",
        home / ".conda",
        home / "opt" / "miniforge3",
        home / "opt" / "miniconda3",
        home / "opt" / "anaconda3",
        Path("/opt/homebrew/Caskroom/miniforge/base"),
        Path("/opt/homebrew/Caskroom/miniconda/base"),
        Path("/opt/miniforge3"),
        Path("/opt/miniconda3"),
        Path("/opt/anaconda3"),
    ):
        for env_name in ("phantom_env", "snakemake"):
            candidates.append(root / "envs" / env_name / "bin" / "python")
        envs_dir = root / "envs"
        if envs_dir.is_dir():
            candidates.extend(sorted(envs_dir.glob("*/bin/python")))
        candidates.append(root / "bin" / "python")
    for py in candidates:
        if py.is_file() and os.access(py, os.X_OK) and (py.parent / "snakemake").is_file():
            return py
    return None


def run_schema_command(argv: list) -> int:
    """Emit PipelineConfig JSON Schema for external UIs (e.g., Pharos)."""
    parser = argparse.ArgumentParser(prog="phantom schema", description="Export PipelineConfig JSON schema.")
    parser.add_argument("-o", "--output", default=None, help="Optional output file path (defaults to stdout)")
    args = parser.parse_args(argv)

    from workflow.config_schema import PipelineConfig
    schema_txt = json.dumps(PipelineConfig.model_json_schema(), indent=2)
    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(schema_txt + "\n", encoding="utf-8")
    else:
        print(schema_txt)
    return 0


def main():
    # If launched with a bare system Python (e.g. macOS CommandLineTools) lacking pydantic/snakemake,
    # transparently re-exec into the PHANTOM/Snakemake environment Python.
    if os.environ.get("PHANTOM_REEXEC") != "1":
        try:
            import pydantic  # noqa: F401
            import yaml  # noqa: F401
            has_deps = True
        except ImportError:
            has_deps = False
        is_subcmd = len(sys.argv) > 1 and sys.argv[1] in ("db", "schema")
        if not has_deps or (not is_subcmd and not shutil.which("snakemake")):
            alt_py = _find_phantom_python()
            if alt_py is not None and str(alt_py.resolve()) != str(Path(sys.executable).resolve()):
                # Verify UI.cli is importable in the target Python before execv
                probe = subprocess.run(
                    [str(alt_py), "-c", "import UI.cli"],
                    capture_output=True,
                    check=False,
                )
                if probe.returncode == 0:
                    os.environ["PHANTOM_REEXEC"] = "1"
                    os.environ["PATH"] = f"{alt_py.parent}{os.pathsep}{os.environ.get('PATH', '')}"
                    os.execv(str(alt_py), [str(alt_py), "-m", "UI.cli", *sys.argv[1:]])

    if len(sys.argv) > 1 and sys.argv[1] == "db":
        sys.exit(run_db_command(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "schema":
        sys.exit(run_schema_command(sys.argv[2:]))

    # Ensure current python env's bin directory (and parent conda base bin for `conda`/`mamba`) are in PATH
    current_bin = Path(sys.executable).parent
    env_path = os.environ.get("PATH", "")
    path_parts = env_path.split(os.pathsep) if env_path else []
    extra_bins = [current_bin]
    if current_bin.parent.parent.name == "envs":
        extra_bins.append(current_bin.parent.parent.parent / "bin")
    for b in reversed(extra_bins):
        if b.is_dir() and str(b) not in path_parts:
            path_parts.insert(0, str(b))
    os.environ["PATH"] = os.pathsep.join(path_parts)

    if not shutil.which("snakemake"):
        home = Path.home()
        candidate_bins = [home / ".local" / "bin"]
        for root in (
            home / "miniforge3",
            home / "miniconda3",
            home / "mambaforge",
            home / "anaconda3",
            home / ".conda",
            Path("/opt/homebrew/Caskroom/miniforge/base"),
            Path("/opt/homebrew/Caskroom/miniconda/base"),
            Path("/opt/anaconda3"),
        ):
            envs_dir = root / "envs"
            if envs_dir.is_dir():
                candidate_bins.extend(sorted(envs_dir.glob("*/bin")))
            candidate_bins.append(root / "bin")
        candidate_bins.extend([Path("/opt/homebrew/bin"), Path("/usr/local/bin")])
        for bdir in candidate_bins:
            if (bdir / "snakemake").is_file() and os.access(bdir / "snakemake", os.X_OK):
                os.environ["PATH"] = f"{bdir}{os.pathsep}{os.environ.get('PATH', '')}"
                break

    if not shutil.which("snakemake"):
        print("Error: 'snakemake' executable not found. Please activate the correct Conda environment.", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(
        description="Phantom Pipeline: A CLI wrapper for phage genome annotation.",
        epilog="Any unrecognized arguments will be passed directly to Snakemake."
    )
    add_arguments(parser)
    args, snakemake_flags = parser.parse_known_args()
    try:
        run_program(args, snakemake_flags)
    except KeyboardInterrupt:
        print("\n\033[1;37m[INFO] Execution interrupted by user. Exiting...\033[0m")
        sys.exit(1)

if __name__ == "__main__":
    main()
