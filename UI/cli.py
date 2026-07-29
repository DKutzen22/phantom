import sys
import subprocess
import argparse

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

def main():
    # Set up argument parser
    parser = argparse.ArgumentParser()
    add_arguments(parser)
    args, snakemake_flags = parser.parse_known_args()

    if not sys.argv[1:]:
        print("Usage: phage <target_file> [options]")
        return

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