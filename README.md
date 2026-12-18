# KFOMetabarcoding

<img src="assets/kfometabarcoding.png" alt="KFOMetabarcoding logo" width="480">

**Long-read COI metabarcoding for insect identification in processed foods**

KFOMetabarcoding uses Oxford Nanopore reads from an approximately 1,065 bp region of the mitochondrial cytochrome c oxidase subunit I (COI) gene to identify insects in mixed samples. The study combines a curated reference database, long-amplicon sequencing and taxonomic profiling with Emu.

The manuscript describes a reference collection of 6,678 COI sequences representing 4,441 species, six genomic DNA mock communities prepared from a panel of 11 insect species, and 16 commercial products. These numbers describe distinct stages of the study. The examples below are **two Badread simulations**. They illustrate how to inspect and score the computational results.

## Quick start

Clone the repository to download all Python and shell scripts, both eMock FASTQ files and the example tables. Run the following commands in a Bash shell with Conda initialized.

~~~bash
git clone https://github.com/3yagwak/KFOMetabarcoding.git
cd KFOMetabarcoding
bash setup.sh
conda activate kfometabarcoding
~~~

For an existing clone, run `git pull --ff-only` from the repository root before setup. The [setup script](setup.sh) creates or updates the Conda environment and runs both example profile evaluations. Run the analysis commands from the repository root.

**COI database.** The current checkout requires a separate copy of the prebuilt study database for read profiling. If you already have it, run `bash setup.sh /path/to/emu-coi` in place of `bash setup.sh`. The script checks for both database files and links the directory locally at `data/emu-coi`. It also detects a bundled `database/` directory or a previously linked database. With no database installed, you can still evaluate the supplied tables.

## Example datasets

| Simulation | Input reads | Expected reference IDs | Emu profile |
| --- | --- | --- | --- |
| eMock 1 | [FASTQ.gz](examples/eMock_test1.fastq.gz) · 67,088 reads | [10 IDs](examples/eMock_test1_truth.tsv) | [TSV](examples/eMock_test1_rel-abundance.tsv) |
| eMock 2 | [FASTQ.gz](examples/eMock_test2.fastq.gz) · 66,689 reads | [10 IDs](examples/eMock_test2_truth.tsv) | [TSV](examples/eMock_test2_rel-abundance.tsv) |

### Recover source IDs from simulated reads

The [source extraction script](scripts/emock_sources.py) parses only the header of each four-line FASTQ record. Run from the repository root with Python 3.10 or later.

~~~bash
mkdir -p results
for sample in eMock_test1 eMock_test2; do
  python scripts/emock_sources.py "examples/$sample.fastq.gz" > "results/${sample}_truth.tsv"
  diff -u "examples/${sample}_truth.tsv" "results/${sample}_truth.tsv"
done
~~~

Use `--counts` to report the number of reads carrying each ID. A read contributes once to each distinct ID in its header. Headers without a recognised source ID are excluded from the table. The script reports both cases on standard error.

| Dataset | Headers without a source ID | Headers with multiple distinct IDs |
| --- | ---: | ---: |
| eMock 1 | 71 | 15 |
| eMock 2 | 67 | 20 |

These tables capture sources observed in the simulated reads. A reference that generated no reads would require the original simulation manifest to identify.

### Evaluate the supplied profiles

Run these commands from the repository root with Python 3.10 or later. This step uses the Python standard library and the supplied tables.

~~~bash
python scripts/evaluate_mock.py --truth examples/eMock_test1_truth.tsv --profile examples/eMock_test1_rel-abundance.tsv
python scripts/evaluate_mock.py --truth examples/eMock_test2_truth.tsv --profile examples/eMock_test2_rel-abundance.tsv
~~~

Each truth table contains the unique numeric identifiers following `_KFO_Insect_CO1_DB_` and preceding the next underscore in the corresponding Badread FASTQ headers. These identifiers were extracted independently of the Emu predictions. They refer to entries in the study database. The tables encode presence only.

The [evaluation script](scripts/evaluate_mock.py) matches `tax_id` values exactly. By default, it retains calls with an estimated relative abundance of at least 0.05% (`--threshold 0.0005`). Supply the full Emu profile before applying this cutoff.

| Simulation | True positives | Extra IDs | Missed IDs | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| eMock 1 | 10 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| eMock 2 | 10 | 7 | 0 | 0.588 | 1.000 | 0.741 |

**Interpretation.** In eMock 2, the simulated reads include reference ID 1375. Emu reports this ID and seven additional IDs above the cutoff with the same taxonomic label, *Bactrocera dorsalis*. The seven additional IDs count as false positives under exact ID matching. They represent a single shared species label. Species-level evaluation requires a validated mapping from reference IDs to species and an explicit rule for aggregating abundance before thresholding. The scores above describe reference ID recovery in these two simulations.

