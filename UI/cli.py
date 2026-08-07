import sys
import subprocess
import argparse
import shutil
import time
import threading
import os
from pathlib import Path

__version__ = "0.1.0"

def print_logo():
    logo = r"""
     ______  _                                 
    (_____ \| |                 _              
     _____) ) |__  _____ ____ _| |_ ___  ____  
    |  ____/|  _ \(____ |  _ (_   _) _ \|    \ 
    | |     | | | / ___ | | | || || |_| | | | |
    |_|     |_| |_\_____|_| |_| \__)___/|_|_|_|
                                           
    """
    time.sleep(.5)  # Pause for 1 second before printing the logo
    for line in logo.strip('\n').split('\n'):
        for char in line:
            print(char, end='', flush=True)  # Print each character without a newline and flush the output
            time.sleep(0.0025)  # Pause for 0.01 seconds between characters
        print()  # Print a newline after each line of the logo
        sys.stdout.flush()  # Ensure the line is printed immediately
        time.sleep(0.25)  # Pause for 0.5 seconds between lines
    time.sleep(1.0)  # Pause for 2.0 seconds to allow the user to read the logo

# A function to add arguments to the parser
def add_arguments(parser):
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "-p", "--phage-name",
        nargs="+",  # Accepts multiple phage names
        help=("Define phage(s) to run separated by commas(e.g., MN013074,MN013075,MN013076)."
        " Ensure that the phage fasta file is in the Input folder")
    )

    # Add mutually exclusive group for program choice
    program_choice = parser.add_mutually_exclusive_group(required=False)
    program_choice.add_argument(
        "--pharokka",
        action="store_true",
        help="Run Pharokka"
    )
    program_choice.add_argument(
        "--phold",
        action="store_true",
        help="Run Phold"
    )
    program_choice.add_argument(
        "--phynteny",
        action="store_true",
        help="Run Phynteny"
    )

    parser.add_argument(
        "-t", "--target",
        dest = "target_file",
        default = None, # Will default to all 
        help="The target output to build (e.g., Output/MN013074/pharokka)"
    )
    parser.add_argument(
        "--cores",
        default="4",
        help="Number of cores to use for Snakemake (default: 4)"
    )

# A function that takes the input of the parser and returns which program will be run
def program_use(args):
    if args.phynteny:
        return "phynteny"
    elif args.phold:
        return "phold"
    elif args.pharokka:
        return "pharokka"
    else:
        return "phynteny"  # default program if none specified

# A function that takes the phage names and returns the target output files for Snakemake
def get_files_in_phageName(args, program):
    raw_string = ",".join(args.phage_name)  # Join the list into a single string
    phage_list = [p.strip() for p in raw_string.split(",") if p.strip()] # Splits input along commas and removes and white space
    return [f"Output/{phage}/{program}" for phage in phage_list] # Builds the output list

def run_program(args, snakemake_flags):
    cmd = [
        "snakemake",
        f"--cores={args.cores}",
        "--use-conda"
        ]

    # adds target file if -t or --target flag is added
    if args.target_file:
        cmd.append(args.target_file)
    # adds phage names if -p or --phage-name flag is added
    elif args.phage_name:
        cmd.extend(get_files_in_phageName(args, program_use(args)))
    else:
        cmd.append(f"{program_use(args)}_all")

    # allow snakemake flags to be used
    cmd.extend(snakemake_flags)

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

    print(f"[INFO] Executing command: {' '.join(cmd)}")

    Path("workflow/logs/phantom_run").mkdir(parents=True, exist_ok=True)
    log_path =  Path("workflow/logs/phantom_run/most_recent_phantom_run.log")
    with open(log_path, "w") as log_file:
        for line in process.stdout:
            # 1. Write the raw Snakemake output to the log file unconditionally
            log_file.write(line)
            
            # 2. Filter the screen: Only print lines that contain your custom tag
            if "[Phantom]" in line:
                print(line, end="", flush=True)


    process.wait()  # Wait for the process to complete

    if process.returncode != 0:
        print(f"\n\033[1;31m[ERROR] Pipeline failed! Please check '{log_path}' for detailed error logs.\033[0m")
    
    sys.exit(process.returncode)

def main():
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
    run_program(args, snakemake_flags)

if __name__ == "__main__":
    main()