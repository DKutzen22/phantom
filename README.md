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

### Using Phantom
To set up the Phantom wrapper ensure you are in the phantom directory and enter this command

```
pip install -e .
```

## Phantom Commands

### Genbank
To process a Phage genome from genbank simply run
```
phantom -p {phage_name}
```
Or multiple phages using
```
phantom -p {phage1_name},{phage2_name},{etc.}
```

### BYOP (Bring Your Own Phage)
To process a Phage genome that isn't in genbank or is already on your device. First ensure that the file is in your Input directory and then run

***DO NOT INCLUDE FILE EXTENSIONS IN YOUR FILE NAME***
```
phantom -p {file_name}
```
Or multiple files using
```
phantom -p {file1_name},{file2_name}
```
Or every file in the Input directory using
```
phantom
```
Doing this will run the entire Phantom (Pharokka, Phold, and Phynteny) pipeline.

### Using Pipeline Portions
If you wish to run only Pharokka or Phold simple add the flag

***DO NOT INCLUDE FILE EXTENSIONS IN YOUR FILE NAME***
```
phantom -p {file_name} --pharokka
```
or
```
phantom -p {file_name} --phold
```

https://github.com/banesullivan/README
