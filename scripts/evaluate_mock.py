"""Score species calls from Emu profiles against a known mock composition."""

import argparse
import csv
import json
import math
from pathlib import Path


def read_truth(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if "tax_id" not in (reader.fieldnames or []):
            raise ValueError(f"{path}: expected a tax_id column")
        taxa = [(row["tax_id"] or "").strip() for row in reader]
    if not taxa or any(not taxon.isdecimal() or int(taxon) <= 0 for taxon in taxa):
        raise ValueError(f"{path}: expected at least one positive species tax ID")
    if len(set(taxa)) != len(taxa):
        raise ValueError(f"{path}: duplicate truth tax IDs")
    return set(taxa)


def read_calls(path, threshold):
    calls = set()
    seen = set()
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        fields = set(reader.fieldnames or [])
        if not {"tax_id", "abundance"} <= fields:
            raise ValueError(f"{path}: expected tax_id and abundance columns")
        for row in reader:
            taxon = (row["tax_id"] or "").strip()
            if not taxon.isdecimal() or int(taxon) <= 0:
                continue  # Emu can report unmapped and unclassified reads.
            if "species" in fields and (row["species"] or "").strip().lower() in {
                "", "na", "nan", "none", "unclassified"
            }:
                continue
            if taxon in seen:
                raise ValueError(f"{path}: duplicate tax ID {taxon}")
            seen.add(taxon)
            try:
                abundance = float(row["abundance"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"{path}: invalid abundance for {taxon}") from error
            if not math.isfinite(abundance) or not 0 <= abundance <= 1:
                raise ValueError(f"{path}: abundance must be a fraction between 0 and 1")
            if abundance > 0 and abundance >= threshold:
                calls.add(taxon)
    return calls


def score(truth, calls):
    tp = truth & calls
    fp = calls - truth
    fn = truth - calls
    return {
        "tp": len(tp),
        "fp": len(fp),
        "fn": len(fn),
        "precision": len(tp) / len(calls) if calls else None,
        "recall": len(tp) / len(truth),
        "f1": 2 * len(tp) / (2 * len(tp) + len(fp) + len(fn)),
        "tp_tax_ids": sorted(tp, key=int),
        "fp_tax_ids": sorted(fp, key=int),
        "fn_tax_ids": sorted(fn, key=int),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--short-profile", type=Path)
    parser.add_argument("--threshold", type=float, default=0.0005)
    args = parser.parse_args()
    if not 0 <= args.threshold <= 1:
        parser.error("--threshold must be a fraction between 0 and 1")
    try:
        truth = read_truth(args.truth)
        result = {
            "threshold_fraction": args.threshold,
            "profile": score(truth, read_calls(args.profile, args.threshold)),
        }
        if args.short_profile:
            result["short_profile"] = score(truth, read_calls(args.short_profile, args.threshold))
            result["f1_difference"] = result["profile"]["f1"] - result["short_profile"]["f1"]
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
