from gooey import Gooey, GooeyParser
import subprocess
import os
import shutil

TEXT_THEME = {
    'label_color': '#FFFFFF',  # White text for labels
    'description_color': '#CCCCCC',  # Light gray for descriptions
    'help_color': '#AAAAAA',  # Light gray for help text
}

# run using python /home/law2003/github/phantom/UI/UI.py

@Gooey(
    program_name="Phage Annotation Pipeline", 
    progress_regex=r"^(\d+)%",
    navigation='Tabbed',
    tabbed_groups=True,
    default_size=(800, 600),
    gooey_options={
        'body_bg_color': '#1E1E1E',       # Background of the main window (Dark Gray)
        'header_bg_color': '#2D2D2D',     # Background of the top header banner
        'header_height': 80,              # Adjusts header height for better spacing
        'header_show_title': False,
        'header_show_subtitle': False,
        'footer_bg_color': '#2D2D30',     # Background of the bottom button bar
        'sidebar_bg_color': '#252526',    # Background of navigation tabs
        'terminal_panel_color': '#1E1E1E' # Background of the live execution log
    }
)
def main():
    parser = GooeyParser(description="Run Pharokka and Phold locally.")
    subparsers = parser.add_subparsers(help='Workflow options', dest='action')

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
        gooey_options=TEXT_THEME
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
        gooey_options=TEXT_THEME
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

    args = parser.parse_args()

    # --- EXECUTION ROUTING ---
    # Determine which action was selected and execute the corresponding workflow
    if args.action in ['Pharokka', 'Phold']:
        filename = os.path.basename(args.fasta_file)
        genome_name = os.path.splitext(filename)[0]

        target_dir = "workflow/data/genomes"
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

        cmd = f"snakemake {target_output} --cores {args.cores} --use-conda"
        print(f"Executing command: {cmd}")
        subprocess.run(cmd, shell=True)

    else:
        print("No valid action selected. Please choose either 'Pharokka' or 'Phold'.")

if __name__ == "__main__":
    main()