#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: bash scripts/profile.sh READS.fastq[.gz] EMU_DB NEW_OUTPUT_DIR [THREADS] [-q QUALITY] [-l MIN_BP] [--maxlength MAX_BP]"
  echo "Defaults: 4 threads, -q 20 -l 600 --maxlength 1600"
}
die() { echo "$1" >&2; usage >&2; exit 2; }
if [[ ${1:-} == --help || ${1:-} == -h ]]; then usage; exit 0; fi
(( $# >= 3 )) || die "Missing required arguments."
reads=$1
database=$2
output=$3
shift 3
threads=4
quality=20
minimum=600
maximum=1600
if (( $# )) && [[ $1 != -* ]]; then threads=$1; shift; fi
while (( $# )); do
  (( $# >= 2 )) || die "Missing value for $1"
  case "$1" in
    -q|--quality) quality=$2 ;;
    -l|--length) minimum=$2 ;;
    --maxlength) maximum=$2 ;;
    *) die "Unknown option: $1" ;;
  esac
  shift 2
done
[[ $threads =~ ^[1-9][0-9]*$ ]] || die "Expected a positive thread count."
[[ $quality =~ ^[0-9]+([.][0-9]+)?$ ]] || die "Quality must be a nonnegative number."
[[ $minimum =~ ^[1-9][0-9]*$ && $maximum =~ ^[1-9][0-9]*$ ]] || die "Lengths must be positive integers."
(( minimum <= maximum )) || die "Minimum length exceeds maximum length."
[[ -s "$reads" && -s "$database/species_taxid.fasta" && -s "$database/taxonomy.tsv" ]] ||
  die "Expected a nonempty FASTQ and an Emu database containing species_taxid.fasta and taxonomy.tsv."
command -v emu >/dev/null || { echo "Emu is required." >&2; exit 127; }
command -v NanoFilt >/dev/null || { echo "NanoFilt is required." >&2; exit 127; }

mkdir -- "$output"

stream_reads() {
  if [[ "$reads" == *.gz ]]; then
    gzip -cd -- "$reads"
  else
    cat -- "$reads"
  fi
}

count_reads() {
  LC_ALL=C awk 'END {
    if (NR % 4) { print "Incomplete four-line FASTQ record" > "/dev/stderr"; exit 1 }
    printf "%.0f\n", NR / 4
  }'
}

profile() {
  trap 'echo "Analysis failed. See analysis.log for details." >&2' ERR
  echo "[1/3] Counting input reads: $reads"
  total=$(stream_reads | count_reads)
  echo "Input reads: $total"
  (( total > 0 )) || { echo "Empty FASTQ input." >&2; exit 1; }

  echo "[2/3] Running NanoFilt -q $quality -l $minimum --maxlength $maximum"
  filtered="$output/filtered.fastq"
  stream_reads | NanoFilt -q "$quality" -l "$minimum" --maxlength "$maximum" > "$filtered"
  kept=$(count_reads < "$filtered")
  rate=$(LC_ALL=C awk -v n="$kept" -v t="$total" 'BEGIN {printf "%.2f", 100*n/t}')
  echo "NanoFilt completed. Retained: $kept | Removed: $((total-kept)) | Retention: $rate%"
  {
    printf 'input_reads\tretained_reads\tremoved_reads\tretention_percent\tmin_quality\tmin_length_bp\tmax_length_bp\n'
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$total" "$kept" "$((total-kept))" "$rate" "$quality" "$minimum" "$maximum"
  } > "$output/filtering_summary.tsv"
  (( kept > 0 )) || { echo "No reads passed NanoFilt." >&2; exit 1; }

  echo "[3/3] Running Emu taxonomic classification ($threads threads)"
  awk '/^>/{n++} END{print "Reference sequences:", n+0}' "$database/species_taxid.fasta"
  emu abundance "$filtered" --db "$database" --type map-ont --threads "$threads" \
    --keep-files --keep-counts --min-abundance 0.0001 --output-dir "$output" --output-basename kfom 2>&1 |
    LC_ALL=C awk -v kept="$kept" '
      {print; fflush()}
      /^Mapped read count: [0-9]+[[:space:]]*$/ {mapped=$NF}
      END {if (mapped != "") printf "Mapping rate (filtered reads): %.2f%%\n", 100*mapped/kept}'
  echo "Analysis completed. Results: $output"
}

profile 2>&1 | tee "$output/analysis.log"
