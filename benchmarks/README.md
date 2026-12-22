# Benchmarks

`benchmark_large_csv.py` covers the project's two resource measurements.

The large-input benchmark generates a 2 GiB, 64-column CSV, then measures preflight and
normalization separately. Only the normalization peak is held to the 1.5 GiB budget, because
that is the stage the budget covers: preflight scans the CSV without writing a
single object file, so it cannot stand in for the stage that does. Normalization writes the
objects, so the working set is roughly twice the CSV; `--target-bytes` scales it down when the
available disk cannot hold both.

Peak RSS comes from `ru_maxrss`, a high-water mark for the whole process. The normalization
figure therefore covers preflight too. That direction is deliberate for a budget: it can raise
a false alarm, never hide an overrun.

`--select` is required and takes exactly one measurement, never both. They cost very
differently — `large` needs multiple gigabytes of disk, `sweep` needs minutes of CPU — but the
reason one process runs one of them is the RSS reading: `ru_maxrss` is a whole-process
high-water mark, so a second measurement would report the first one's peak as its own.
`release.yml` runs `large` at the tag commit, where the RSS budget gates publication;
`benchmark.yml` dispatches either one.

The algorithm benchmark sweeps object counts 100, 250, 500, and 1,000, recording time, disk,
peak RSS, and pairs per second for each. `--objects` narrows the sweep and prints to stderr
what was dropped. Neighbor Joining is cubic in the object count, so each step of the sweep
costs several times the one before it and the full sweep takes minutes rather than seconds.

Measurements always go to stdout; `--output` also writes them as JSON to a path. The workflow
uses it and uploads the file as a run artifact, because the regression rule below compares
against earlier runs and stdout of a finished job cannot be read back. A budget breach is
reported after the measurements are written, so the failing numbers survive too.

Benchmarks are separate from the blocking test suite. Version 0.1 defines no portable time
threshold: a regression beyond 25% against the median of the last three runs on the same
runner is an alert, not an automatic block.

## Canonical cases

`ablation.py` measures whether the pipeline recovers groupings that are known because they
were planted. The cases are `synthetic_data.CASES`: every one is generated, so no dataset is
stored, and each declares its provenance, license and citation, without which `Case` refuses
to exist. They are development infrastructure under [ADR 0029](../docs/decisions/0029-the-pipeline-ends-at-a-verified-partition.md),
not a published package.

| Case | Objects | What the groups share | Claims recovery |
|---|---|---|---|
| `shared-token-columns` | 12 columns, 3 groups | a long token in every cell | yes |
| `own-vocabulary-columns` | 12 columns, 3 groups | words no other group uses | yes |
| `shared-vocabulary-columns` | 12 columns, 3 groups | only how often each shared word appears | no |
| `numeric-range-columns` | 12 columns, 3 groups | only the range their integers come from | no |
| `near-copy-files` | 9 files, 3 groups | a base file and two copies with 1 % of bytes changed | yes |

A case that claims recovery plants it by construction. Its test in `synthetic_data` checks
that each object's nearest neighbor under NCD is in its own group, independently of the
pipeline. A case that claims nothing has a deliberately weak signal and is measured, so a
change in what it recovers is seen without being declared a defect in the method.

Each row is a case under one configuration: compressor, pairing, and the number of groups
chosen by modularity or fixed at the planted count. A row records the run's `config_hash`,
the number of clusters, the adjusted Rand index against the planted grouping, and a digest
of the partition. The index is igraph's `compare_communities(method="adjusted_rand")`, and
the script checks it against a value worked by hand before it scores anything.

`--grid default` runs the pipeline's defaults; `--grid full` runs every compressor and
pairing the distance stage declares, read from its types, so a new one is measured without
an edit here. CI runs the default grid with `--check benchmarks/baseline.json` and fails when:

- under the baseline's codecs, any partition differs from the pinned one. The pipeline is
  deterministic for given codecs, so the tolerance is zero;
- a row is measured and not pinned, or pinned and not measured;
- a case that claims recovery scores below 1.0 under the default configuration, under any
  codecs.

Under other codecs the partitions are not compared, the other two rules still apply, and the
script says which codecs it saw. `--require-codecs` turns other codecs into a failure, and CI
passes it: a gate that compares no partition must not pass. The baseline is recorded under the
CI job's interpreter, the runner's own CPython 3.12, whose zlib is 1.3; uv's managed CPython
ships a newer zlib and only sees the notice. When the runner's codecs change, the job fails
until the baseline is recorded again. A change that moves a partition updates the baseline in
the same pull request, as a reviewed diff:

```bash
uv run python benchmarks/ablation.py --output benchmarks/baseline.json
```

The full grid is dispatched through `benchmark.yml` with `select: ablation` and uploaded as
a run artifact; it takes about half a minute and is a table to read, not a gate.
