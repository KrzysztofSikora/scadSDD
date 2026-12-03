"""Verify a model's requirements ledger (specs/<model>/requirements.yaml).

    python tools/check_requirements.py planter

Fails (exit 1) when:
* an ``active`` requirement has no ``verified_by`` entry, or one of them
  does not resolve (``test:<file>::<function>`` must exist;
  ``check:<id>`` must be ``passed`` in every current validation report of
  the model),
* a ``superseded`` requirement does not point to an existing active one,
* any requirement is ``open-conflict`` — work must stop and the listed
  question must be asked to the user (skill ``requirements-ledger``).
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path
from typing import Any

import yaml

try:
    from tools._models import REPO_ROOT, get
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools._models import REPO_ROOT, get

STATUSES = {"active", "superseded", "open-conflict"}
REQUIRED = {"id", "text", "source", "status"}


def _test_exists(root: Path, ref: str) -> bool:
    file_part, _, func = ref.partition("::")
    path = root / file_part
    if not path.is_file() or not func:
        return False
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return any(
        isinstance(node, ast.FunctionDef) and node.name == func for node in ast.walk(tree)
    )


def _check_status(reports: list[dict[str, Any]], check_id: str) -> str | None:
    """None if passed everywhere it applies, else a reason.

    A report may list a check under ``not_applicable_checks`` (with a reason)
    — e.g. a decorative-pattern check for a form that takes no patterns. Such
    a report is skipped, but the check must still pass in at least one report.
    """
    if not reports:
        return "no validation report found (run the model's `all`)"
    ran = 0
    for report in reports:
        statuses = {c["id"]: c["status"] for c in report.get("checks", [])}
        variant = (report.get("variant") or {}).get("id", "-")
        if check_id not in statuses:
            if check_id in (report.get("not_applicable_checks") or {}):
                continue
            return f"check missing in report (variant {variant})"
        if statuses[check_id] != "passed":
            return f"check {statuses[check_id]} (variant {variant})"
        ran += 1
    if ran == 0:
        return "check not applicable in any report"
    return None


def verify(ledger: dict[str, Any], root: Path, reports: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """Return (problems, open_conflict_questions)."""
    problems: list[str] = []
    questions: list[str] = []
    reqs = ledger.get("requirements") or []
    ids = [r.get("id") for r in reqs]
    for dup in {i for i in ids if ids.count(i) > 1}:
        problems.append(f"duplicate id {dup}")
    by_id = {r.get("id"): r for r in reqs}
    for r in reqs:
        rid = r.get("id", "?")
        missing = REQUIRED - r.keys()
        if missing:
            problems.append(f"{rid}: missing field(s) {sorted(missing)}")
            continue
        status = r["status"]
        if status not in STATUSES:
            problems.append(f"{rid}: unknown status {status!r}")
        elif status == "active":
            refs = r.get("verified_by") or []
            if not refs:
                problems.append(f"{rid}: active but not verified by any test/check")
            for ref in refs:
                kind, _, target = ref.partition(":")
                if kind == "test":
                    if not _test_exists(root, target):
                        problems.append(f"{rid}: test not found: {target}")
                elif kind == "check":
                    reason = _check_status(reports, target)
                    if reason:
                        problems.append(f"{rid}: {target}: {reason}")
                else:
                    problems.append(f"{rid}: bad verified_by entry {ref!r}")
        elif status == "superseded":
            succ = r.get("superseded_by")
            if succ not in by_id or by_id[succ].get("status") != "active":
                problems.append(f"{rid}: superseded_by {succ!r} is not an active requirement")
        elif status == "open-conflict":
            questions.append(
                f"{rid} ({r['text']}) conflicts with {r.get('conflicts_with', [])}: "
                f"{r.get('question', 'ASK THE USER')}"
            )
    return problems, questions


def main(argv: list[str] | None = None, root: Path = REPO_ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model")
    args = ap.parse_args(argv)
    m = get(args.model, root)
    if not m.requirements_yaml.exists():
        print(f"{m.requirements_yaml} does not exist — create the ledger first "
              "(skill requirements-ledger).")
        return 2
    ledger = yaml.safe_load(m.requirements_yaml.read_text(encoding="utf-8")) or {}
    reports = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(root.glob(m.reports_glob))]
    problems, questions = verify(ledger, root, reports)
    reqs = ledger.get("requirements") or []
    counts = {s: sum(1 for r in reqs if r.get("status") == s) for s in sorted(STATUSES)}
    print(f"{args.model}: {len(reqs)} requirements {counts}, {len(reports)} report(s)")
    for p in problems:
        print(f"  PROBLEM  {p}")
    for q in questions:
        print(f"  BLOCKED  {q}")
    if questions:
        print("STOP: resolve open conflicts with the user before changing geometry.")
    if not problems and not questions:
        print("OK")
    return 1 if problems or questions else 0


if __name__ == "__main__":
    sys.exit(main())
