"""Compare Emu calls with expected identifiers using exact tax_id matches."""

import argparse
import csv
import json
import math
import sys
from tempfile import TemporaryDirectory
from pathlib import Path


def read_truth(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if "tax_id" not in (reader.fieldnames or []):
            raise ValueError(f"{path}: expected a tax_id column")
        taxa = [(row["tax_id"] or "").strip() for row in reader]
    if not taxa or any(not taxon.isdecimal() or int(taxon) <= 0 for taxon in taxa):
        raise ValueError(f"{path}: expected at least one positive reference ID")
    if len(set(taxa)) != len(taxa):
        raise ValueError(f"{path}: duplicate truth tax IDs")
    return set(taxa)


def read_profile(path):
    records = {}
    seen = set()
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        fields = set(reader.fieldnames or [])
        if not {"tax_id", "abundance"} <= fields:
            raise ValueError(f"{path}: expected tax_id and abundance columns")
        species_field = next((field for field in fields if field.lower() == "species"), None)
        for row in reader:
            taxon = (row["tax_id"] or "").strip()
            if not taxon.isdecimal() or int(taxon) <= 0:
                continue  # Emu can report unmapped and unclassified reads.
            if species_field and (row[species_field] or "").strip().lower() in {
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
            records[taxon] = {key.lower(): value for key, value in row.items() if key}
    return records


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


def default_output(profile):
    if profile.name == "kfom_rel-abundance.tsv":
        return profile.parent
    sample = profile.stem.removesuffix("_rel-abundance")
    return Path("results") / "evaluation" / sample


def write_reports(directory, result, records, inputs):
    metrics = result["profile"]
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as temp:
        stage = Path(temp)
        (stage / "evaluation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        columns = ["tp", "fp", "fn", "precision", "recall", "f1"]
        with (stage / "evaluation_metrics.tsv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, delimiter="\t")
            writer.writerow(["threshold_fraction", *columns])
            writer.writerow([result["threshold_fraction"], *[metrics[key] for key in columns]])

        detected = sorted(metrics["tp_tax_ids"] + metrics["fp_tax_ids"], key=int)
        extra = set(metrics["fp_tax_ids"])
        tables = {
            "detected_taxa.tsv": detected,
            "false_positive.tsv": metrics["fp_tax_ids"],
            "false_negative.tsv": metrics["fn_tax_ids"],
        }
        for filename, identifiers in tables.items():
            with (stage / filename).open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle, delimiter="\t")
                writer.writerow(["tax_id", "genus", "species", "abundance", "status"])
                for taxon in identifiers:
                    row = records.get(taxon, {})
                    status = "FP" if taxon in extra else "TP"
                    if filename == "false_negative.tsv":
                        status = "FN"
                    writer.writerow([taxon, row.get("genus"), row.get("species"),
                                     row.get("abundance"), status])

        for report in stage.iterdir():
            target = directory / report.name
            if target.is_dir() or target.resolve() in inputs:
                raise ValueError(f"Cannot overwrite {target}")
        for report in stage.iterdir():
            report.replace(directory / report.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--threshold", type=float, default=0.0005)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--output-dir", type=Path, help="Directory for JSON and TSV reports")
    output.add_argument("--stdout-only", action="store_true", help="Print JSON without writing reports")
    args = parser.parse_args()
    if not 0 <= args.threshold <= 1:
        parser.error("--threshold must be a fraction between 0 and 1")
    try:
        truth = read_truth(args.truth)
        records = read_profile(args.profile)
        calls = {taxon for taxon, row in records.items()
                 if float(row["abundance"]) > 0 and float(row["abundance"]) >= args.threshold}
        result = {
            "threshold_fraction": args.threshold,
            "profile": score(truth, calls),
        }
        if not args.stdout_only:
            directory = args.output_dir or default_output(args.profile)
            write_reports(directory, result, records, {args.truth.resolve(), args.profile.resolve()})
            print(f"Reports saved in {directory}", file=sys.stderr)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
