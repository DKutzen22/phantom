from gooey import Gooey, GooeyParser
import subprocess
import os
import shutil
import sys

# run using python UI/UI.py

# Adds a new sys path allowing me to import genbank script
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, ".."))
if project_root not in sys.path:
    sys.path.append(project_root)
from workflow.scripts.fasta import genbank

# Default directory for genome data
DEFAULT_GENOME_DIR = os.path.abspath("Input")
os.makedirs(DEFAULT_GENOME_DIR, exist_ok=True)

# Define a theme for the Gooey interface
TEXT_THEME = {
    'label_color': '#FFFFFF',  # White text for labels
    'description_color': '#CCCCCC',  # Light gray for descriptions
    'help_color': '#AAAAAA',  # Light gray for help text
}

# File chooser theme
FILE_PICKER_OPTIONS = {
    **TEXT_THEME,
    'default_dir': DEFAULT_GENOME_DIR
} 

@Gooey(
    program_name="Phage Annotation Pipeline", 
    progress_regex=r"^(\d+)%",
    navigation='Tabbed',
    tabbed_groups=True,
    default_size=(800, 600),
    gooey_options={
        'body_bg_color': '#1E1E1E',
        'header_bg_color': '#2D2D2D',
        'terminal_panel_color': '#1E1E1E',
        'terminal_font_color': '#00FF00', # Classic terminal green, or use '#FFFFFF' for white
        'terminal_font_family': 'Courier New' # Changes the terminal text font
    }
)

def pharokka_parsers(subparsers):
    # Create a subparser for the "Pharokka" action
    pharokka_parser = subparsers.add_parser('Pharokka', help='Run Pharokka')
    pharokka_inputs = pharokka_parser.add_argument_group(
        "Pharokka File Input", 
        "Select your data",
        gooey_options=TEXT_THEME
    )
    pharokka_inputs.add_argument(
        "--files", 
        help="Select one or more FASTA files", 
        widget="MultiFileChooser",
        nargs='*',
        gooey_options=FILE_PICKER_OPTIONS
    )
    pharokka_inputs.add_argument(
        "--folder",
        help="Select a folder containing FASTA files",
        widget="DirChooser",
        gooey_options=FILE_PICKER_OPTIONS
    )
    # Create a subparser for the "Advanced Options" action
    pharokka_adv_options = pharokka_parser.add_argument_group(
        "Advanced Options", 
        "Optional parameters",
        gooey_options=TEXT_THEME
    )
    pharokka_adv_options.add_argument(
        "--cores", 
        default="4", 
        help="Number of CPU cores to use",
        gooey_options=TEXT_THEME
    )

def phold_parsers(subparsers):
        # Logic for Phold tab
    phold_parser = subparsers.add_parser('Phold', help='Run Phold')
    phold_inputs = phold_parser.add_argument_group(
        "Phold File Input", 
        "Select your data",
        gooey_options=TEXT_THEME
    )
    phold_inputs.add_argument(
        "--files", 
        help="Select one or more FASTA files", 
        widget="MultiFileChooser",
        nargs='*',
        gooey_options=FILE_PICKER_OPTIONS
    )
    phold_inputs.add_argument(
        "--folder",
        help="Select a folder containing FASTA files",
        widget="DirChooser",
        gooey_options=FILE_PICKER_OPTIONS
    )
    # Create a subparser for the "Advanced Options" action
    phold_adv_options = phold_parser.add_argument_group(
        "Advanced Options", 
        "Optional parameters",
        gooey_options=TEXT_THEME
    )
    phold_adv_options.add_argument(
        "--cores", 
        default="4", 
        help="Number of CPU cores to use",
        gooey_options=TEXT_THEME
    )

def phynteny_parsers(subparsers):
    # Logic for Phynteny tab
    phynteny_parser = subparsers.add_parser('Phynteny', help='Run Phynteny')
    phynteny_inputs = phynteny_parser.add_argument_group(
        "Phynteny File Input", 
        "Select your data",
        gooey_options=TEXT_THEME
    )
    phynteny_inputs.add_argument(
        "--files", 
        help="Select one or more FASTA files", 
        widget="MultiFileChooser",
        nargs='*',
        gooey_options=FILE_PICKER_OPTIONS
    )
    phynteny_inputs.add_argument(
        "--folder",
        help="Select a folder containing FASTA files",
        widget="DirChooser",
        gooey_options=FILE_PICKER_OPTIONS
    )
    # Create a subparser for the "Advanced Options" action
    phynteny_adv_options = phynteny_parser.add_argument_group(
        "Advanced Options", 
        "Optional parameters",
        gooey_options=TEXT_THEME
    )
    phynteny_adv_options.add_argument(
        "--cores", 
        default="4", 
        help="Number of CPU cores to use",
        gooey_options=TEXT_THEME
    )

