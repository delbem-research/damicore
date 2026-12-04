# ADR 0029: The pipeline ends at a verified partition, and an analysis of a run is downstream

Status: proposed. It takes effect when the maintainer merges it; until then the items below
keep the `scope-review` label.

The roadmap in [#47](https://github.com/delbem-research/damicore/issues/47) was written
against 0.3, before `AGENTS.md` closed the package map and said where a new analysis goes. It
proposes three new distributions -- `damicore_validation` (#74), `damicore_labeler` (#71) and
`damicore_bench` (#82) -- and entry points such as `stability`, `classify`, `cold_start` and
`plot_tree`. Eighteen of its items carry `scope-review` because each one asks the same
question: does it belong to a stage, or does it only read what a run produced? Answered item
by item, every pull request would reopen it. This record answers it once, as a rule, and
applies the rule to the open tree.

## The rule

An item's placement follows from what its output needs from the core.

1. **It changes how the reported partition is produced** -- the objects, the matrix, the
   tree, the partition, or the rule that picks the partition. It belongs to the stage that
   owns that output, as a named, versioned rule in the manifest's `method` block
   ([adr-0018]), with a test that could falsify it.
2. **It reads a completed run and produces something else** -- a score, a label, a figure, a
   prediction, a comparison. It is downstream: outside the five published distributions, in
   a caller's notebook, an application or a separate repository. It reads the run through
   `load_result`, which verifies every artifact, and computes through the public stage
   functions: `build_tree` accepts any matrix with its labels, and `cluster_tree` any
   `tree.json`.
3. **It judges the implementation** -- fixtures, ablations, measurements. It is development
   infrastructure under `benchmarks/` and `synthetic_data`, and is never published.
4. **It replaces compression distance.** It is outside the product, whose purpose is the
   regularities a compressor can exploit. A caller who has another matrix already reaches
   the tree and partition stages through rule 2.

Checkpoints are recovery state, not a contract. A downstream consumer must not read
`checkpoints/`. If one needs a value only a checkpoint holds today, for example the compressed
size of each object, then promoting it to a final artifact is a core change under rule 1,
with its own record.

## Applied to the open tree

| Item | Placement | Why |
|---|---|---|
| #63 extend a run with new objects | core: distance, orchestration | reuses measurements to produce the matrix; needs a record against [adr-0007] |
| #67 alternative tree builders | core: tree | a named tree rule |
| #70 alternative community detection | core: clusters | a named partition rule |
| #68 number-of-groups criterion | core, in part | naming today's criterion and recording the modularity curve are core; another criterion enters only as a rule the pipeline adopts, and scoring a saved partition is downstream |
| #66 resampling and consensus trees | core: tree | support values and a consensus change the tree the run reports |
| #77 numeric discretization | core: normalizer | new `object_encoding` values ([adr-0008]); a language-specific text option belongs in an adapter |
| #79 limits from measurement | core: preflight | operational; changes cost, not meaning |
| #82 canonical cases and ablation | development infrastructure | judges the implementation; lives in `benchmarks/`, not a `damicore_bench` distribution |
| #69 Pareto group selection | downstream | its own scope makes it a pure function over a result and caller objectives |
| #74 cluster validation indices | downstream | scores a saved partition |
| #75 stability by resampling | downstream | reruns the public stages on resampled inputs and reports a distribution, without changing the partition |
| #71, #72, #73 cluster labeling | downstream | interpretation of a partition |
| #76 tree rendering | downstream | reads `tree.nwk` and `membership.csv` |
| #80 classify a new object | downstream | reads a finished run; any value it needs from a checkpoint follows the paragraph above |
| #81 cold-start sample selection | downstream | reads a finished run |
| #65 combine representations | downstream | combines matrices of separate runs and feeds the public tree stage |
| #78 binary object source | adapter | domain-specific preparation; writes files that enter through the `files` source, and its external tools stay out of the core |
| #64 pluggable distance metric | outside the product | rule 4 |
| #84 persisting many runs to Drive | downstream | a storage strategy belongs to whoever chose the storage |

An item placed downstream is not rejected. It stays a valid piece of work, and it is no longer
a milestone of this repository's releases.

## What was rejected

- **One new distribution per roadmap group.** Each would add published surface and a
  lockstep SemVer obligation for an analysis that only reads artifacts. That analysis's
  correctness does not depend on the core's internals, so binding it to the core's release
  cadence buys nothing.
- **Analyses inside the `damicore` orchestrator.** The orchestrator owns preflight, running
  the stages and loading results. Interpretation there would make it the owner of every
  question a partition raises.
- **Deciding per item, on its own pull request.** Each item would reopen the same question,
  and the answers would drift apart.

## Consequences

- The core's obligation to downstream work is the artifact contract that `load_result`
  verifies and the public stage functions. Neither changes here.
- Once this record is merged, the milestones are re-planned. Items placed downstream leave
  the release milestones, and `scope-review` is removed from the items this table settles.
- Creating a sixth distribution in this repository for downstream work would amend the
  package map, and needs its own record.
