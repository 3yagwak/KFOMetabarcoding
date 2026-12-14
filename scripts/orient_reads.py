"""Export primary mapped ONT reads in reference orientation from a SAM file."""
import argparse
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sam", type=Path)
    parser.add_argument("--reference", required=True, help="Exact SAM RNAME for the focal COI sequence")
    args = parser.parse_args()
    forward = reverse = 0
    seen = set()
    with args.sam.open() as handle:
        for line_number, line in enumerate(handle, 1):
            if line.startswith("@"):
                continue
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) < 11:
                parser.error(f"Malformed SAM line {line_number}")
            name, flag, reference = fields[:3]
            flag = int(flag)
            if reference != args.reference or flag & (4 | 256 | 2048):
                continue
            if flag & 1 or name in seen:
                parser.error(f"Expected a single primary alignment per ONT read: {name}")
            sequence = fields[9]
            if sequence == "*" or name == "*":
                parser.error(f"Missing read sequence or name at line {line_number}")
            seen.add(name)
            # SAM stores SEQ in alignment orientation, including for flag 0x10.
            if flag & 16:
                reverse += 1
            else:
                forward += 1
            print(f">{name}\n{sequence}")
    if not seen:
        parser.error("No primary alignments for this reference. Check the exact SAM RNAME.")
    print(f"forward={forward} reverse={reverse}", file=sys.stderr)


if __name__ == "__main__":
    main()
