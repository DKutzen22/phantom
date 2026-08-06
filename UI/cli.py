import sys
import subprocess
import argparse

# A function to add arguments to the parser
def add_arguments(parser):
    parser.add_argument(
        "-p", "--phage-name",
        help=("Define phage(s) to run seperated by commas(e.g., MN013074,MN013075,MN013076)."
        " Ensure that the phage fasta file is in the Input folder")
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
    target_outputs = []
    phage_list = args.phage_name.split(",")
    print(args.phage_name)
    for phage in phage_list:
        target_outputs.append(f"Output/{phage}/{program}")
    return target_outputs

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
        for file in get_files_in_phageName(args, program_use(args)):
            cmd.append(file)
    else:
        cmd.append(f"{program_use(args)}_all")

    # allow snakemake flags to be used
    cmd.extend(snakemake_flags)

    print(cmd)
    subprocess.run(cmd)

def main():
    # Set up argument parser
    parser = argparse.ArgumentParser()
    add_arguments(parser)
    args, snakemake_flags = parser.parse_known_args()
    run_program(args, snakemake_flags)



if __name__ == "__main__":
    main()