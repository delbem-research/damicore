import csv
import zlib
from collections.abc import Callable
from pathlib import Path

import pytest

from synthetic_data import CASES, Case

pytestmark = pytest.mark.unit


def _objects(case: Case) -> dict[str, bytes]:
    """Return each object's bytes, keyed by the label the pipeline gives it."""
    if case.source_kind == "files":
        return {path.name: path.read_bytes() for path in sorted(case.path.iterdir())}
    with case.path.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    return {
        name: "\n".join(row[index] for row in rows[1:]).encode("utf-8")
        for index, name in enumerate(rows[0])
    }


def _compressed(payload: bytes) -> int:
    stream = zlib.compressobj(level=6, wbits=31)
    return len(stream.compress(payload)) + len(stream.flush())


def _ncd(left: bytes, right: bytes) -> float:
    # Recomputed from the standard library: synthetic_data must not depend on a stage package.
    cx, cy = _compressed(left), _compressed(right)
    return (_compressed(left + right) - min(cx, cy)) / max(cx, cy)


@pytest.mark.parametrize("build", CASES, ids=lambda build: build.__name__)
def test_a_case_is_deterministic(tmp_path: Path, build: Callable[[Path], Case]) -> None:
    first, second = build(tmp_path / "first"), build(tmp_path / "second")

    assert first.reference == second.reference
    assert _objects(first) == _objects(second)


@pytest.mark.parametrize("build", CASES, ids=lambda build: build.__name__)
def test_the_reference_names_exactly_the_objects_the_source_produces(
    tmp_path: Path, build: Callable[[Path], Case]
) -> None:
    case = build(tmp_path)

    assert set(case.reference) == set(_objects(case))


@pytest.mark.parametrize("build", CASES, ids=lambda build: build.__name__)
def test_every_planted_group_has_at_least_two_members(
    tmp_path: Path, build: Callable[[Path], Case]
) -> None:
    # A group of one, or one group, makes the adjusted Rand index say nothing about recovery.
    sizes: dict[int, int] = {}
    for group in build(tmp_path).reference.values():
        sizes[group] = sizes.get(group, 0) + 1

    assert len(sizes) >= 2
    assert min(sizes.values()) >= 2


@pytest.mark.parametrize("build", CASES, ids=lambda build: build.__name__)
def test_a_case_that_claims_recovery_plants_it_under_ncd(
    tmp_path: Path, build: Callable[[Path], Case]
) -> None:
    """Each object's nearest neighbor is in its own group, measured independently of the
    pipeline; a case whose construction does not plant that cannot claim the pipeline finds it.
    """
    case = build(tmp_path)
    if not case.recovers:
        pytest.skip("this case measures, it does not claim recovery")
    objects = _objects(case)

    for label, payload in objects.items():
        nearest = min(
            (other for other in objects if other != label),
            key=lambda other: _ncd(payload, objects[other]),
        )
        assert case.reference[nearest] == case.reference[label], (label, nearest)


def test_cases_have_distinct_names(tmp_path: Path) -> None:
    names = [build(tmp_path / build.__name__).name for build in CASES]

    assert len(names) == len(set(names))


@pytest.mark.parametrize("field", ["name", "provenance", "license", "citation"])
def test_a_case_without_its_declaration_is_refused(tmp_path: Path, field: str) -> None:
    declared = {
        "name": "case",
        "provenance": "generated",
        "license": "Apache-2.0",
        "citation": "none: synthetic",
    }
    declared[field] = " "

    with pytest.raises(ValueError, match=field):
        Case(
            path=tmp_path,
            source_kind="files",
            split=None,
            reference={"a": 0, "b": 0, "c": 1, "d": 1},
            recovers=False,
            **declared,
        )
