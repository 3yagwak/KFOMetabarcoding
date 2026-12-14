#!/usr/bin/env bash
set -euo pipefail

if (( $# < 2 || $# > 3 )); then
  echo "Usage: bash scripts/coi_tree.sh COI.fasta NEW_OUTPUT_DIR [THREADS]" >&2
  exit 2
fi
input=$1
output=$2
threads=${3:-4}
[[ -s "$input" && "$threads" =~ ^[1-9][0-9]*$ ]] || {
  echo "Provide a nonempty FASTA and a positive thread count." >&2
  exit 2
}
command -v mafft >/dev/null || { echo "MAFFT is required." >&2; exit 127; }
tree_program=$(command -v FastTree || command -v fasttree) || {
  echo "FastTree is required." >&2
  exit 127
}
mkdir -- "$output"
mafft --thread "$threads" "$input" > "$output/aligned.fasta" 2> "$output/mafft.log"
[[ -s "$output/aligned.fasta" ]]
"$tree_program" -nt "$output/aligned.fasta" > "$output/tree.nwk" 2> "$output/fasttree.log"
[[ -s "$output/tree.nwk" ]]
