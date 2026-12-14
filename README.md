# KFOMetabarcoding

<img src="assets/kfometabarcoding.png" alt="KFOMetabarcoding logo" width="480">

KFOMetabarcoding profiles insect species from long Oxford Nanopore COI amplicons. The target amplicon is approximately 1,065 bp. This repository uses the prebuilt KFOMetabarcoding COI database to profile reads and evaluate species calls against known mock communities.

## Quick check with synthetic profiles

Run from the repository root with Python 3.10 or later.

~~~bash
python scripts/evaluate_mock.py --truth examples/truth.tsv \
  --profile examples/mock-profile.tsv
~~~

The tables are synthetic fixtures. The expected F1 score is 1.0. At the default threshold, a species call needs an estimated relative abundance of at least 0.05% (fraction 0.0005). A sample with zero calls has undefined precision, reported as JSON null.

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

Input reads should be basecalled and demultiplexed. The profiling script uses NanoFilt with minimum mean read quality 15 and a length window of 600–1,600 bases, then runs Emu in ONT mapping mode. Use a fresh output directory for each run. The truth file is a tab-separated table with one positive species-level tax ID per row under the tax_id header. Use the unthresholded Emu abundance table for evaluation.

## Use the prebuilt KFOMetabarcoding COI database

Provide the project database directory as the second argument to the profiling script. The directory must contain the Emu-ready files shown below. The path is configurable and can point to a database stored outside this repository.

~~~text
data/emu-coi/
  species_taxid.fasta
  taxonomy.tsv
~~~

## Study inputs

The manuscript, raw study reads, and mock composition metadata are not included. Use the project-provided COI database and record its version with each analysis.

## Dependencies

- [Emu](https://github.com/treangenlab/emu) 3.5.1
- [NanoFilt](https://github.com/wdecoster/nanofilt) 2.8.0
