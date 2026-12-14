#!/usr/bin/env bash
set -euo pipefail

if (( $# < 3 || $# > 5 )); then
  echo "Usage: bash scripts/profile.sh READS.fastq[.gz] EMU_DB NEW_OUTPUT_DIR [THREADS] [long|pretrimmed]" >&2
  exit 2
fi

reads=$1
database=$2
output=$3
threads=${4:-4}
mode=${5:-long}

[[ -s "$reads" && -s "$database/species_taxid.fasta" && -s "$database/taxonomy.tsv" ]] || {
  echo "Expected a nonempty FASTQ and an Emu database containing species_taxid.fasta and taxonomy.tsv." >&2
  exit 2
}
[[ "$threads" =~ ^[1-9][0-9]*$ ]] || { echo "Expected a positive thread count." >&2; exit 2; }
[[ "$mode" == long || "$mode" == pretrimmed ]] || { echo "Expected long or pretrimmed mode." >&2; exit 2; }
command -v emu >/dev/null || { echo "Emu is required." >&2; exit 127; }
if [[ "$mode" == long ]]; then
  command -v NanoFilt >/dev/null || { echo "NanoFilt is required in long mode." >&2; exit 127; }
fi

mkdir -- "$output"
if [[ "$mode" == long ]]; then
  if [[ "$reads" == *.gz ]]; then
    gzip -cd -- "$reads" | NanoFilt -q 15 -l 600 --maxlength 1600 > "$output/filtered.fastq"
  else
    NanoFilt -q 15 -l 600 --maxlength 1600 < "$reads" > "$output/filtered.fastq"
  fi
  reads="$output/filtered.fastq"
  [[ -s "$reads" ]] || { echo "No reads passed NanoFilt." >&2; exit 1; }
fi

emu abundance "$reads" --db "$database" --type map-ont --threads "$threads" \
  --output-dir "$output" --output-basename kfom
