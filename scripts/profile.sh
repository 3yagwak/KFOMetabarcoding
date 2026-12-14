#!/usr/bin/env bash
set -euo pipefail

if (( $# < 3 || $# > 4 )); then
  echo "Usage: bash scripts/profile.sh READS.fastq[.gz] EMU_DB NEW_OUTPUT_DIR [THREADS]" >&2
  exit 2
fi

reads=$1
database=$2
output=$3
threads=${4:-4}

[[ -s "$reads" && -s "$database/species_taxid.fasta" && -s "$database/taxonomy.tsv" ]] || {
  echo "Expected a nonempty FASTQ and an Emu database containing species_taxid.fasta and taxonomy.tsv." >&2
  exit 2
}
[[ "$threads" =~ ^[1-9][0-9]*$ ]] || { echo "Expected a positive thread count." >&2; exit 2; }
command -v emu >/dev/null || { echo "Emu is required." >&2; exit 127; }
command -v NanoFilt >/dev/null || { echo "NanoFilt is required." >&2; exit 127; }

mkdir -- "$output"
if [[ "$reads" == *.gz ]]; then
  gzip -cd -- "$reads" | NanoFilt -q 15 -l 600 --maxlength 1600 > "$output/filtered.fastq"
else
  NanoFilt -q 15 -l 600 --maxlength 1600 < "$reads" > "$output/filtered.fastq"
fi
reads="$output/filtered.fastq"
[[ -s "$reads" ]] || { echo "No reads passed NanoFilt." >&2; exit 1; }

emu abundance "$reads" --db "$database" --type map-ont --threads "$threads" \
  --keep-files --keep-counts --min-abundance 0.0001 --output-dir "$output" --output-basename kfom