def genbank_parsers(subparsers):

    genbank_parser = subparsers.add_parser('GenBank', help='Download GenBank records by accession')
    genbank_inputs = genbank_parser.add_argument_group(
        "GenBank File Input", 
        "Enter Accession Numbers",
        gooey_options=TEXT_THEME
    )
    genbank_inputs.add_argument(
        "accession_id",
        help="Enter NCBI Accession IDs separated by commas (e.g., NC_000913, NG_000001)",
        gooey_options=TEXT_THEME
    )

def collect_fasta_files(args):
    file_paths = []
    
    # Collect specific files from MultiFileChooser
    if hasattr(args, 'files') and args.files:
        if isinstance(args.files, list):
            file_paths.extend(args.files)
        elif isinstance(args.files, str):
            # Fallback just in case Gooey returns a space/semicolon-separated string
            for f in args.files.replace(';', ' ').split():
                file_paths.append(f)
                
    # Collect files from DirChooser folder scan
    if hasattr(args, 'folder') and args.folder and os.path.isdir(args.folder):
        for f in os.listdir(args.folder):
            if f.endswith(('.fasta', '.fa', '.fna', '.gbk')):
                file_paths.append(os.path.join(args.folder, f))
                
    # Return a deduplicated list of absolute paths
    return list(set(file_paths))

def run_workflow(subparsers, args):
    # Determine which action was selected and execute the corresponding workflow
    if args.action in ['Pharokka', 'Phold', 'Phynteny']:
        fasta_files = collect_fasta_files(args)
        
        if not fasta_files:
            print("No valid FASTA files found.")
            return

        target_outputs = []
        target_dir = DEFAULT_GENOME_DIR
        os.makedirs(target_dir, exist_ok=True)

        for file in fasta_files:
            filename = os.path.basename(file)
            genome_name = os.path.splitext(filename)[0]
            destination_path = os.path.join(target_dir, f"{genome_name}.fasta")

            if os.path.abspath(file) != os.path.abspath(destination_path):
                shutil.copy(file, destination_path)
                print(f"Copied {file} to {destination_path}")

            # Determine the target output based on the selected action
            if args.action == 'Pharokka':
                target_outputs.append(f"results/{genome_name}/pharokka")
                print(f"Running Pharokka workflow for {genome_name}")
            elif args.action == 'Phold':
                target_outputs.append(f"results/{genome_name}/phold")
                print(f"Running Phold workflow for {genome_name}")
            elif args.action == 'Phynteny':
                target_outputs.append(f"results/{genome_name}/phynteny")
                print(f"Running Phynteny workflow for {genome_name}")

        targets_str = ' '.join(target_outputs)
        cmd = f"snakemake {targets_str} --cores {args.cores} --use-conda"
        print(f"Executing command: {cmd}")
        subprocess.run(cmd, shell=True)

    elif args.action == 'GenBank':
        raw_input = args.accession_id
        accession_list = raw_input.replace(',', ' ').split()
        for accession_num in accession_list:
            print(f"Fetching GenBank record for accession: {accession_num}...")
            try:
                seqrecord = genbank.genome_scraping(accession_num)
                output_path = genbank.write_fasta(seqrecord, DEFAULT_GENOME_DIR)
                print(f"Wrote {accession_num} -> {output_path}")
            except Exception as e:
                print(f"Failed to fetch {accession_num}: {e}")
    else:
        print("No valid action selected. Please choose either 'Pharokka', 'Phold', or 'Phynteny'.")

def main():
    # Create the main parser and subparsers
    parser = GooeyParser(description="Run Pharokka and Phold locally.")
    subparsers = parser.add_subparsers(help='Workflow options', dest='action')

    # Add subparsers for each workflow
    pharokka_parsers(subparsers)
    phold_parsers(subparsers)
    phynteny_parsers(subparsers)
    genbank_parsers(subparsers)

    # Declare the arguments for the main parser
    args = parser.parse_args()

    # Execute the selected workflow
    run_workflow(subparsers, args)

if __name__ == "__main__":
    main()