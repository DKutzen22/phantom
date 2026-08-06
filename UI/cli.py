import sys
import subprocess
import argparse

# A function to add arguments to the parser
def add_arguments(parser):
    # option for target file
    parser.add_argument(
        "-t", "--target",
        dest = "target_file",
        default = None, # Will default to all 
        help="The target output to build (e.g., Output/MN013074.pharokka)"
    )
    # add an optional argument for the number of cores
    parser.add_argument(
        "--cores",
        default="4",
        help="Number of cores to use for Snakemake (default: 4)"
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
        "--phageName",
        help="Define phage(s) to run (e.g., MN013074, MN013075, MN013076)"
    )

# A function that takes the input of the parser and returns which program will be run
def program_use(args):
    if args.phynteny:
        return "phynteny"
    elif args.phold:
        return "phold"
    elif args.pharokka:
        return "pharokka"

def parser_preparation(args, parser):
    phage_list

def main():
    # Set up argument parser
    parser = argparse.ArgumentParser()
    add_arguments(parser)
    args, snakemake_flags = parser.parse_known_args()

    cmd = [
        "snakemake",
        f"--cores={args.cores}",
        "--use-conda"
        ]

    # adds target file if -t or --target flag is added
    if args.target_file:
        cmd.append(args.target_file)

    # allow snakemake flags to be used
    cmd.extend(snakemake_flags)

    print(cmd)
    subprocess.run(cmd)

if __name__ == "__main__":
    main()