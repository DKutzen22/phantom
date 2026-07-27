# Phantom
### A Snakemake workflow for detecting safety concerns in phage therapy candidates

[![Workflow Health](https://github.com/DKutzen22/phantom/actions/workflows/snakemake-ci.yml/badge.svg)](https://github.com/DKutzen22/phantom/actions/workflows/snakemake-ci.yml)

## Setup

Phantom makes use of the Conda package manager in order to create and manage software and environments. Below are the steps to install Conda for your device


### Linux

Run the following commands in your terminal:
```bash
curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash ~/Miniconda3-latest-Linux-x86_64.sh
```
Then close and reopen your terminal

If those instructions didn't work reference the install instructions at [Conda Install](https://docs.conda.io/projects/conda/en/latest/user-guide/install/index.html)


### Environment
Once Conda is setup run this command to create the snakemake environment that you will be using

```bash
conda create -n snakemake_env -c conda-forge -c bioconda snakemake snakedeploy snakefmt
```
If you don't see '(snakemake_env)' before $(username) then run this command to enter the correct environment
```bash
conda activate snakemake_env
```

### Databases
Before you can run any of the rules, you'll need to install the necessary databases.
To do this, please run the following commands, replacing N with the desired cores.
```bash
snakemake install_pharokka --cores N --use-conda
snakemake install_phold --cores N --use-conda
snakemake install_phynteny --cores N --use-conda
```

### Running the Workflow
To run the workflow, make sure .fasta files are placed in the 'Input' folder and the run the following command,
replacing N with the desired cores for this run.
```bash
snakemake --cores N --use-conda
```
