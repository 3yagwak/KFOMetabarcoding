# KFOMetabarcoding

KFOMetabarcoding profiles insect species from long Oxford Nanopore COI amplicons. The target amplicon is approximately 1,065 bp. This repository contains a starter workflow for building an Emu reference from curated COI records, profiling reads, and evaluating species calls against known mock communities.

## Quick check with synthetic profiles

Run from the repository root with Python 3.10 or later.

~~~bash
python scripts/evaluate_mock.py --truth examples/truth.tsv \
  --profile examples/long-profile.tsv --short-profile examples/short-profile.tsv
~~~

The tables are hand-built fixtures. Expected F1 scores are 1.0 and 0.5, respectively. These scores verify the evaluator and do not represent a sequencing result. At the default threshold, a species call needs an estimated relative abundance of at least 0.05% (fraction 0.0005). A sample with zero calls has undefined precision, reported as JSON null.

## Profile experimental reads

Install the dependencies from environment.yml, then activate the environment.

~~~bash
conda env create -f environment.yml
conda activate kfometabarcoding
mkdir -p results

bash scripts/profile.sh data/mock01.fastq.gz data/emu-coi results/mock01 8
python scripts/evaluate_mock.py --truth data/mock01-truth.tsv \
  --profile results/mock01/kfom_rel-abundance.tsv
~~~

Input reads should be basecalled and demultiplexed. Long mode uses NanoFilt with minimum mean read quality 15 and a length window of 600–1,600 bases, then runs Emu in ONT mapping mode. Use a fresh output directory for each run. The truth file is a tab-separated table with one positive species-level tax ID per row under the tax_id header. Use the unthresholded Emu abundance table for evaluation.

## Prepare an Emu reference

Start with an already curated, consistently oriented COI FASTA and a matching tab-separated accession-to-species mapping with headers accession and tax_id. Include sequence versions where available. The filter removes sequences shorter than 1,000 bp and exact duplicates within the same species. Identical sequences shared between different species are retained so that taxonomic ambiguity is visible. Provide a matching species-level taxonomy TSV for the Emu build step.

~~~bash
python scripts/filter_reference.py data/curated-coi.fasta data/accession-map.tsv data/filtered-coi
emu build-database data/emu-coi --sequences data/filtered-coi/reference.fasta \
  --seq2tax data/filtered-coi/seq2taxid.tsv --taxonomy-list data/taxonomy.tsv
~~~

The workflow starts after retrieval, COI extraction from mitochondrial assemblies, and taxonomic curation. To reproduce the manuscript database, use the archived accession list and database snapshot once they are available.

## Compare long and short COI windows

For a paired length comparison, align reads and reference sequences to the same coordinate system and define the short region contained within the long amplicon. Keep shared read IDs and matched reference accessions. Apply the long-read quality filter before trimming so that the 600-base filter does not discard deliberately shortened reads. Create an Emu database for each window and run both sets of preprocessed reads with the pretrimmed mode.

~~~bash
bash scripts/profile.sh data/mock01-long-matched.fastq.gz data/emu-long results/long 8 pretrimmed
bash scripts/profile.sh data/mock01-short-matched.fastq.gz data/emu-short results/short 8 pretrimmed
python scripts/evaluate_mock.py --truth data/mock01-truth.tsv \
  --profile results/long/kfom_rel-abundance.tsv \
  --short-profile results/short/kfom_rel-abundance.tsv
~~~

The comparison scores profiles for each mock replicate. Window extraction is an upstream step. Hold out independent query accessions when assessing reference assignment. A paired computational comparison measures the contribution of sequence span and should be interpreted separately from amplification-based short versus long primer validation.

## Study inputs

The manuscript, raw study reads, curated reference snapshot, and mock composition metadata are not included in this starter. Study repository accessions and software release identifiers will be documented with the analysis release.

## Dependencies

- [Emu](https://github.com/treangenlab/emu) 3.5.1
- [NanoFilt](https://github.com/wdecoster/nanofilt) 2.8.0
