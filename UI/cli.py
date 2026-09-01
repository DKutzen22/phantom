import sys
import subprocess
import argparse
import shutil
import time
import threading
import os
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError

try:
    __version__ = version("phantom")
except PackageNotFoundError:
    __version__ = "dev"

timestamp = time.strftime("%Y-%m-%d_%H:%M:%S")

BASE_DIR = Path(__file__).resolve().parent.parent
log_dir = BASE_DIR / "workflow" / "logs" / "phantom_run"
log_path = log_dir / "most_recent_phantom_run.log"
log_dir.mkdir(parents=True, exist_ok=True)
historical_log = log_dir / f"phantom_run_{timestamp}.log"
log_path = log_dir / f"most_recent_phantom_run.log"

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
    time.sleep(.5)  # Pause for .5 seconds before printing the logo
    for line in logo.strip('\n').split('\n'):
        for char in line:
            print(char, end='', flush=True)  # Print each character without a newline and flush the output
            time.sleep(0.0025)  # Pause for 0.0025 seconds between characters
        print()  # Print a newline after each line of the logo
        sys.stdout.flush()  # Ensure the line is printed immediately
        time.sleep(0.25)  # Pause for 0.25 seconds between lines
    time.sleep(1.0)  # Pause for 1.0 seconds to allow the user to read the logo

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
    parser.add_argument(
        "-i", "--phage-name",
        nargs="+",  # Accepts multiple phage names
        help=("Define phage(s) to run separated by commas(e.g., MN013074,MN013075,MN013076)."
        " Ensure that the phage fasta file is in the Input folder")
    )

    # Add arguments for choosing which program to run
    parser.add_argument(
        "--gb-fasta",
        action="store_true",
        help="Downloads the Fasta Genbank file for the specified phage"
    )
    parser.add_argument(
        "--gb-gbk",
        action="store_true",
        help="Downloads the gbk Genbank file for the specified phage"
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

    parser.add_argument(
        "--cores",
        default=None,
        help="Number of cores to use for Snakemake (default: 4)"
    )
    parser.add_argument(
        "-n", "--dry-run",
        action="store_true",
        help="Perform a dry run to see which steps will be executed without actually running them."
    )

    parser.add_argument(
        "-e", "--executor",
        choices=["local", "slurm", "k8s"],
        default="local",
        help="Specify the executor for Snakemake. Options are 'local', 'slurm', or 'k8s'. Default is 'local'."
    )

def program_use(args):
    """
    Evaluates the parsed arguments to determine which specific annotation tool 
    or GenBank download function should be executed by the pipeline.
    """

    if args.phynteny:
        return "phynteny"
    elif args.phold:
        return "phold"
    elif args.pharokka:
        return "pharokka"
    elif args.gb_fasta and args.gb_gbk:
        return "genbank_both"
    elif args.gb_fasta:
        return "genbank_fasta"
    elif args.gb_gbk:
        return "genbank_gbk"
    else:
        return "phold_phynteny"  # default program if none specified

def build_target_paths(args, program):
    """
    Constructs and returns the final Snakemake output paths based on the 
    requested phages and the designated program.
    """
    raw_string = ",".join(args.phage_name)  # Join the list into a single string
    phage_list = [p.strip() for p in raw_string.split(",") if p.strip()] # Splits input along commas and removes and white space
    return [f"Output/{phage}/{program}" for phage in phage_list] # Builds the output list

def build_snakemake_command(args, snakemake_flags):
    """
    Constructs the core Snakemake command list, dynamically incorporating 
    hardware profiles, core limits, targets, and dry-run flags.
    """

    profile_path = BASE_DIR / "workflow" / "profiles" / args.executor / "config.yaml"
    cmd = [
        "snakemake",
        "-s", str(BASE_DIR / "workflow" / "Snakefile"),
        f"--profile={profile_path}"
    ]

    if args.cores:
        cmd.append(f"--cores={args.cores}")
        print(f"[INFO] Using {args.cores} cores for Snakemake execution.")

    if args.dry_run:
        cmd.append("--dry-run")

    if args.phage_name:
        cmd.extend(build_target_paths(args, program_use(args)))
    elif args.gb_fasta or args.gb_gbk:
        print("[INFO] No phage names provided. Please specify phage names using the -i or --phage-name flag to download Genbank files.")
        return None
    else:
        cmd.append(f"{program_use(args)}_all")

    cmd.extend(snakemake_flags)
    return cmd

def print_to_log_and_stdout(process):
    """
    Streams the subprocess stdout to parse hidden telemetry hooks for UI timer displays, 
    while routing raw Snakemake outputs seamlessly to historical log files.
    """

    active_timers = {}

    with open(historical_log, "w") as log_file, open(log_path, "w") as recent_log_file:
        for line in process.stdout:
            # 1. Write the raw Snakemake output to the log file unconditionally
            log_file.write(line)
            recent_log_file.write(line)

            if "echo" in line:
                continue  # Skip lines that contain "echo"

            # 2. Filter the screen: Only print lines that contain your custom tag
            if "[Phantom-Hook]" in line:
                clean_line = line.strip()
                to_delete, found, rest = line.partition("[Phantom-Hook]")
                line = found + rest

                parts = [p.strip() for p in clean_line.split("|")]

                if len(parts) == 4:
                    action = parts[0].replace("[Phantom-Hook]", "").strip()
                    tool = parts[1].strip()
                    target = parts[2].strip()
                    message = parts[3].strip()

                    timer_key = f"{tool}_{target}"

                    message = message.strip().replace("_", " ").title() # Strips white space, replaces underscore with a space and capitalizes the first letter of every word

                    if action == "START":
                        active_timers[timer_key] = time.time()
                        print(f"\033[1;34m[Phantom] {message}\033[0m")
                    elif action == "COMPLETE":
                        if timer_key in active_timers:
                            duration = time.time() - active_timers.pop(timer_key)
                            min, sec = get_minutes_seconds(duration)
                            print(f"\033[1;32m[Phantom] {message} (Completed in {min}m {sec}s)\033[0m")
                        else:
                            print(f"\033[1;32m[Phantom] {message} (Completion time unknown)\033[0m")
            elif "[Phantom]" in line:
                print(line.strip(), flush=True)

def final_print_summary(total_duration, process):
    """
    Evaluates the subprocess return code to print either a success message 
    or dump the error trace buffer if the pipeline failed.
    """

    min, sec = get_minutes_seconds(total_duration) # get the total duration in minutes and seconds
    if process.returncode == 0:
        print(f"\n\033[1;32m[Phantom] Pipeline finished successfully in {min}m {sec}s!\033[0m\n")
    else:
        print(f"\n\033[1;31m[ERROR] Pipeline failed after {min}m {sec}s!\033[0m")
        
        # Automatically dump the end of the log to the screen so the user sees the error!
        print("\033[1;33m\n--- SNAKEMAKE ERROR TRACE ---\033[0m")
        try:
            with open(log_path, "r") as f:
                lines = f.readlines()
                # Print the last 15 lines of the log (usually where the fatal error lives)
                for log_line in lines[-15:]:
                    print(log_line, end="")
        except Exception as e:
            print(f"Could not read log file: {e}")
            
        print(f"\n\033[90m(For the full debug trace, check: {log_path})\033[0m\n")

def run_program(args, snakemake_flags):
    """
    Orchestrates the script execution flow: builds the command, initiates the logo thread, 
    manages the subprocess environment, streams the log output, and triggers the final summary.
    """

    cmd = build_snakemake_command(args, snakemake_flags)
    if not cmd:
        sys.exit(3)

    # Start the logo printing in a separate thread
    logo_thread = threading.Thread(target=print_logo)
    logo_thread.start()

    custom_env = os.environ.copy()
    custom_env["FORCE_COLOR"] = "1"  # Force color output for Snakemake
    custom_env["PYTHONUNBUFFERED"] = "1"  # Ensure Python output is unbuffered

    process = subprocess.Popen(
    cmd, 
        stdout=subprocess.PIPE, 
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,  # Line-buffered
        env=custom_env
    )

    logo_thread.join()  # Wait for the logo to finish printing before proceeding

    print(f"\033[1;37m[INFO] Executing command: {' '.join(cmd)}\033[0m")

    start_time = time.time()
    last_print_time = start_time

    print_to_log_and_stdout(process)
    
    process.wait()  # Wait for the process to complete
    total_duration = time.time() - start_time
    final_print_summary(total_duration, process)  # Print the final summary after the process completes

    sys.exit(process.returncode)

def main():
    """
    The primary entry point of the wrapper. Validates system dependencies, 
    initializes the CLI parser, and safely traps keyboard interrupts.
    """
    if not shutil.which("snakemake"):
        print("Error: 'snakemake' executable not found. Please activate the correct Conda environment.", file=sys.stderr)
        sys.exit(1)
    # Set up argument parser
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