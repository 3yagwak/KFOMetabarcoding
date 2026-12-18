#!/usr/bin/env bash
# Run from any directory with Bash and Conda available.
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd -P)
if (( $# > 1 )); then
  echo "Usage: bash setup.sh [EMU_DATABASE_DIRECTORY]" >&2
  exit 2
fi

archive="$root/database/KFOMetabarcoding_CO1_DB.tar.gz"
database="${1:-$root/data/emu-coi}"
if (( $# == 0 )) && [[ ! -e "$database" && ! -L "$database" ]]; then
  mkdir -p "$root/data"
  staging=$(mktemp -d "$root/data/emu-coi.XXXXXXXX")
  trap 'rm -rf -- "$staging"' EXIT
  tar -xzf "$archive" -C "$staging" species_taxid.fasta taxonomy.tsv
  [[ -s "$staging/species_taxid.fasta" && -s "$staging/taxonomy.tsv" ]]
  mv -Tn "$staging" "$database"
fi
if [[ ! -s "$database/species_taxid.fasta" || ! -s "$database/taxonomy.tsv" ]]; then
  echo "Expected species_taxid.fasta and taxonomy.tsv in $database" >&2
  exit 1
fi
database=$(cd "$database" && pwd -P)
echo "Using COI database at $database"

cd "$root"
command -v conda >/dev/null || { echo "Conda is required." >&2; exit 1; }
conda env update --name kfometabarcoding --file environment.yml
for sample in eMock_test1 eMock_test2; do
  conda run -n kfometabarcoding python scripts/evaluate_mock.py \
    --truth "examples/${sample}_truth.tsv" \
    --profile "examples/${sample}_rel-abundance.tsv" >/dev/null
  echo "$sample profile evaluation completed"
done

if (( $# )); then
  mkdir -p data
  if [[ -e data/emu-coi || -L data/emu-coi ]]; then
    if [[ ! data/emu-coi -ef "$database" ]]; then
      echo "data/emu-coi already points to a different location. Existing files preserved." >&2
      exit 1
    fi
  else
    ln -s "$database" data/emu-coi
  fi
fi
echo "Activate with: conda activate kfometabarcoding"
