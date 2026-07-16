#!/usr/bin/env python3

import argparse
from pathlib import Path
from Bio import Entrez, SeqIO

Entrez.email = "daltonkkutzen@gmail.com"
Entrez.tool = "genbank_scraper"


def genome_scraping(accession_num):
    with Entrez.efetch(
        db="nucleotide",
        id=accession_num,
        rettype="gb",
        retmode="text"
    ) as handle:
        seqrecord = SeqIO.read(handle, "genbank")
    return seqrecord


def write_fasta(seqrecord, output_dir):
    output_path = Path(output_dir) / f"{seqrecord.id}.fasta"
    with open(output_path, "w") as out_handle:
        SeqIO.write(seqrecord, out_handle, "fasta-2line")
    return output_path

def run_parser():
    parser = argparse.ArgumentParser(
    description="Fetch GenBank records by accession and write one FASTA file per accession."
    )
    parser.add_argument(
        "-a", "--accessions",
        nargs="+",
        help="One or more GenBank accession numbers"
    )
    parser.add_argument(
        "-o", "--output-dir",
        default="workflow/data/genomes",
        help="Directory to write FASTA files into (default: workflow/data/genomes)"
    )
    args = parser.parse_args()

    Path(args.output_dir).mkdir(parents=True, exist_ok=True)

    for accession in args.accessions:
        try:
            seqrecord = genome_scraping(accession)
            output_path = write_fasta(seqrecord, args.output_dir)
            print(f"Wrote {accession} -> {output_path}")
        except Exception as e:
            print(f"Failed to fetch {accession}: {e}")

def main():
    run_parser()


if __name__ == "__main__":
    main()