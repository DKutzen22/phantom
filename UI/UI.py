from gooey import Gooey, GooeyParser
import subprocess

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
        'header_show_title': True,
        'header_show_subtitle': True,
        'footer_bg_color': '#2D2D30',     # Background of the bottom button bar
        'sidebar_bg_color': '#252526',    # Background of navigation tabs
        'terminal_panel_color': '#1E1E1E' # Background of the live execution log
    }
)
def main():
    parser = GooeyParser(description="Run Pharokka and Phold locally.")

    # Logic for Pharokka tab
    subparsers = parser.add_subparsers(help='Workflow options', dest='action')

    # Create a subparser for the "Pharokka" action
    pharokka_parser = subparsers.add_parser('Pharokka', help='Run Pharokka')

    pharokka_inputs = pharokka_parser.add_argument_group(
        "Pharokka File Input", 
        "Select your data",
        gooey_options={TEXT_THEME}
    )
    pharokka_inputs.add_argument(
        "fasta_file", 
        help="Select the raw Phage FASTA file", 
        widget="FileChooser"
        gooey_options={TEXT_THEME}
    )

    # Create a subparser for the "Advanced Options" action
    pharokka_adv_options = pharokka_parser.add_argument_group("Advanced Options", "Optional parameters")
    pharokka_adv_options.add_argument(
        "--cores", 
        default="4", 
        help="Number of CPU cores to use"
    )

    # Logic for Phold tab
    phold_parser = subparsers.add_parser('Phold', help='Run Phold')

    # Creates a subparser for the "Phold" action
    phold_inputs = phold_parser.add_argument_group(
        "Phold File Input", 
        "Select your data",
        gooey_options={TEXT_THEME}
    )
    phold_inputs.add_argument(
        "fasta_file", 
        help="Select the raw Phage FASTA file", 
        widget="FileChooser",
        gooey_options={TEXT_THEME}
    )

    # Create a subparser for the "Advanced Options" action
    phold_adv_options = phold_parser.add_argument_group("Advanced Options", "Optional parameters")
    phold_adv_options.add_argument(
        "--cores", 
        default="4", 
        help="Number of CPU cores to use"
    )

    args = parser.parse_args()

    # --- EXECUTION ROUTING ---
    # Python checks args.action to see which master tab the user submitted
    if args.action == 'Pharokka':
        cmd = f"snakemake results/{args.fasta_file}/pharokka --cores {args.cores} --use-conda"
        print(f"Running Pharokka workflow")
        subprocess.run(cmd, shell=True)
    elif args.action == 'Phold':
        cmd = f"snakemake results/{args.fasta_file}/phold --cores {args.cores} --use-conda"
        print(f"Running Phold workflow")
        subprocess.run(cmd, shell=True)
    else:
        print("No valid action selected.")

if __name__ == "__main__":
    main()

# snakemake results/MK514283/pharokka --cores 6 --use-conda