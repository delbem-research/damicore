# DAMICORE

[![PyPI](https://img.shields.io/pypi/v/damicore)](https://pypi.org/project/damicore/)
[![Python versions](https://img.shields.io/pypi/pyversions/damicore)](https://pypi.org/project/damicore/)
[![License](https://img.shields.io/pypi/l/damicore)](LICENSE)
[![Documentation](https://img.shields.io/badge/docs-delbem--research.github.io-blue)](https://delbem-research.github.io/damicore/)
[![CI](https://github.com/delbem-research/damicore/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/delbem-research/damicore/actions/workflows/ci.yml)

DAMICORE clusters local files, or the rows or columns of a local dataset,
through canonical serialization, exact Normalized Compression Distance (NCD),
deterministic Neighbor Joining, and FastGreedy community detection. What each
of those four stages computes, where the definition comes from, and what this
implementation does not take from its source, is stated stage by stage under
[the method](https://delbem-research.github.io/damicore/method/index.html).

Objects come from one of two sources. A **dataset** is split by column or by
row: delimited text (`.csv`, `.tsv`, `.txt`, any single-character delimiter) or
an `.xlsx`/`.xlsm` worksheet. A **files** source takes files or a directory of
files that already are the objects, text or binary, with nothing to split.

```bash
pip install damicore
```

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

The default exact algorithm accepts at most 1,000 objects, 500,000 pairs, and
512 MiB per matrix. What decides feasibility is how many objects the source
produces, not how many bytes it holds, so a multi-gigabyte dataset with tens of
columns is feasible while the same file split into millions of rows is rejected
during preflight. See [scalability](docs/scalability.md) before raising a limit.

Runs are content-addressed, checkpointed, resumable, and verified before they
become `completed`. Internal paths are contained in the run directory, JSON
writes are atomic, and completed artifacts are hash-checked by `load_result`.
See [quickstart](docs/quickstart.md), [input contract](docs/input-contract.md),
[artifact contract](docs/artifacts.md), and [scalability](docs/scalability.md).

The five public distributions are `damicore`, `damicore-normalizer`,
`damicore-distance`, `damicore-tree-builder`, and `damicore-clusterizer`.
Stage packages do not import one another. `synthetic-data` is workspace-only
and is never published.

What the library does not implement yet, and the audited evidence behind that list, are
[docs/roadmap.md](docs/roadmap.md) and
[docs/method/evidence.md](docs/method/evidence.md).

For Colab, process and checkpoint on local `/content`, then use `result.save`
to copy completed artifacts to a mounted Drive destination. DAMICORE never
imports `google.colab`, accesses the network, or uploads data.

## Citation

If you use this code in scientific works, please cite:

> Lopes, E. P., Tokuda, E. K., & Delbem, A. C. B. (2026). *DAMICORE*
> (Version 0.7.3) [Computer software].
> https://pypi.org/project/damicore/

The DAMICORE methodology was originally introduced in:

> Sanches, A. K., Cardoso, J. M. P., & Delbem, A. C. B. (2011).
> “Identifying Merge-Beneficial Software Kernels for Hardware Implementation.”
> *2011 International Conference on Reconfigurable Computing and FPGAs
> (ReConFig)*, 74–79.
> https://doi.org/10.1109/ReConFig.2011.51

Complete machine-readable citation metadata, including author ORCIDs,
project metadata, the original methodological publication, and references to
earlier implementations that contributed to or served as methodological
references for the current software, is available in
[`CITATION.cff`](CITATION.cff).

## Development

```bash
make install
make check
make test
make build
```

Python 3.11–3.14 is supported. Contributor rules live in [AGENTS.md](AGENTS.md) and the
behavior they govern is fixed by the test suite; the reasoning behind the design is
recorded in [docs/decisions/](docs/decisions). Publishing a version is documented in
[docs/releasing.md](docs/releasing.md).
