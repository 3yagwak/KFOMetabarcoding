# KFOMetabarcoding

<img src="assets/kfometabarcoding.png" alt="KFOMetabarcoding logo" width="480">

**Long-read COI metabarcoding for insect identification in processed foods**

Our research team developed KFOMetabarcoding to identify insect species in processed foods and mixed samples. We use Oxford Nanopore sequencing to read an approximately 1,065 bp fragment of the mitochondrial cytochrome c oxidase subunit I (COI) gene. We then use Emu to compare the reads with our curated COI reference database.

We compiled 6,678 COI sequences representing 4,441 species. To evaluate species detection in mixtures of known composition, we prepared six mock communities using genomic DNA from a panel of 11 insect species. We also analysed 16 commercial products to compare the insects we detected with those listed on the labels.

## Quick start

We provide the analysis scripts, COI database and two simulated datasets in this repository. To download them and set up the software, run the following commands in a Bash shell with Conda initialised.

~~~bash
git clone https://github.com/3yagwak/KFOMetabarcoding.git
cd KFOMetabarcoding
bash setup.sh
conda activate kfometabarcoding
~~~

For an existing clone, run `git pull --ff-only` from the repository root before setup. The [setup script](setup.sh) creates or updates the Conda environment and runs both example profile evaluations. Run the analysis commands from the repository root.

**Our COI database** is available as a [compressed archive](database/KFOMetabarcoding_CO1_DB.tar.gz). On first use, `bash setup.sh` extracts the reference sequences and taxonomy table into `data/emu-coi/`. Subsequent runs reuse that directory. To use your own database, run `bash setup.sh /path/to/emu-coi` during initial setup.

## Example datasets

We generated two example datasets with Badread. For each simulation, we provide the reads, the reference IDs recovered from their headers and the corresponding Emu profile.

| Simulation | Input reads | Expected reference IDs | Emu profile |
| --- | --- | --- | --- |
| eMock 1 | [FASTQ.gz](examples/eMock_test1.fastq.gz) · 67,088 reads | [10 IDs](examples/eMock_test1_truth.tsv) | [TSV](examples/eMock_test1_rel-abundance.tsv) |
| eMock 2 | [FASTQ.gz](examples/eMock_test2.fastq.gz) · 66,689 reads | [10 IDs](examples/eMock_test2_truth.tsv) | [TSV](examples/eMock_test2_rel-abundance.tsv) |

### Recover source IDs from simulated reads

We recovered the source IDs directly from the Badread FASTQ headers, independently of the Emu results. To regenerate the ID lists and compare them with the supplied tables, run our [source extraction script](scripts/emock_sources.py) with Python 3.10 or later.

~~~bash
mkdir -p results
for sample in eMock_test1 eMock_test2; do
  python scripts/emock_sources.py "examples/$sample.fastq.gz" > "results/${sample}_truth.tsv"
  diff -u "examples/${sample}_truth.tsv" "results/${sample}_truth.tsv"
done
~~~

Use `--counts` to count reads by source ID. We count each distinct ID once per read and exclude headers with no recognised ID from the source table. The script reports the numbers of headers with missing or multiple IDs on standard error.

| Dataset | Headers without a source ID | Headers with multiple distinct IDs |
| --- | ---: | ---: |
| eMock 1 | 71 | 15 |
| eMock 2 | 67 | 20 |

The lists cover references represented in the reads. Identifying references that yielded no reads requires the original simulation manifest.

### Evaluate the supplied profiles

We use the [evaluation script](scripts/evaluate_mock.py) to compare the recovered source IDs with the IDs reported by Emu. You can run this step with Python 3.10 or later using the supplied tables.

~~~bash
python scripts/evaluate_mock.py --truth examples/eMock_test1_truth.tsv --profile examples/eMock_test1_rel-abundance.tsv
python scripts/evaluate_mock.py --truth examples/eMock_test2_truth.tsv --profile examples/eMock_test2_rel-abundance.tsv
~~~

We count IDs with an estimated relative abundance of at least 0.05% (`--threshold 0.0005`). Several reference IDs can share a species name, so these scores measure reference ID recovery.

### Evaluation reports

To evaluate a new run, use its full Emu profile and the matching truth table.

~~~bash
python scripts/evaluate_mock.py --truth examples/eMock_test1_truth.tsv --profile results/eMock_test1/kfom_rel-abundance.tsv
~~~

For `kfom_rel-abundance.tsv`, reports are saved beside the profile. For the two supplied profiles, reports go to `results/evaluation/eMock_test1/` and `results/evaluation/eMock_test2/`. A repeat run replaces the five reports in the same directory. Use `--output-dir PATH` to keep separate runs or `--stdout-only` to print JSON alone.

| Report | Contents |
| --- | --- |
| `evaluation.json` | Threshold, metrics and reference ID lists |
| `evaluation_metrics.tsv` | Threshold, TP, FP, FN, precision, recall and F1 |
| `detected_taxa.tsv` | All IDs above or at the threshold, labelled TP or FP |
| `false_positive.tsv` | Detected IDs absent from the truth table |
| `false_negative.tsv` | Expected IDs missing from the calls |

