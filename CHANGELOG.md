# Changelog

Each released version is one `## X.Y.Z` section. That heading format is a contract, not a
style: `.github/scripts/version_guard.py` refuses to tag a version whose section is missing,
and `release.yml` extracts the section verbatim as the GitHub Release body. A heading that
carries anything else, a date included, matches neither and fails the release.

## 0.7.3

### Fixed

- **A PPMd refusal names the way past the model.** `model_capacity_error` advised raising
  `ppmd_memory_bytes` or setting `allow_model_restart`. For objects no model the codec takes
  will hold, the first ends at the codec's ceiling and the second measures the restart, so
  the refusal named no admitted move. It now also names interleaving the pair under a
  compressor that declares a window, where the window has to hold one block of each object
  and not the objects, and measuring smaller objects.
- **The window refusal no longer offers `ppmd` as ungated.** The `compressor_window` guidance
  named PPMd as declaring no window, which sent a caller with large objects to a compressor
  that refuses them later, after the objects are written. It now says PPMd is checked pair by
  pair instead and refuses one that fills its model.

Error codes and classes are unchanged, and so is every value: only the two messages move
([#150](https://github.com/delbem-research/damicore/pull/150)).

## 0.7.2

### Fixed

- **Normalizing a delimited file holds one record, not a chunk of them.** The reader read the
  file through `pandas.read_csv` in chunks of `chunk_rows` rows, and each chunk held a Python
  string per cell: up to 13 times the chunk's serialized size, which preflight charges at 6,
  so a run admitted under `max_working_memory_bytes` could pass it while normalizing. Records
  now stream one at a time through Python's `csv` reader. On 125,000 rows of 80 cells of
  eight characters the pandas reader grew peak memory by 595 MB and the new one by nothing
  measurable. The cells read are the ones 0.7.1 read, held to that reader by a property test
  over generated files, so object bytes and digests are unchanged. The partition reads
  through the same reader. `partition_dataset` still validates `chunk_rows` but no longer
  reads in chunks ([#136](https://github.com/delbem-research/damicore/issues/136)).
- **A quote never closed is refused when the records are checked.** It runs to the end of
  the file. 0.7.1 refused it when pandas met it; the record-width pass now refuses it with
  `dataset_format_error` before any object is written.
- **A run of blank lines ended by a bare CR reads as empty rows at every `chunk_rows`.** With
  `chunk_rows` of 1 or 2, pandas' tokenizer refused some of these files with a buffer
  overrun; at the default it read them. Each blank line is now a full-width row of empty
  cells, as the input contract defines it, whatever the chunk size.

## 0.7.1

### Fixed

- **A slow shard no longer leaves the other workers idle.** The distance stage bounded the
  pair shards in flight by counting results not yet read, and read only the oldest, so a slow
  shard at the head kept the window full of finished shards waiting behind it and no worker
  was handed anything new. Shards cost as much as their objects are large, so a columns split
  can meet this whenever its shards differ widely in cost; on a 76-column, 12.6 GB table a
  worker sat idle for over an hour at a time. Shards are now taken as they finish, under the
  same bound. Values, checkpoints and the pair a PPMd refusal names are unchanged; the shard
  completion log and the progress bar no longer follow shard order
  ([#141](https://github.com/delbem-research/damicore/issues/141)).

## 0.7.0

### Breaking

- **A branch of length zero is one point, not a refused weight.** Objects that no distance
  separates now share a cluster, where the run used to stop at the cluster stage with
  `tree_format_error: Branch length is zero and has no reciprocal weight` after computing
  every distance. The typical case is identical columns, such as a marker absent from a
  month, which measure exactly zero apart under PPMd. The cluster stage joins the two nodes
  of every zero branch into one vertex before weighting the rest as before. A tree that is a
  single point is one cluster with modularity 0. `num_clusters` above the number of distinct
  points is a `configuration_error` that names that number. The manifest records
  `fastgreedy-modularity/v2`. ADR 0028.
- **Neighbor Joining writes rounding residue around zero as exactly zero.** Three or more
  objects with one distance profile form a star. Neighbor Joining draws it with a branch that
  is zero in exact arithmetic, and float64 left that branch as a residue of either sign:
  `0.0` stopped the run, a negative residue made the branch the weakest edge, and a positive
  one flattened every other weight toward one. That residue is now written as `0.0`
  (ADR 0028). The manifest records `neighbor-joining-q/v2`. Measured on 75 texts in five
  languages with three duplicated, the adjusted Rand index against the languages rises from
  0.504 to 0.533.

### Upgrading

A run directory written by 0.6.x is not resumed by 0.7.0, because the release is part of its
runtime identity. A run stopped by the zero-branch error still holds its finished
`distance.npy` and `labels.json`. `damicore_tree_builder.build_tree` and
`damicore_clusterizer.cluster_tree`, called on those files in a new directory, finish it
without computing the distances again.

## 0.6.2

The first release since 0.5.0 to reach PyPI and GitHub Releases. Neither 0.6.0 nor 0.6.1 was
published: both reached TestPyPI, and the release's checks of that publication stopped them
before PyPI. The code is 0.6.1's, so upgrading from 0.5.0 brings every change listed under
[0.6.0](https://github.com/delbem-research/damicore/blob/v0.6.2/CHANGELOG.md#060) and
[0.6.1](https://github.com/delbem-research/damicore/blob/v0.6.2/CHANGELOG.md#061), including
0.6.0's breaking changes.

### Fixed

- **The release check now installs what the self-analysis notebook needs.** The release ran
  the notebooks against the TestPyPI publication without `matplotlib`, which
  `damicore_self_analysis.ipynb` imports, so 0.6.0's check failed. 0.6.1 stopped one step
  earlier, when TestPyPI did not yet serve the files uploaded seconds before, which the
  release now waits out; its notebook check would have failed the same way. No package code
  changed.

## 0.6.1

### Fixed

- **A column split wider than `max_open_files` no longer opens a file for every cell.** The
  normalizer wrote each cell straight to its column's object file through a pool of at most
  `max_open_files` (default 64) open files, and a row visits the columns in a cycle, so a table
  wider than the pool missed it on every write: a 12.6 GB, 76-column CSV opened and closed a
  file about 735 million times and spent about three hours normalizing. The writer now holds at
  most 8 MiB of column bytes and flushes them in order; a wide table keeps `max_open_files - 1`
  files open and opens each of the others once per flush, so it never holds more than
  `max_open_files` open. Each of those opens writes on average a column's share of the 8 MiB,
  so opens grow with the bytes written rather than with the cells; only a single row larger
  than 8 MiB still opens a file per cell, as before. A table no wider than the limit is written
  as before, and every object's bytes, size and SHA-256 are unchanged. If reading or writing
  fails partway -- a full disk included -- every object file is closed and the error that
  stopped the split is the one raised, where a full disk used to be reported as a second error
  from closing the files, with most of them left open (#134).

## 0.6.0

### Breaking

- **Each pair is compressed in the order of its contents' digests, not of the input.** No
  compressor here is symmetric, and until now the object that came first in the input came
  first in `C(xy)`, so reordering the columns of a table or renaming files changed distances
  -- and, measured on DAMICORE's own modules and on a 12-column table, the partition (#131).
  The object whose SHA-256 is lower now goes first, so the matrix is a function of the
  objects and a reordered input returns it reordered alike with every value unchanged; when
  objects tie for the largest size, `ncd_self_largest` likewise takes the one with the higher
  digest instead of the first in the input. Every
  value whose pair was compressed in the other order changes. The distance rule in the
  manifest's `method` block is `ncd-max/v2`, and a distance checkpoint written before this
  release is refused on resume rather than mixed with new shards. ADR 0024.
- **Under PPMd, a run in which an object or a pair restarts the model is refused.** PPMd restarts its model from nothing when the memory fills, so whatever a pair
  codes after the restart is coded with the first object forgotten: on numeric columns with
  six decimals the default 64 MiB model had lost most of the separation between distributions
  at 32 MiB per column, and a pair of near-duplicates measured 0.198 where a model that does
  not fill gives 0.006. ADR 0023 had exempted PPMd on data whose model barely fills (#132).
  The distance stage now compresses every object, before any pair, and every pair, as it is
  computed, again under half the model: a stream half the model codes into the same bytes has
  the size any larger model gives. A stream half the model codes otherwise is compressed once
  more under twice the model, as many at once as `max_working_memory_bytes` holds beside the
  stream residue the workers keep and only once no pair is in flight, and the run is refused only if the model and twice it code it
  differently, that is, if the model restarted. A run resumed with the check measures again
  the shards measured without it, and a directory whose distance stage completed without it
  is refused by a call that applies it. The pairs take about twice as long, and each object
  and pair opens more PPMd streams, whose residue preflight charges (see Fixed). Where the budget holds no stream of twice the model,
  a stream that needs between half and all of the model is refused, naming the limit, and a
  larger limit or `ppmd_memory_bytes` admits it with the same values. The refusal is a
  `ResourceLimitError` naming the object or the pair and asking for a larger
  `ppmd_memory_bytes`; `ResourceLimits.allow_model_restart` (`--allow-model-restart`)
  measures anyway, and the distance stage's receipt records `ppmd_model_checked`.
  `ppmd_memory_bytes` now starts at 4096, twice the codec's minimum. ADR 0025.

### Added

- **Interleaved pairing, the original implementation's, as a second named rule** (#62).
  `pairing="interleave"` (`--pairing interleave`, `InterleavePairing`) cuts both objects of a
  pair into blocks of `interleave_block_bytes` (default 1024) and takes them in turn, the
  rest of the longer after the shorter ends -- `damicore-python`'s `interleave`, byte for byte,
  streamed instead of written to a temporary file per pair. A block of one object lies one
  block behind the same block of the other, so a compressor whose window holds a block pair
  matches aligned content across objects of any size: two 100 KiB near-copies under `zlib`
  measure 0.31 interleaved in 1 KiB blocks against 0.98 concatenated. `pairing="concat"`
  stays the default and measures what it measured. Each pairing is a rule in the manifest's
  `method` block, `ncd-max/v2` or `ncd-max-interleaved/v1`, and both settings enter the run
  identity. Two departures from the original, each losing nothing: the pair is ordered by
  digest rather than by file name (ADR 0024), and a block the compressor's window cannot hold
  is refused by the window gate, which under interleaving reads one block of each object --
  past the window the original reported a near-copy as unrelated (0.980 against 0.997);
  `max_pair_window_factor` still measures it. A block is read a compression chunk at a time,
  so an interleaving worker holds no block whole and is charged what a concatenating one is.
  On columns of a table interleaving also
  pairs values of the same rows wherever widths align them, so it measures some row-by-row
  association with the distributions. ADR 0026.

### Fixed

- **PPMd sizes are the ones the decoder accepts, whatever the chunk size.** pyppmd 1.3.1 drops
  a byte when a symbol's code crosses the end of the 32 KiB output block an `encode()` call
  starts with, so a call coding more than that could yield a stream its own decoder rejects:
  80,000 random bytes coded in one call, as 4 MiB chunks coded them, did in 4 of 40 seeds. A
  PPMd size therefore depended on `compression_chunk_bytes`. The stage now hands pyppmd at most
  `32,767 // (4 × (ppmd_order + 2))` bytes a call, 1,023 at order 6, whose code cannot fill the
  block, and refuses a call that would. Values change only where a byte was dropped. ADR 0027.
- **PPMd runs no longer outgrow the memory limit preflight admitted them under.** pyppmd 1.3.1
  never releases what it is handed to `encode()` and never frees an encoder's 7,392-byte
  codec state, so every PPMd stream left its whole input and about 7.4 KB resident in the
  process that opened it -- a pair of 1 MiB objects, 2.1 MB. The stage now feeds every
  compressor from one reused buffer per thread, so a stream leaves 7,704 bytes and not its
  input. What remains is still 11.6 GB for a run of 1,000 objects under the model check,
  against a 512 MiB limit, so preflight charges 8 KiB per stream, and the distance stage
  replaces a worker before the residue it holds would pass what the limit leaves it. Workers
  are single-process executors replaced by the stage rather than through
  `max_tasks_per_child`, which hangs under Python 3.11 and 3.12. A single worker stays in the
  calling process while the whole run's residue fits, and only past that gets a process of its
  own. The automatic shard size is capped at 2,048 pairs, down from 10,000, so a worker can be
  replaced between shards. A run that fitted its limit runs as before.
  `DistanceConfig.worker_memory_bytes` and `DistanceConfig.stream_residue()` state what a worker
  is charged and how its residue is contained, and preflight reads them.
  `DistanceConfig.max_working_memory_bytes` sizes the stage's residue containment and second
  look, by default to the 512 MiB `ResourceLimits` passes, so a direct caller gets both as
  `run()` does; only `run()`'s preflight refuses workers whose streams outgrow it. A worker killed while
  idle surfaces as `distance_computation_error`, rather than as a raw broken pool, when a later
  task would have gone to it; when none would, nothing it held is lost and the run completes
  with the same values. ADR 0027.

## 0.5.0

### Breaking

- **A pair longer than the window its compressor declares is refused before the run starts.**
  Past that window the compressor is given a pair it cannot match across, `C(xy)` approaches
  `C(x) + C(y)`, and every distance moves toward 1 while still looking like a measurement.
  Each compressor now declares `window_bytes`; preflight raises the `compressor_window`
  violation when the two largest objects exceed it times
  `ResourceLimits.max_pair_window_factor` (`--max-pair-window-factor`), default 1.0. Runs
  under `zlib`, `gzip`, `bzip2` or `lzma` that passed in 0.4.0 are refused where their
  largest pair is past the window; raising the factor runs them, and the factor is recorded
  in `manifest.json`. `ppmd`, the default, declares no window and is never gated. The
  measurement, and why PPMd declares none, are in ADR 0023.

### Added

- `report.json` carries `compressor_window_bytes` and `pairs_over_window` -- what the
  compressor can match across, and how many of this run's pairs are longer than that, counted
  from the object sizes so a resumed run reports what a fresh one would. `ResourceEstimate`
  carries the window beside the `max_pair_bytes` it already reported.

### Fixed

- `[fisher1958]`'s `Not read:` reason owed its delta sentence to issue #112. That issue
  closed when the two works it was waiting on were read, and this one was not among them:
  the reason pointed a reader at a closed issue that never owned it. The obligation is
  stated without naming an issue, which is what it was before a number was attached to it.
- `docs/method/evidence.md` says what the `title` column of `evidence-corpus.csv` is: the
  document's title cut to fifty characters, with a `(2)` suffix where two documents by the
  same author and year cut to the same string. Two rows carry that suffix, and nothing said
  it was a disambiguator rather than part of a title -- a short title read as a citation is
  a wrong citation, and the column identifies documents rather than citing them.

## 0.4.0

### Breaking

- `config_hash`, and so `run_id` and the default run directory, no longer covers the
  execution settings: `workers`, `csv_chunk_rows`, `compression_chunk_bytes`,
  `pairs_per_shard`, `pandas_materialization_limit_bytes` and `limits`. They change cost and
  recovery, never an artifact, yet `workers="auto"` resolved from the CPU count made the same
  call name another run on another machine, so an interrupted run could not be resumed there
  and identical results carried two identities. `manifest.json` still records every setting,
  as the invocation that created the directory resolved them. **Every existing run has a new
  identity**: a completed earlier run is recomputed rather than reused, an interrupted one
  cannot be resumed, and an explicit `output_dir` holding either raises
  `OutputDirectoryConflictError`. Completed earlier runs still load with `load_result`; the
  schema version did not change. The distance checkpoint follows the same rule and keeps
  `pairs_per_shard`, the layout its shards are indexed by, so resuming an incomplete distance
  stage with another shard size is refused as `checkpoint_mismatch_error`. See ADR 0022.

### Added

- `damicore-distance` measures with two more compressors, both from the standard library, so
  no dependency is added. `LzmaCompressor` (`compressor="lzma"`) is raw LZMA2 at preset 6 with
  `lzma_dictionary_bytes` (default 8 MiB), and it is the compressor here that keeps finding
  shared content at any size its dictionary holds: a column against its 1 % mutated copy
  separated by 0.884 to 0.907 at every size from 16 KiB to 4 MiB, where PPMd separated by
  0.531 falling to 0.090. `Bzip2Compressor` (`compressor="bzip2"`) uses `bzip2_block_size_100k` (default 9) and
  sees both a copy and a distribution, but only within its 900 kB block. PPMd stays the default. Each setting is refused outside its
  codec's bounds or for another compressor, each stream's memory is charged per worker
  (10 MiB for bzip2, 12 times the dictionary plus 4 MiB for LZMA), and `codec_fingerprint()`
  names libbz2 and liblzma by the size each gives a fixed payload, since neither reports a
  version; it joins the checkpoint identity. See ADR 0021.
- `damicore.run`, `damicore.estimate` and both CLI commands take `compressor="bzip2"` and
  `"lzma"`, with `bzip2_block_size_100k` and `lzma_dictionary_bytes` (`--bzip2-block-size-100k`,
  `--lzma-dictionary-bytes`). The manifest records them only for the compressor that reads
  them and `None` elsewhere; both fields are additive, so earlier manifests still load. The
  runtime record and the resume fingerprint take `codec_fingerprint()` whole, so a completed
  or incomplete run written under another libbz2 or liblzma is not reused or resumed.
- `DistanceResult.ncd_self_largest` and `report.json`'s `ncd_self_largest` report NCD(x, x)
  for the largest object, `(C(xx) - C(x)) / C(x)`: how much of an object the compressor
  recognizes when it reads it again, the idempotency [cilibrasi2005] requires of a normal
  compressor, which nothing measured before. It costs one more compression of the largest
  object, run on the pool beside the shards. It is never a gate, and a high value is not by
  itself a fault -- on one independently drawn value per line neither DEFLATE nor PPMd
  recognizes a 128 KiB repeat -- but it shows a compressor that stopped recognizing
  repetition at this run's object size. `RunReport` gains the field, so its specified field list changes; it is
  `None` on a report written before it and on a failure report.
- `ResourceEstimate` reports `compression_input_bytes`, the exact bytes the distance stage
  feeds its compressor (`object_count * normalized_bytes`, plus twice the largest object
  for `ncd_self_largest`), and `max_pair_bytes`, the
  longest concatenation it compresses. Preflight approved a 50 GB distance stage as readily
  as a 5 MB one, and the object, pair and matrix figures it did report cannot tell them
  apart. Both are persisted with the estimate in `manifest.json` and are `None` when read
  from a run that predates them; neither is a gate.
- `docs/roadmap.md` states what this library does not implement yet, in the structure the
  issue tree carries: one group per pipeline layer, the sequence by milestone, and the five
  rules every item is held to. The plan lived only in GitHub issues, so a reader of the
  repository could see what the library does and not what it is missing, which is the half
  that decides whether it fits a problem.
- `docs/method/evidence.md` is where the roadmap's claims come from: an audit of 82 documents
  of published DAMICORE work read against the 0.3 source tree, with the method, the three
  limitations, the capability counts and the scale profile. The two most attested
  capabilities in the corpus -- automatic cluster labeling and cluster validation -- are the
  two the library does not have, and that is the sentence the whole roadmap rests on.
- `docs/method/evidence-corpus.csv` is the per-document data those counts are computed from:
  one row per document with its role, the object count it reports, and one column per
  capability. The table on the page is the file's column sums, so a reader disagrees with a
  number by recomputing it. The corpus is not cited by key and is not in `docs/refs.json`:
  that file records the works this implementation rests on, fetched and cited by the unit
  that implements each, which is a different set under a different rule (ADR 0015).
- `docs/internals/decisions.md` lists every decision record with what it decides in one line.
  It was a bare table of contents, and `AGENTS.md`'s precedence rule -- records rank above
  the implementation -- is not applicable by a reader who has to open sixteen files to find
  which record governs the thing in front of them.

- Every attribution to a published work declares whether anybody read that work against
  this code: `Read: YYYY-MM-DD, primary.`, the same with `secondary.`, or `Not read:
  <why not>.` with a reason that may not be empty.
  `test_every_attribution_declares_whether_its_work_was_read` requires exactly one such
  line per attribution and checks nothing about its content, which is the only thing a
  check can do here — ADR 0016 was a resolved key, a real work and a wrong sentence with
  every gate green. The mark hangs on the attribution rather than the module because
  `natural_breaks` names five works whose states now differ. A `[adr-NNNN]` basis carries
  none: the decision is in this repository and reading it is not a separate act. See
  ADR 0019.
- `test_every_bibliography_entry_is_cited` holds the direction `test_cited_keys_resolve`
  left open. An entry nothing cites asserts a lineage the code does not claim, which is the
  same defect inverted.
- `neighbor_joining` states its basis, and `UNDECLARED` is empty. It leaves the exemption
  list by declaring [saitou1987] and [studier1988], both now read against the code. The
  arithmetic was pinned either way — Neighbor Joining is exact on an additive matrix, so
  the five-taxon fixture fails on any change to the Q criterion, the split or the
  reduction — but equivalence is not attribution, and the reading is what says which paper
  states which formula.
- The reduction `0.5 * (D[i][k] + D[j][k] - D[i][j])` is [studier1988]'s, not
  [saitou1987]'s, and the module had described it as "the published average". It is not an
  average: [saitou1987]'s equation (5) averages the two rows of the joined pair, and
  [studier1988] states the implemented formula as its (3), flagging the difference in the
  paper — "[Formula (3) is not the one given by Saitou and Nei, but it is the correct one
  if D is treelike and i and j are neighbors.]". Its formula (1) is the Q criterion, which
  is the credit ADR 0017 had carried unchecked, and its (4a)/(4b) are the branch-length
  split in the row-sum form the code writes. Neither paper states a tie rule, which is the
  premise ADR 0017 rests on and is now checked rather than assumed. The condition that
  came with the formulas is recorded where it bites: the corrected proof holds for a
  treelike `D`, and nothing here establishes that an NCD matrix is one.
- Six attributions were read against the code on 2026-11-07 and now carry their delta
  sentence: [gronlund2017], [song2020] and [wang2011] in `natural_breaks`, [saitou1987] and
  [studier1988] in `neighbor_joining`, and [sanches2011] on `docs/method/index.md`, which
  states what this implementation takes from the DAMICORE paper and what it leaves out —
  the derived "DNA" representation, the consensus across two representations, and the
  hardware-merge purpose downstream of the clustering.
- `tests/architecture/test_citations.py` asserts that every module in `CRITICAL_MODULES`
  states the basis of what it computes, except those named in a declared exemption list.
  The list starts with the modules that do not yet declare, so the gate is green from the
  first commit; shrinking it is the work, and nothing mechanical stops a future change from
  adding to it, which is a reviewer's job. The check measures presence at module
  granularity, and a `References` section carrying a citation is the whole of it. Whether
  the work it names supports the claim beside it is checked by a reader; ADR 0015 records
  that no mechanism here attempts that.
- `serializer` states its basis and is the only module outside the exemption list. Its
  encoding is this project's own, so it cites ADR 0001 rather than a published work; it
  went first because that was the shortest path to a gate that is not vacuous, and
  `tree_graph` and `neighbor_joining` can follow on ADRs 0016 and 0017.
- ADR 0016 records how branch lengths become the edge weights FastGreedy is given, and ADR
  0017 records the Neighbor Joining tie rule and its relative band. Both decide what a run
  reports and neither has a published source, so each is now a basis a unit can cite as
  `[adr-NNNN]`. The reasoning was already in the two functions' docstrings; these records
  give it the authority rank and the citable name that a docstring cannot carry.
- `docs/refs.json` records igraph (2006) and Jenks (1977), the two works this project rests
  on for which neither resolver holds a record. ADR 0015 names them and is what replaces
  the resolver.
- `tree_graph` and `compressor` join `CRITICAL_MODULES`, which is both the 95% coverage floor
  and the repository's census of scientific code. `tree_graph` decides the graph FastGreedy
  partitions; `compressor` owns the window every NCD value is a function of.
- `docs/refs.json` records every published work this repository cites, and nothing with a
  DOI in it is typed: `make ref DOI=…` copies each field from a Crossref or OpenAlex
  response, derives
  the citation key from the fetched metadata, and regenerates `docs/references.bib`, which
  is generated and never edited. `tests/architecture/test_citations.py` asserts that every
  key cited from a docstring or a Markdown file resolves, that an entry with no DOI names an
  existing ADR, and that the committed bibliography matches its source. A pull request that
  changes an entry re-fetches exactly that entry in CI, which is what catches an entry
  written by hand. A unit whose basis is a decision rather than a published work cites
  `[adr-NNNN]`. See ADR 0015.
- `docs/refs.json` records the normalized-information-distance lineage NCD descends from:
  the information distance of Bennett et al. (1998) and its normalization by Li et al.
  (2004), cited on `docs/method/ncd.md` with what this implementation does not inherit from
  either. `pinto2017`, named in issue #55, is left out: two real works by that author match
  the fields the issue lists and neither carries a DOI, so naming it is the maintainer's.
- Every DOI `CITATION.cff` names is recorded in the bibliography. The file lists what this
  software builds on, and a work named there and absent from `docs/refs.json` meant citing
  the software and citing the method named different sets of works. The DOI is what is
  compared: it identifies the work, where a title can differ in punctuation and still be
  the same paper. `version_guard.py` already covered the version.
- `bibtexparser` joins the development group, and the bibliography is read back with it.
  `test_generated_bibliography_matches_source` compares the renderer with its own output,
  so a value that renders into something a reader takes differently is invisible to it; the
  new check reads `docs/references.bib` with a parser this project did not write and
  compares every field with `docs/refs.json`.

### Removed

- The `slow` pytest marker. It was registered and applied to no test, so the
  `minimum-versions` job's `pytest -m "not slow"` filtered nothing while reading as a fast
  subset. The job now runs `pytest`, which is what it was doing.
- `.readthedocs.yaml`. It was added beside the Pages workflow and never built once: no
  project existed on Read the Docs, so its Python version, its `fail_on_warning`, and its
  installation of the five distributions by `pip` -- a resolution path nothing in CI covers
  -- were all unverified. A configuration nobody runs claims a capability the project does
  not have. The argument for keeping it was a site per release, which this repository
  already has twice over: every page is ordinary Markdown, so GitHub renders any tag's
  documentation, and the API reference is generated from docstrings that ship in the wheel.
  GitHub Pages remains the published build.
- `docs/references.md`, generated from `docs/refs.json` beside `docs/references.bib` and
  published with the site. The bibliography existed, was fetched, was gated and reached no
  reader: nothing rendered it, so `[clauset2004]` and five other keys appeared on the
  published pages as plain text with nothing behind them. The `.bib` serves a reader writing
  a paper; this page serves one who met a key and wants the work. Both are held to the same
  source by `test_generated_bibliography_matches_source`, so neither can drift by hand.

- Three rules `AGENTS.md` states and nothing held now fail on their own.
  `tests/architecture/test_boundaries.py` reads every `np.load` and `np.save` under
  `packages/*/src` from the syntax tree and requires `allow_pickle=False`, so a call that
  omits the flag fails as loudly as one that sets it to `True` -- a `.npy` loaded with
  pickling enabled runs whatever the file says, which is what would turn a run directory
  into a code path. Ruff's `ERA` and `FIX` rules are selected in all seven configurations,
  so commented-out code and a `TODO` stop entering. A local `pygrep` hook holds the commit
  subject to Conventional Commits, and `default_install_hook_types` wires the `commit-msg`
  stage that `pre-commit install` would otherwise skip.

- ADR 0016 cited [clauset2004] for the quantity FastGreedy maximizes. `fastgreedy.py`
  calls `community_fastgreedy(weights="weight")`, so the quantity is modularity on a
  weighted graph, and that paper defines modularity with `A_vw` equal to 1 or 0 -- saying
  of it, "This assumes the graph is unweighted; weighted graphs are a simple
  generalization", and deferring that to a different work. `newman2004` is now recorded and
  cited for the weighted objective, leaving [clauset2004] cited for the greedy agglomerative
  procedure, which is what it does give. The key resolved and the work was real; it did not
  support the claim beside it, which is the failure ADR 0015 says no mechanism here can
  catch. It was found by reading the paper.

- `docs/method/`, one page per pipeline stage plus an index, stating what the stage
  computes, where the definition comes from, and what this implementation does not take
  from its source. Every formula on them was checked by running the function it describes
  and reproducing the numbers by hand, and the pages show those inputs and results. Where a
  page states what a published work says, it quotes it; where an attribution has not been
  read against the primary work, the page says so rather than implying it has.
  `test_every_method_page_names_a_basis` refuses a method page that cites nothing.

- `natural_breaks` states its basis. Its five works were already attributed in the
  References section of `docs/dataset-partitioning.md`, in prose the maintainer wrote
  saying what each one contributes; the module carries those forward and the page now cites
  by key instead of repeating author, year and title that `docs/refs.json` already holds.
  Three of the five were later read against the code and carry their delta sentence; the
  other two carry the mark that says they were not, and why.
- `newick` is infrastructure, not scientific code, and is classified as such. It
  serialises a tree that `tree.json` already holds authoritatively -- the clusterizer reads
  the JSON -- so it decides nothing a run reports, even though `DamicoreResult.tree_newick`
  is public. It leaves the census and the 95% floor with it; the global floor still covers
  it, and it is at 100% today.
- Nine of the thirteen census modules that stated no basis now state one, taking the
  exemption list from thirteen to four. `ncd` cites [cilibrasi2005] and says what it does
  not take from it: the paper proves its results for a compressor that is *normal*, and
  nothing here establishes that `zlib` -- a member of the family the paper calls "possibly
  not precisely symmetric" -- is. `fastgreedy` cites the procedure, the weighted objective
  and igraph separately, because they are three different works and only one of them runs.
  `tree_graph` and the six normalizer modules cite the records that decide what they
  compute. `ncd.py`, `fastgreedy.py`, `tree_graph.py` and the six had no module docstring
  at all; these are their first.
- `compressor`, `newick`, `natural_breaks` and `neighbor_joining` were exempt at that
  point, and the reason was the point of the number: the first two needed a decision record
  that did not exist, and the last two rested on published work nobody had read against the
  code. A list that said zero then would have been saying something false. All four are
  resolved later in this cycle — `newick` left the census, `compressor` and the rest state
  a basis, and the two Neighbor Joining works were read — so the list is empty now, which
  is a different claim from the one it would have been making then.

- `manifest.json` carries a `method` block naming the rule in force at each stage --
  `canonical-json-lines/v1`, `ncd-max/v1`, `neighbor-joining-q/v1`,
  `fastgreedy-modularity/v1` -- each with the citation keys that are its basis. A run
  directory now says which variant of the method produced it without the release that
  wrote it being available to ask, which is the point: every open roadmap issue turns one
  of those constants into a variant. Parameters stay in `config`, where `config_hash`
  already covers them; the rule names the method a choice was made inside.
  **The block is additive and the schema version did not change**, so no existing run
  directory was invalidated: a manifest written before it reads back with `method` absent,
  which states that the run does not say which rules produced it rather than guessing.
  Every key in the block is asserted to resolve, because this is the one place a citation
  is written in Python and the scanner that holds every other one does not read it. See
  ADR 0018.

- Every multi-valued string `Literal` a public model declares is classified: mapped to the
  one documentation page that must name each of its values, or declared not a choice with
  a reason the suite asserts is not empty. A field in neither fails by name. This is the
  gap the first feature would have walked into -- adding a compressor leaves
  `docs/method/ncd.md` saying "Not available: any other compressor" with every gate green,
  verified by adding one and watching nothing break. The models are found by walking every
  module of the five packages, not by reading each package's `__all__`: a model reaches a
  user through an artifact it serializes as much as through an export, and `RunConfig`,
  the config a caller fills, is not exported at all.
- A value counts as named only where it stands alone in an inline code span, or is the
  right-hand side of one (`` `split="columns"` ``). A word-boundary match had passed
  `delimited` on the sentence "always `,`-delimited UTF-8" and `xlsx` on the file
  extension `.xlsx`, so the one mapped field whose values are ordinary vocabulary was
  green on three accidents and documented nowhere; `.` and `,`, were they ever mapped,
  would have matched every page in the repository.
- `docs/input-contract.md` names `delimited`, `xlsx`, and `files` as the values a caller
  passes. The page described all three sources at length and never gave the spellings.
- `AGENTS.md` and `docs/internals/documentation.md` state that an attribution nobody has
  read against the code says so in its own entry. Nothing can check whether a work supports
  the sentence beside it, so that sentence is the only thing separating a checked citation
  from an assumed one -- and without it the two are indistinguishable, which is how ADR 0016
  carried a wrong attribution for weeks with every gate green.

### Fixed

- The distance stage ran on one worker whatever `workers` said whenever a run had at most
  10,000 pairs -- 141 objects or fewer -- because the default `pairs_per_shard=10000` made
  the whole run one shard, and one shard occupies one worker. A checkpoint then covered all
  of the run or none of it. Few, large objects is the shape of large-data runs, so this hit
  them hardest: 16 objects of 0.8 MB took 6.2 s on four workers against 5.5 s on one.
  `pairs_per_shard` now defaults to `"auto"` in both `DistanceConfig` and `ExecutionConfig`,
  resolved by `DistanceConfig.effective_pairs_per_shard` to at least 64 shards, or one per
  pair below that, and never more than 10,000 pairs per shard. It depends on the pair count
  alone, so it never changes a run's identity from one machine to another. The manifest
  and `report.json`, the failure report included, record the resolved size, and preflight
  projects checkpoint and memory cost from it. A default run therefore hashes to a new run directory, and a 0.3 run directory is
  recomputed rather than reused; an explicit integer behaves exactly as before.
- The compressed size of every object, `C(x)`, was computed serially in the coordinating
  process before the worker pool existed, which is the fraction `workers / (N + workers - 1)`
  of the stage -- about a third for ten objects on four workers. One pool now serves the
  sizes and the shards, and a failure in either reaches the caller with the same typed codes.
  With both fixes, the 16-object run above takes 2.6 s on four workers, from 6.2 s.
- `AGENTS.md` described itself as the contract for "DAMICORE 0.2" and qualified four of its
  rules with that version. 0.3.0 shipped and 0.4.0 is in this changelog, so the file
  governed two releases it did not name. The qualifier is removed rather than bumped,
  because a version in prose goes stale and nothing checks it. That widens those four from
  release-scoped to unconditional -- the closed product scope, the ban on a shared
  `damicore-core`, the interpreter range for new code, and `argparse` for the CLI now bind
  without a release named beside them. Each already held; naming the widening is the point.
- `references.py` said nothing in `docs/refs.json` is ever typed. Two of its seventeen
  entries are: a work no resolver holds is written by hand once an ADR names it, which ADR
  0015 permits and `source: adr:NNNN` records. The docstring now says which kind is which.
- `make help` said `clean` removes build artifacts and the `.venv`. The target prints a
  sentence and deletes nothing, which is deliberate -- `AGENTS.md` forbids a recursive
  delete of a user directory -- so the help now describes that.

- Two of the six authors of `gronlund2017` were published with their given name as their
  surname: `Stefan, S.` for Schneider and `Mingzhou, S.` for Song. OpenAlex mixes two name
  forms in one response -- `Allan Gronlund` beside `Schneider, Stefan` -- and the rule that
  took the last whitespace-separated token read the second form backwards. A comma now
  decides the form. Nothing could see this: `docs/refs.json` and `docs/references.bib`
  agreed because both carried the transform's output, and `references.py verify` re-fetched
  through the same transform and reported a match. The four strings OpenAlex actually
  returned are now a test.
- Eight statements across the documentation said something the tree does not support, all
  found by the same audit and all of the same kind -- a rule stated more strongly than it is
  held. ADR 0015 opened by saying nothing in `docs/refs.json` is ever typed, two sections
  above the two entries it authorises to be written by hand, and closed a paragraph on
  unsourced claims with an unsourced rate; `docs/internals/documentation.md` told an editor
  never to write an entry at all; this changelog repeated the same overstatement. The
  `Makefile` comment said the citation test enforces a basis for every module of the census,
  where it enforces one for every module its exemption list does not name -- six of seven
  are still named. `docs/releasing.md` told a releaser to rename a `## Unreleased` heading
  that does not exist. `damicore-clusterizer`'s README said it clusters every node of the
  tree; the root is dropped and its two edges become one joining its children.
  `docs/dataset-partitioning.md` named the private `synthetic_data` package on a page the
  site publishes, which `AGENTS.md` forbids.
- ADR 0017 described a tie order the code does not use and credited the paper it had just
  said states none. `active` is sorted at the start of every Neighbor Joining round, so
  pairs are visited in lexicographic label order, not in the order the input supplied --
  measured, relabelling the same matrix changes the topology and permuting its rows does
  not. The record said the opposite. It also closed with "choosing the first in index order
  is also what [saitou1987] does", twelve lines after opening with the statement that
  neither [saitou1987] nor [studier1988] says what to do on a tie; that sentence is gone.
  The record now names the order the code uses and points at the test that holds it.
- ADR 0016 and `_edge_weights`' docstring described a computation the function does not
  perform. Both said the reciprocals are "translated so the smallest is exactly one" and
  omitted the division by their standard deviation, which is the step that sets the scale of
  every weight and therefore the partition FastGreedy returns. The record also claimed the
  result is unchanged by rescaling every length, which is true of the code and false of the
  procedure the record described: under the shift alone, doubling the lengths halves the
  weights. Both now state all three steps, what the division buys that the shift does not,
  and that every weight is one when the branches are equal.

- The citation in `README.md` named version 0.2.0, two releases behind, and nothing checked
  it. That file is the repository's landing page, beside the button that offers the same
  citation from `CITATION.cff`, so the two disagreed where a reader goes to cite this work.
  `version_guard.py` now holds it to the released version, to the release date
  `CITATION.cff` declares, and to the authors that file lists — it checks the surnames are
  present, not their order or initials, which is what catches an author added to one file
  and not the other. The guard's own comment claimed the citation file was the only copy no
  packaging tool would notice drifting; the README was a second one, and it is the one that
  had drifted.
- A field whose braces do not balance is refused instead of written. BibTeX delimits a
  value by matching braces, so an unbalanced one does not fail the parse: the reader stops
  early and hands back a truncated string. A title ending in `}` was written, parsed and
  read back shorter, and every check comparing our own files with each other agreed.
- A resolver's strings are HTML-escaped and are now decoded where the two resolvers meet.
  Crossref returned `IET Generation, Transmission &amp; Distribution`, and the entity was
  stored, rendered and published as part of the journal's name.
- `make docs-check` builds with `-E`. Sphinx reused a saved environment, skipped the pages it
  considered current, and did not re-run its consistency checks — so the gate passed or
  failed on whether `docs/_build` happened to be stale. A page in no toctree went undetected
  on a warm build.
- The bibliography renders a venue into the field its entry type actually carries: a thesis
  into `school`, a book into `publisher`, a report into `institution`. Everything that was
  not an article rendered as `booktitle`, which parses and says something false about the
  work.
- An unresolved `[adr-NNNN]` citation is told to write the decision record. It was told to
  run `make ref DOI=…`, which is the one place the answer for a project decision cannot be.

- Every module under `packages/*/src` is now classified: it is in `CRITICAL_MODULES`, the
  census of code that decides what a run reports, or in `NOT_SCIENTIFIC` beside the test
  that enforces the split. A module in neither fails the suite by name. Nothing asked that
  question before -- the census was read and never compared with the tree, so a scientific
  module nobody listed owed no basis and sat below no coverage floor with every gate green.
  Verified by adding one and watching the suite pass, then fail.
- `CRITICAL_MODULES` grows from seven modules to thirteen: `numeric_column`,
  `delimited_reader`, `spreadsheet_reader`, `table_split`, `file_corpus` and `partition`
  join it. Each decides what a run reports -- the bytes an object is made of, the rule that
  reads a number, the subsets a dataset is cut into, the format the tree is recorded in --
  and each was already above the 95% floor, so the census grew at no cost in test work. The
  exemption list grows with it, because a module entering the census without a basis has to
  be exempt or the gate is red on arrival; what must never fall is the number that declare.
- The census parser joins a `\` continuation the way Make does. The list no longer fits on
  one line, and scanning raw lines would have read seven of the fourteen and called it the
  whole census.

### Changed

- **`damicore-distance` measures with PPMd by default, and its NCD values change.**
  `DistanceConfig.compressor` is now a settings model rather than a name, one per codec:
  `PpmdCompressor`, the default, PPMd variant I with model restart through `pyppmd`, with
  `ppmd_order` (2 to 64, default 6) and `ppmd_memory_bytes` (2048 to 4294967259, default 64
  MiB); `DeflateCompressor`, whose `name` is `"zlib"` or `"gzip"`, with
  `compression_level`; and `Bzip2Compressor` and `LzmaCompressor`, below. A 0.3
  `DistanceConfig(compressor="zlib", compression_level=9)` is now
  `DistanceConfig(compressor=DeflateCompressor(compression_level=9))`, the former
  `config.compressor` string is `config.compressor.name`, and `config.compression_level` is
  `config.compressor.compression_level`. A name alone is refused, and the error names the
  model to write in its place. DEFLATE sees 32 KiB, so
  past that `zlib` and `gzip` report every pair nearly unrelated: on 128 KiB columns drawn
  from two vocabularies the distance across them exceeded the distance within one by 0.028
  under `zlib` and by 0.238 under PPMd. The original DAMICORE implementation already
  defaulted to PPMd variant I at order 6, and against it the matrices rank with Spearman
  0.78 to 0.93 under PPMd and 0.49 to 0.65 under `zlib`. `pyppmd>=1.3.1,<1.4` is a new
  runtime dependency, not an extra, because a default cannot be optional. A setting for a
  compressor it does not apply to -- `compression_level` with PPMd, a `ppmd_*` setting with
  `zlib` or `gzip` -- is not a field of that compressor's model, so it is refused rather
  than ignored, and a PPMd setting outside the codec's
  bounds is refused because the codec would clamp it silently. The `pyppmd` version joins
  the checkpoint identity, so a checkpoint from another codec build is refused. See ADR
  0020.
- Preflight charges every compressor's stream memory once per worker, from
  each compressor model's `stream_memory_bytes`, rather than PPMd's model alone. DEFLATE's state, 256
  KiB at the settings `zlib` and `gzip` use, was never charged, so a `zlib` or `gzip`
  estimate rises by 256 KiB per worker. See ADR 0021.
- **`damicore.run`, `damicore.estimate` and both CLI commands use PPMd by default.**
  `compressor` defaults to `"ppmd"`, and `ppmd_order` and `ppmd_memory_bytes` join
  `compression_level`, which now defaults to `None`, meaning the compressor's own default.
  `run(compression_level=9)` with no compressor is therefore refused, since PPMd has no
  level; pass `compressor="zlib"` with it. `estimate` takes the same four arguments,
  because preflight now charges the PPMd model once per worker against
  `max_working_memory_bytes` -- four workers at the default fit the default limit -- and
  `--compressor`, `--compression-level`, `--ppmd-order` and `--ppmd-memory-bytes` apply to
  `damicore estimate` as well as `damicore run`. The manifest records each compressor's
  settings only where it reads them and `None` elsewhere; the two PPMd fields are additive,
  so a 0.3 manifest still loads. Every default run hashes to a new run directory, and the
  `pyppmd` version joins the resume fingerprint, so an incomplete run from an earlier build
  is not resumed. The compressor models are the one statement of which settings a compressor
  reads: the orchestrator derives which arguments it accepts for each compressor, what it
  records and what it charges from them.
- Every distribution's `Documentation` URL now points at the published site,
  `https://delbem-research.github.io/damicore/`, rather than at one Markdown file in the
  repository. The README links it too.
- Every GitHub URL names the current organisation, `delbem-research`. The published 0.3.0
  metadata still carries the former name in `Homepage`, `Repository`, `Issues` and
  `Changelog`, so those five PyPI pages link through whatever redirect GitHub keeps for a
  renamed organisation rather than directly.

- `run()` refuses a completed run in `output_dir` that a different runtime produced, instead
  of returning it. The input and configuration hashes say what was asked for, never which
  code answered, so a release that redefines a stage used to hand back the earlier release's
  result under its own name — and the cross-artifact verification still passed, because the
  artifacts were internally consistent, just not that build's. Resume has always been gated
  this way; reuse now shares the same gate. The error is `OutputDirectoryConflictError`,
  which already exits 5, so no exit code changed. Point the run at a fresh directory to
  recompute.

## 0.3.0

### Added

- `damicore_normalizer.partition_dataset`: split a dataset into high and low subset files by
  a numeric column, by equal-count quantiles, equal-count percentiles, or exact Fisher-Jenks
  natural breaks. Each emitted file is a pure subset of the input in input order, always
  `,`-delimited UTF-8, so it re-enters the pipeline with no further argument, and
  `partition.json` records the input digest, the column, the resolved decimal separator and
  each file's rank interval, size and SHA-256. The decimal separator is detected by
  falsification against every cell or declared with `decimal=`. `PartitionResult`,
  `PartitionManifest` and `PartitionFile` join the public surface. Rules are versioned as
  `partition_rule` v1; see ADR 0014 and `docs/dataset-partitioning.md`.

### Changed

- A run no longer writes `checkpoints/pipeline.json`. Stage receipts live in
  `manifest.json` under `stages`, which already carried them, so resume reads one file
  instead of two copies of the same state. A completed manifest no longer declares that
  artifact. Runs produced by 0.2.0 still load, and an incomplete one still resumes,
  because the receipts it resumes from were always in the manifest too.
- `DistanceResult` reports `ncd_min`, `ncd_max` and `ncd_out_of_range_count`. They are
  measured during the matrix validation pass the distance stage already performs, so the
  orchestrator no longer walks the matrix a second time to fill `report.json`. The
  reported values are unchanged.

### Fixed

- The public attributes of the published classes declare their types. `DamicoreError.code`
  and `.context`, the same two on each stage's error base, and `DistanceMatrixView.path`
  and `.labels` were left to inference. That resolves correctly in this workspace, but a
  consumer type-checks the wheel with their own checker, which may resolve an inferred
  attribute another way; `DamicoreError` is the base of every public error class, so the
  whole hierarchy was reported as partially unknown. Runtime behaviour is unchanged --
  the types were always these, and are now declared.

## 0.2.0

### Breaking

- The input contract is a source axis rather than one CSV. `run` and `estimate` take
  `source_kind` (`delimited`, `xlsx`, or `files`), and `split`, `delimiter`, `encoding`,
  `sheet`, `recursive` and `include_hidden` apply only to the sources that define them. A
  setting that does not apply raises `ConfigurationError` instead of being ignored.
- `CSVFormatError` is now `DatasetFormatError`, with code `dataset_format_error`; it covers
  spreadsheets as well as delimited text.
- The normalization manifest and the run manifest are schema version 2. Their `input` block
  is a union discriminated on `kind`, and the run configuration hash changed, so existing
  run directories are not reused. Completed 0.1 runs cannot be loaded by 0.2.
- `damicore_normalizer.normalize_csv` remains for delimited datasets, but
  `materialize_objects` is the entry point for every source. `NormalizationConfig` now
  carries a `source` (`DelimitedSource`, `SpreadsheetSource`, or `FileCorpusSource`)
  instead of top-level `split`, `delimiter` and `encoding`.
- `ResourceEstimate` reports `source_kind` and `source_paths` in place of `csv_path`, and
  `split` is `None` for a files source.

### Added

- A `files` object source: pass files, a directory, or both, and each file becomes one
  object with its bytes unchanged. Objects may be binary. Files are ordered by relative
  POSIX path, labelled by it so basenames may repeat, identified by a digest over the whole
  ordered set, and copied into the run directory so it stays self-contained. An empty file,
  a symlink, a non-regular entry, a duplicate path, and a corpus of fewer than two files
  are each refused with a stable code.
- An `xlsx` dataset source reading `.xlsx` and `.xlsm` through openpyxl's read-only row
  iterator, so the bounded-memory invariant holds. The used range is trimmed to the real
  data rectangle, a workbook with several worksheets requires the name, and formulas are
  stored as text and never evaluated.
- `cell_text_rule` v1, recorded in the manifest: the total, engine-independent rule that
  turns typed cells into text. A `.csv` and an `.xlsx` of the same logical table produce
  identical object bytes.
- `object_encoding` in the normalization manifest (`json-lines/1` or `raw-bytes/1`), so a
  distance is attributable to the bytes it measured.
- `NormalizationManifest` in `damicore_normalizer`'s public surface. It was already the
  documented contract between stages, so validating `manifest.json` no longer means reaching
  past the package's public API to do it.
- `openpyxl>=3.1,<4` as a runtime dependency of `damicore-normalizer`.
- ADRs 0006-0010 recording the source axis, run self-containment, the named object
  encoding, the spreadsheet engine, and the cell-text rule.

### Fixed

- Declare `numpy` in `damicore`, which imports it directly, and drop it from
  `damicore-clusterizer`, which never did. Installing `damicore-clusterizer` alone no
  longer pulls NumPy.
- Fix the stage examples on PyPI: the tree-builder and clusterizer examples now read the
  paths the previous stage actually writes, and the distance example carries the
  `if __name__ == "__main__":` guard its process pool requires.
- Correct the documented meaning of CLI exit status 4: it covers any failed stage, not
  only artifact validation.
- Document the public API. Every exported symbol now carries a docstring, and `run`,
  `estimate` and `load_result` document their parameters, returns and failure modes.

### Unchanged

- Delimited object bytes are identical to 0.1, verified differentially across quoted cells,
  embedded newlines and tabs, Unicode, blank lines, and both splits. Delimited text already
  accepted any single-character delimiter, so `.tsv` and `.txt` are documented rather than
  added.
- Legacy `.xls` stays out of scope and raises a typed error naming the conversion.

## 0.1.0

- Define the first public API for estimate, execution, loading, and results.
- Add canonical CSV normalization, exact resumable NCD, deterministic Neighbor
  Joining, and FastGreedy leaf clustering.
- Add versioned, hashed artifacts; resource gates; CLI; wheel and release gates.
