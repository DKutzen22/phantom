from gooey import Gooey, GooeyParser
import subprocess
import os
import shutil

# run using python UI/UI.py

# Default directory for genome data
DEFAULT_GENOME_DIR = os.path.abspath("workflow/data/genomes")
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
    initial_directory=DEFAULT_GENOME_DIR,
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
        "fasta_file", 
        help="Select the raw Phage FASTA file", 
        widget="FileChooser",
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
        "fasta_file", 
        help="Select the raw Phage FASTA file", 
        widget="FileChooser",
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
        # Logic for Phold tab
    phynteny_parser = subparsers.add_parser('Phynteny', help='Run Phynteny')
    phynteny_inputs = phynteny_parser.add_argument_group(
        "Phynteny File Input", 
        "Select your data",
        gooey_options=TEXT_THEME
    )
    phynteny_inputs.add_argument(
        "fasta_file", 
        help="Select the raw Phage FASTA file", 
        widget="FileChooser",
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

def run_workflow(subparsers, args):
    # Determine which action was selected and execute the corresponding workflow
    if args.action in ['Pharokka', 'Phold', 'Phynteny']:
        filename = os.path.basename(args.fasta_file)
        genome_name = os.path.splitext(filename)[0]

        target_dir = DEFAULT_GENOME_DIR
        os.makedirs(target_dir, exist_ok=True)
        destination_path = os.path.join(target_dir, f"{genome_name}.fasta")

        if os.path.abspath(args.fasta_file) != os.path.abspath(destination_path):
            shutil.copy(args.fasta_file, destination_path)
            print(f"Copied {args.fasta_file} to {destination_path}")

        if args.action == 'Pharokka':
            target_output = f"results/{genome_name}/pharokka"
            print(f"Running Pharokka workflow for {genome_name}")
        
        elif args.action == 'Phold':
            target_output = f"results/{genome_name}/phold"
            print(f"Running Phold workflow for {genome_name}")
        
        elif args.action == 'Phynteny':
            target_output = f"results/{genome_name}/phynteny"
            print(f"Running Phynteny workflow for {genome_name}")

        cmd = f"snakemake {target_output} --cores {args.cores} --use-conda"
        print(f"Executing command: {cmd}")
        subprocess.run(cmd, shell=True)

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

    # Declare the arguments for the main parser
    args = parser.parse_args()

    # Execute the selected workflow
    run_workflow(subparsers, args)



if __name__ == "__main__":
    main()