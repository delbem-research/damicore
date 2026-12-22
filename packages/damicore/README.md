# damicore

DAMICORE clusters local files, or the rows or columns of a local dataset, without
asking you to pick a feature representation or a number of clusters. It serializes
each object canonically, measures every pair with exact Normalized Compression
Distance (NCD), builds a deterministic Neighbor Joining tree, and cuts communities
out of that tree with FastGreedy.

What one object is comes from `source_kind`, and nothing else changes with it:

| `source_kind` | Input | One object is |
|---|---|---|
| `delimited` (default) | `.csv`, `.tsv`, `.txt` — any single-character delimiter | one column, or one row |
| `xlsx` | an `.xlsx`/`.xlsm` worksheet | one column, or one row |
| `files` | files, a directory, or both | one file, bytes unchanged |

A setting that belongs to another source is rejected rather than ignored: `--split`
on a file corpus, or `--delimiter` on a worksheet, is a configuration error.

This distribution is the complete pipeline and the only one with a command line.
The four stage distributions — `damicore-normalizer`, `damicore-distance`,
`damicore-tree-builder`, `damicore-clusterizer` — are Python APIs that can be
installed and used on their own.

```bash
pip install damicore
```

## Python

This example creates its own inputs and results in a temporary directory.
They are removed when the example finishes. The main guard lets worker
processes import the script safely.

```python
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from damicore import estimate, load_result, run

if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        root = Path(directory)
        dataset = root / "dataset.csv"
        with dataset.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["north", "south", "east", "west"])
            writer.writerows([(12, 23, 13, 21), (14, 25, 15, 24), (11, 22, 12, 20)])

        # Each column is one object.
        print(estimate(dataset, split="columns").model_dump())
        result = run(dataset, split="columns", output_dir=root / "results" / "columns")
        print(result.membership)
        print(result.clusters)
        print(result.tree_newick)
        print(result.distance_matrix.head())
        run_dir = result.artifacts.run_dir
        result.close()

        restored = load_result(run_dir)
        print(restored.membership)
        restored.close()

        # Each file is one object.
        corpus = root / "corpus"
        corpus.mkdir()
        (corpus / "oak.txt").write_text("Oak trees grow from acorns.", encoding="utf-8")
        (corpus / "pine.txt").write_text("Pine trees grow from seeds in cones.", encoding="utf-8")
        (corpus / "moon.txt").write_text("The Moon orbits Earth.", encoding="utf-8")
        files = run(corpus, source_kind="files", output_dir=root / "results" / "files")
        print(files.membership)
        files.close()
```

For Excel, skip the CSV creation step. Pass your workbook path and
`source_kind="xlsx"` to both `estimate` and `run`. Keep `split="columns"` and
set `sheet` to the worksheet name if the workbook has multiple sheets.

`estimate` reports the exact cost of a run — objects, pairs, matrix bytes, working
memory, free disk, and the bytes the compressor will read — without creating anything.
Call it before raising a limit.

The compressor is part of the distance, so choosing it changes the result. The default,
`compressor="ppmd"`, is PPMd variant I, the original DAMICORE compressor, which keeps the
shared distribution of large objects. `"lzma"` finds shared content at any size its
dictionary holds, `"bzip2"` sees both within its 900 kB block, and `"zlib"` and `"gzip"`
see 32 KiB, past which objects look unrelated. Each compressor takes only its own
settings — `ppmd_order`, `lzma_dictionary_bytes` and the like — and a setting written for
another compressor is rejected. `pairing="interleave"` pairs two objects in blocks of
`interleave_block_bytes` taken in turn, as the original DAMICORE could, so a compressor whose
window holds a block pair still matches aligned content of objects larger than the window;
`pairing="concat"`, the default, compresses one object after the other.

## Command line

Run this Bash example independently. It creates a fresh directory under
`results/` and prints its location so you can inspect the files afterward.

```bash
(
    set -e
    mkdir -p results
    work=$(mktemp -d results/example.XXXXXX)
    echo "$work"
    cd "$work"
    mkdir corpus
    echo "Oak trees grow from acorns." > corpus/oak.txt
    echo "Pine trees grow from seeds in cones." > corpus/pine.txt
    echo "The Moon orbits Earth." > corpus/moon.txt
    damicore run corpus --source files
)
```

For your own data, replace the paths in these commands with your files or directories.

```bash
damicore estimate dataset.csv --json
damicore run dataset.csv --split columns --output-dir ./results
damicore run dataset.xlsx --source xlsx --sheet measurements --split rows
damicore run ./corpus --source files --no-recursive
damicore run dataset.csv --compressor lzma --lzma-dictionary-bytes 67108864
damicore run ./corpus --source files --compressor zlib --pairing interleave
damicore run one.bin two.bin three.bin --source files
damicore --version
```

Progress and the artifact paths go to stderr. Only `estimate --json` writes to
stdout, so a shell pipeline reads one JSON document and nothing else.

### Exit codes

A failure is also one JSON line on stderr carrying a stable `code`, so a script can
branch on the status and log the reason.

| Status | Meaning |
|---:|---|
| 0 | Completed |
| 2 | Configuration or input rejected: a setting that does not apply to the source, a malformed dataset, or an unusable file corpus |
| 3 | A resource limit would be exceeded |
| 4 | A stage or an artifact failed; the `code` on stderr names which |
| 5 | The output directory conflicts, or a checkpoint does not match |
| 130 | Interrupted; the run is resumable |
| 141 | Terminated by a broken pipe (the SIGPIPE convention), e.g. when piping to `head` |

## Results

A run writes a versioned, hash-verified directory: the distance matrix as a
`float64` `.npy` memory map, the tree as JSON and Newick, cluster membership as CSV
and JSON, plus a manifest and a report. `load_result` reopens it, and an
interrupted run resumes from its checkpoints to the same bytes a fresh run would
have produced.

## Scale

The exact algorithm accepts at most 1,000 objects, 500,000 pairs and 512 MiB per
matrix by default. What decides feasibility is how many objects the source
produces, not how many bytes it holds: a multi-gigabyte dataset with tens of
columns is feasible, the same file split into millions of rows is not, and a file
corpus is bounded by its file count. Either way the run is rejected during
preflight rather than after hours of work.

Call `estimate` before raising a limit — it reports the exact cost without
creating anything. The complexity behind the gates is documented in
[scalability](https://github.com/delbem-research/damicore/blob/main/docs/scalability.md).

## Links

- Source, issues and full documentation:
  <https://github.com/delbem-research/damicore>
- Licensed under Apache-2.0.
