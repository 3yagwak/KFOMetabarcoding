# KFOMetabarcoding

<img src="assets/kfometabarcoding.png" alt="KFOMetabarcoding logo" width="480">

KFOMetabarcoding profiles insect species from long Oxford Nanopore COI amplicons. The target amplicon is approximately 1,065 bp. This repository uses the prebuilt KFOMetabarcoding COI database to profile reads and evaluate species calls against known mock communities.

## Example Emu results

The `examples/` directory contains the Emu relative-abundance tables from the two eMock datasets.

| Sample | Emu output |
| --- | --- |
| eMock test 1 | [eMock_test1_rel-abundance.tsv](examples/eMock_test1_rel-abundance.tsv) |
| eMock test 2 | [eMock_test2_rel-abundance.tsv](examples/eMock_test2_rel-abundance.tsv) |

To score an example, provide a separate truth TSV with one expected species-level tax ID per row under the `tax_id` header. Run from the repository root with Python 3.10 or later.

~~~bash
python scripts/evaluate_mock.py --truth data/eMock_test1_truth.tsv \
  --profile examples/eMock_test1_rel-abundance.tsv
~~~

The evaluator counts a call at an estimated relative abundance of at least 0.05% by default. Precision is reported as JSON null if there are zero calls. The evaluator matches tax IDs exactly. The eMock test 2 profile contains multiple IDs labelled *Bactrocera dorsalis*. Check the reference taxonomy and reconcile IDs before interpreting the score at species level.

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

The manuscript, input FASTQ files, and mock truth tables are not included. Use the project-provided COI database and record its version with each analysis.

## Dependencies

- [Emu](https://github.com/treangenlab/emu) 3.5.1
- [NanoFilt](https://github.com/wdecoster/nanofilt) 2.8.0
