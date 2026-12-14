"""Filter a curated COI FASTA and prepare files for emu build-database."""

import argparse
import csv
from pathlib import Path

def read_fasta(path):
    with path.open(encoding="utf-8") as handle:
        accession = None
        sequence = []
        for line in handle:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if accession is not None:
                    yield accession, "".join(sequence).upper()
                header = line[1:].split()
                if not header:
                    raise ValueError("Empty FASTA header")
                accession, sequence = header[0], []
            elif accession is None:
                raise ValueError("Found sequence before the first FASTA header")
            else:
                sequence.append(line)
        if accession is not None:
            yield accession, "".join(sequence).upper()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fasta", type=Path)
    parser.add_argument("mapping", type=Path, help="TSV with accession and tax_id fields")
    parser.add_argument("output", type=Path, help="New output directory")
    parser.add_argument("--min-length", type=int, default=1000)
    args = parser.parse_args()
    if args.min_length < 1:
        parser.error("--min-length must be positive")

    try:
        with args.mapping.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            if not {"accession", "tax_id"} <= set(reader.fieldnames or []):
                raise ValueError("Mapping requires accession and tax_id columns")
            taxa = {}
            for row in reader:
                accession, taxon = (row["accession"] or "").strip(), (row["tax_id"] or "").strip()
                if not accession or not taxon.isdecimal() or int(taxon) <= 0 or accession in taxa:
                    raise ValueError(f"Invalid or duplicate accession mapping: {accession!r}")
                taxa[accession] = taxon

        retained = []
        sequence_keys = set()
        accessions = set()
        for accession, sequence in read_fasta(args.fasta):
            if accession in accessions or accession not in taxa:
                raise ValueError(f"Duplicate or unrecognized FASTA accession: {accession}")
            accessions.add(accession)
            taxon = taxa[accession]
            key = (taxon, sequence)
            if len(sequence) >= args.min_length and key not in sequence_keys:
                sequence_keys.add(key)
                retained.append((accession, taxon, sequence))
        if accessions != taxa.keys():
            raise ValueError("Mapping includes accessions absent from FASTA")
        if not retained:
            raise ValueError("No sequences passed the reference filter")

        args.output.mkdir()
        with (
            (args.output / "reference.fasta").open("w", encoding="utf-8") as fasta,
            (args.output / "seq2taxid.tsv").open("w", encoding="utf-8") as mapping,
        ):
            for accession, taxon, sequence in retained:
                fasta.write(f">{accession}\n{sequence}\n")
                mapping.write(f"{accession}\t{taxon}\n")
        print(f"Retained {len(retained)} of {len(accessions)} accessions")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
