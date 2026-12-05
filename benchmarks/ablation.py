"""Measure the pipeline against the canonical cases, and hold it to what it measured before.

Every case in `synthetic_data.CASES` is run under each configuration of the grid, and scored
by the adjusted Rand index between the partition the run reports and the grouping the case
planted. `--grid default` runs the pipeline's defaults only; `--grid full` runs every
compressor and every pairing the distance stage declares, each with the number of groups
chosen by modularity and fixed at the planted count. The grid is read from the stage's own
types, so a compressor added there is measured here without an edit.

`--output` writes the measurements; a file written that way is a baseline. `--check` compares
a run with a baseline and exits 1 on any difference it holds the pipeline to:

- under the same codecs, the partition of every configuration is exactly the pinned one. The
  pipeline is deterministic for given codecs, so the only tolerance is zero;
- a configuration measured and not pinned, or pinned and not measured, is a failure, so a new
  case or compressor has to be pinned in a reviewed diff;
- a case that claims recovery reaches an index of 1.0 under the default configuration, under
  any codecs.

Under other codecs the partitions are not compared, and the report says so; the other two
rules hold under any codecs. `--require-codecs` makes other codecs a failure instead, so a
gate cannot pass while comparing no partition at all.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from collections.abc import Sequence
from itertools import product
from pathlib import Path
from typing import Any, get_args

import igraph as ig
from damicore import ExecutionConfig, run
from damicore_distance import DistanceConfig, codec_fingerprint
from damicore_distance.config import Compressor, Pairing
from synthetic_data import CASES, Case

K_RULES = ("modularity", "reference")
DEFAULT = (DistanceConfig().compressor.name, DistanceConfig().pairing.name, K_RULES[0])

Row = dict[str, Any]


def _names(union: object) -> list[str]:
    """Every `name` a discriminated union of the stage's models accepts, in declared order."""
    members: tuple[Any, ...] = get_args(get_args(union)[0])
    return [
        str(name) for member in members for name in get_args(member.model_fields["name"].annotation)
    ]


def grid(kind: str) -> list[tuple[str, str, str]]:
    if kind == "default":
        return [DEFAULT]
    return list(product(_names(Compressor), _names(Pairing), K_RULES))


def adjusted_rand(reference: Sequence[int], found: Sequence[int]) -> float:
    return ig.compare_communities(reference, found, method="adjusted_rand")


def _check_adjusted_rand() -> None:
    # A known exact value, worked by hand from the contingency table: the index is
    # (2 - 6*3/15) / ((6 + 3)/2 - 6*3/15) = 8/33. Run before any measurement, so a wrong
    # method name or a changed definition stops the script instead of scoring every row.
    worked = adjusted_rand([0, 0, 0, 1, 1, 1], [0, 0, 1, 1, 2, 2])
    identical = adjusted_rand([0, 0, 1, 1], [1, 1, 0, 0])
    if abs(worked - 8 / 33) > 1e-12 or identical != 1.0:
        raise RuntimeError(f"adjusted Rand index is not the one this script expects: {worked}")


def _partition_sha256(found: dict[str, int]) -> str:
    """Digest of the partition itself, so renumbering the clusters is not a change."""
    groups: dict[int, list[str]] = {}
    for label, cluster in found.items():
        groups.setdefault(cluster, []).append(label)
    canonical = sorted(sorted(members) for members in groups.values())
    return hashlib.sha256(json.dumps(canonical).encode()).hexdigest()


def measure(case: Case, configuration: tuple[str, str, str], output_dir: Path) -> Row:
    compressor, pairing, k_rule = configuration
    groups = len(set(case.reference.values()))
    result = run(
        case.path,
        source_kind=case.source_kind,
        split=case.split,
        compressor=compressor,
        pairing=pairing,
        num_clusters=groups if k_rule == "reference" else None,
        output_dir=output_dir,
        progress=False,
        execution=ExecutionConfig(workers=1),
    )
    try:
        labels: list[str] = result.membership["label"].tolist()
        clusters: list[int] = result.membership["cluster"].tolist()
        manifest = json.loads(result.artifacts.manifest.read_text(encoding="utf-8"))
    finally:
        result.close()
    found = dict(zip(labels, clusters, strict=True))
    order = sorted(case.reference)
    return {
        "case": case.name,
        "compressor": compressor,
        "pairing": pairing,
        "k_rule": k_rule,
        "config_hash": manifest["config_hash"],
        "clusters": len(set(clusters)),
        "ari": adjusted_rand(
            [case.reference[label] for label in order], [found[label] for label in order]
        ),
        "partition_sha256": _partition_sha256(found),
    }


def _key(row: Row) -> tuple[str, str, str, str]:
    return (row["case"], row["compressor"], row["pairing"], row["k_rule"])


def check(measured: Row, baseline: Row, recovers: dict[str, bool]) -> list[str]:
    """Every difference between a measurement and a baseline that `--check` refuses."""
    failures: list[str] = []
    pinned = {_key(row): row for row in baseline["rows"]}
    rows = {_key(row): row for row in measured["rows"]}
    failures += [f"{key}: pinned but not measured" for key in sorted(pinned.keys() - rows)]
    failures += [f"{key}: measured but not pinned" for key in sorted(rows.keys() - pinned)]
    if measured["codec"] == baseline["codec"]:
        for key in sorted(pinned.keys() & rows.keys()):
            before, after = pinned[key], rows[key]
            if (
                before["partition_sha256"] != after["partition_sha256"]
                or before["ari"] != after["ari"]
            ):
                failures.append(f"{key}: partition changed, ARI {before['ari']} -> {after['ari']}")
    for key, row in sorted(rows.items()):
        if key[1:] == DEFAULT and recovers[row["case"]] and row["ari"] != 1.0:
            failures.append(f"{key}: claims recovery, ARI {row['ari']}")
    return failures


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--grid", choices=("default", "full"), default="default")
    parser.add_argument("--output", type=Path, help="write the measurements here")
    parser.add_argument("--check", type=Path, help="baseline to hold the measurements to")
    parser.add_argument(
        "--require-codecs",
        action="store_true",
        help="with --check, fail when the codecs differ from the baseline's",
    )
    arguments = parser.parse_args(argv)

    _check_adjusted_rand()
    recovers: dict[str, bool] = {}
    rows: list[Row] = []
    with tempfile.TemporaryDirectory(prefix="damicore-ablation-") as scratch:
        root = Path(scratch)
        for build in CASES:
            case = build(root / "cases" / build.__name__)
            recovers[case.name] = case.recovers
            for configuration in grid(arguments.grid):
                rows.append(
                    measure(
                        case, configuration, root / "runs" / case.name / "-".join(configuration)
                    )
                )
    measured: Row = {"codec": codec_fingerprint(), "rows": rows}

    payload = json.dumps(measured, indent=2, sort_keys=True) + "\n"
    sys.stdout.write(payload)
    if arguments.output is not None:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(payload, encoding="utf-8")
    if arguments.check is None:
        return 0
    baseline: Row = json.loads(arguments.check.read_text(encoding="utf-8"))
    failures = check(measured, baseline, recovers)
    if baseline["codec"] != measured["codec"]:
        mismatch = f"codecs {measured['codec']} differ from the baseline's {baseline['codec']}"
        if arguments.require_codecs:
            failures.append(f"{mismatch}; record the baseline under these codecs")
        else:
            sys.stderr.write(f"{mismatch}: the pinned partitions were not compared\n")
    for failure in failures:
        sys.stderr.write(f"FAIL {failure}\n")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