Precision is the fraction of reported IDs present in the expected set. Recall is the fraction of expected IDs recovered. F1 is their harmonic mean. The script reports the corresponding ID lists in JSON and returns `null` for precision when no calls pass the threshold.

## Profile experimental COI amplicons

### Software and reference database

The [environment file](environment.yml) lists the software installed during setup. The [profiling script](scripts/profile.sh) requires a prebuilt, Emu-compatible KFOMetabarcoding COI database. Set the second argument to the directory containing both files.

| File | Contents |
| --- | --- |
| `species_taxid.fasta` | COI reference sequences with identifiers in the FASTA headers |
| `taxonomy.tsv` | Taxonomic lineages keyed by the corresponding identifiers |

### Read filtering and taxonomic assignment

Use one basecalled, demultiplexed FASTQ file per sample. The following example assumes that the database is available at `data/emu-coi`. The final argument specifies eight mapping threads.

~~~bash
mkdir -p results
bash scripts/profile.sh examples/eMock_test1.fastq.gz data/emu-coi results/eMock_test1 8
~~~

Use a new sample output directory for each run. The script accepts compressed or uncompressed FASTQ files.

| Step | Software and parameters | Output |
| --- | --- | --- |
| Read quality and length filtering | [NanoFilt](https://github.com/wdecoster/nanofilt) 2.8.0 · `-q 15 -l 600 --maxlength 1600` | `filtered.fastq` |
| Taxonomic profiling | [Emu](https://github.com/treangenlab/emu) 3.5.1 · `--type map-ont` | `kfom_rel-abundance.tsv` |

NanoFilt retains reads with a mean quality score of at least 15 and lengths of 600–1,600 bases. Emu estimates relative abundance from the filtered reads. The 0.05% reporting threshold is applied separately during evaluation. Relative abundance estimates describe the recovered amplicon composition. Differences in amplification efficiency limit inference about ingredient mass fractions.

Emu retains the SAM alignment file and includes estimated counts in the output. Its additional abundance table uses a cutoff of 0.0001 (0.01%). Use the full profile for the separate 0.05% evaluation.

## COI sequence validation

### Orient mapped reads for comparison with Sanger sequences

Use the exact reference name from the third column of the Emu SAM file. The following example lists the available names and prompts for the focal reference.

~~~bash
sam=results/eMock_test1/kfom_emu_alignments.sam
awk '!/^@/ && $3 != "*" {print $3}' "$sam" | sort -u
read -r -p "Reference name: " reference
python scripts/orient_reads.py "$sam" --reference "$reference" > results/oriented.fasta
~~~

The [orientation script](scripts/orient_reads.py) exports primary mapped reads for one reference. SAM stores reverse-strand sequences in alignment orientation. The script preserves that orientation and excludes unmapped, secondary and supplementary records. The output contains individual sequences. Mapping to a reference alone does not establish a species assignment.

### Align COI sequences and infer a nucleotide tree

Prepare a FASTA file with unique, whitespace-free identifiers for the focal Sanger sequences and homologous COI references in the same orientation. Supply this file separately for the commercial product analysis.

~~~bash
mkdir -p results
bash scripts/coi_tree.sh data/product_COI.fasta results/product_tree 8
~~~

The [tree script](scripts/coi_tree.sh) aligns sequences with MAFFT and runs FastTree with `-nt` to infer an approximate maximum-likelihood tree. The new output directory contains `aligned.fasta`, `tree.nwk` and logs for both programs. Record the installed MAFFT and FastTree versions with the analysis.

## Scope and reproducibility

The example evaluation can be reproduced directly from the files in this repository. Regenerating profiles from FASTQ requires the study COI database, which is currently absent from this repository. The original simulation analysis used fastp for adapter trimming. The NanoFilt command above demonstrates the experimental read-processing workflow on an example input. Its output may differ from the archived simulation profile.

The experimental DNA mock and commercial product datasets are outside this example collection. Record the database version, software versions, filtering settings and sample identifiers with each analysis.

## Software references

- Wick RR. Badread: simulation of error-prone long reads. *Journal of Open Source Software* (2019). [Software](https://github.com/rrwick/Badread)
- De Coster W et al. NanoPack: visualizing and processing long-read sequencing data. *Bioinformatics* (2018). [Software](https://github.com/wdecoster/nanofilt)
- Curry KD et al. Emu: species-level microbial community profiling of full-length 16S rRNA Oxford Nanopore sequencing data. *Nature Methods* (2022). [Article](https://doi.org/10.1038/s41592-022-01520-4)