Taxonomy and abundance are copied from the profile when available. Abundance is a fraction. Empty sets produce header-only tables. Undefined precision appears as null in JSON and an empty cell in TSV.

## Profile experimental COI amplicons

### Software and reference database

We list the software dependencies in [environment.yml](environment.yml). Pass the directory containing both files below as the second argument to our [profiling script](scripts/profile.sh).

| File | Contents |
| --- | --- |
| `species_taxid.fasta` | COI reference sequences with identifiers in the FASTA headers |
| `taxonomy.tsv` | Taxonomic lineages keyed by the corresponding identifiers |

### Read filtering and taxonomic assignment

We process one basecalled, demultiplexed FASTQ file per sample. To try the workflow with eMock 1 and our bundled database, run the following command with eight mapping threads.

~~~bash
mkdir -p results
bash scripts/profile.sh examples/eMock_test1.fastq.gz data/emu-coi results/eMock_test1 8
~~~

Optionally set the minimum mean read quality (`-q`), minimum length (`-l`) and maximum length (`--maxlength`) after the thread count. Omitted options retain the defaults below. For example, to change only the quality threshold to Q15, run

~~~bash
bash scripts/profile.sh examples/eMock_test1.fastq.gz data/emu-coi results/eMock_test1_Q15 32 -q 15
~~~

Use a new sample output directory for each run. The script accepts compressed or uncompressed FASTQ files. We count four-line FASTQ records before and after NanoFilt. The terminal and `analysis.log` show each stage, including the filtering settings and Emu output. `filtering_summary.tsv` records the input, retained and removed read counts, retention percentage and filter settings. The mapping rate uses retained reads as the denominator.

| Step | Software and default parameters | Output |
| --- | --- | --- |
| Read quality and length filtering | [NanoFilt](https://github.com/wdecoster/nanofilt) 2.8.0 · `-q 20 -l 600 --maxlength 1600` | `filtered.fastq` |
| Taxonomic profiling | [Emu](https://github.com/treangenlab/emu) 3.5.1 · `--type map-ont` | `kfom_rel-abundance.tsv` |

By default, we use NanoFilt to retain reads with a mean quality score of at least 20 and a length of 600–1,600 bases. We then use Emu to estimate relative abundance. We interpret these estimates as the composition of the recovered amplicons because amplification efficiency can vary among species.

We retain the SAM alignments, estimated counts and full abundance profile. Emu also generates a table filtered at 0.01%. Use the full profile when applying the 0.05% evaluation threshold.

## COI sequence validation

When the species detected in commercial products differed from those declared on the labels, we used Sanger sequencing to check the COI assignments for products 10, 13 and 14.

### Orient mapped reads for comparison with Sanger sequences

Use the exact reference name from the third column of the Emu SAM file. The following example lists the available names and prompts for the focal reference.

~~~bash
sam=results/eMock_test1/kfom_emu_alignments.sam
awk '!/^@/ && $3 != "*" {print $3}' "$sam" | sort -u
read -r -p "Reference name: " reference
python scripts/orient_reads.py "$sam" --reference "$reference" > results/oriented.fasta
~~~

We use the [orientation script](scripts/orient_reads.py) to extract individual reads with primary alignments to the selected reference. The script preserves the alignment orientation recorded in SAM and excludes unmapped, secondary and supplementary records. We assess species identity separately by comparing COI sequences.

### Align COI sequences and infer a nucleotide tree

Prepare a FASTA file with unique, whitespace-free identifiers for the focal Sanger sequences and homologous COI references in the same orientation. Supply this file separately for the commercial product analysis.

~~~bash
mkdir -p results
bash scripts/coi_tree.sh data/product_COI.fasta results/product_tree 8
~~~

We align homologous COI sequences with MAFFT and infer an approximate maximum-likelihood tree with FastTree (`-nt`). Our [tree script](scripts/coi_tree.sh) writes the alignment (`aligned.fasta`), tree (`tree.nwk`) and logs to the output directory. Record the MAFFT and FastTree versions used for each analysis.

## Scope and reproducibility

You can reproduce the reference ID evaluation directly from the supplied tables. We used fastp to trim adapters in the original simulations. The NanoFilt example above applies our experimental read filters to simulated reads, so the resulting profile may differ from the archived Emu profile.

We provide the simulated datasets here. Reproducing the experimental analyses requires the DNA mock and commercial product data. For each run, record the database version, software versions, filtering settings and sample identifiers.

## Software references

- Wick RR. Badread: simulation of error-prone long reads. *Journal of Open Source Software* (2019). [Software](https://github.com/rrwick/Badread)
- De Coster W et al. NanoPack: visualizing and processing long-read sequencing data. *Bioinformatics* (2018). [Software](https://github.com/wdecoster/nanofilt)
- Curry KD et al. Emu: species-level microbial community profiling of full-length 16S rRNA Oxford Nanopore sequencing data. *Nature Methods* (2022). [Article](https://doi.org/10.1038/s41592-022-01520-4)
