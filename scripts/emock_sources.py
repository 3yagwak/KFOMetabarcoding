"""Recover observed KFO source identifiers from four-line Badread FASTQ records."""
import argparse
from collections import Counter
import gzip
import re
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reads", type=Path)
    parser.add_argument("--counts", action="store_true", help="Include per-ID read counts")
    args = parser.parse_args()
    pattern = re.compile(r"_KFO_Insect_CO1_DB_(\d+)_")
    counts = Counter()
    total = missing = multiple = 0
    opener = gzip.open if args.reads.suffix == ".gz" else open
    with opener(args.reads, "rt") as handle:
        for header in handle:
            total += 1
            sequence = handle.readline().rstrip()
            separator = handle.readline()
            quality = handle.readline().rstrip()
            if (not header.startswith("@") or not separator.startswith("+")
                    or not sequence or len(sequence) != len(quality)):
                parser.error(f"Invalid FASTQ record {total}")
            ids = set(pattern.findall(header))
            if not ids:
                missing += 1
            if len(ids) > 1:
                multiple += 1
            counts.update(ids)
    if not counts:
        parser.error("No KFO source IDs found in the input headers")
    print(f"reads={total} missing_source={missing} multiple_sources={multiple}", file=sys.stderr)
    print("tax_id\treads" if args.counts else "tax_id")
    for taxon in sorted(counts, key=int):
        print(f"{taxon}\t{counts[taxon]}" if args.counts else taxon)


if __name__ == "__main__":
    main()
