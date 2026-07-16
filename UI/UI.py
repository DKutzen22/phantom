from gooey import Gooey, GooeyParser
import subprocess

@Gooey(program_name="Phage Annotation Pipeline", progress_regex=r"^(\d+)%")
def main():
    parser = GooeyParser(description="Run Pharokka and Phold locally.")
    
    # Creates a native file-picker button in the GUI automatically
    parser.add_argument(
        "fasta_file", 
        help="Select the raw Phage FASTA file", 
        widget="FileChooser"
    )
    
    parser.add_argument(
        "--cores", 
        default="4", 
        help="Number of CPU cores to use"
    )

    args = parser.parse_args()

    # Launch Snakemake with the selected file
    cmd = f"snakemake results/{args.fasta_file}/phold --cores {args.cores} --use-conda"
    subprocess.run(cmd, shell=True)

if __name__ == "__main__":
    main()