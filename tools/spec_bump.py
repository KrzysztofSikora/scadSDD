"""Bump a model's spec_version deterministically and prepare the paperwork.

    python tools/spec_bump.py planter major --reason "..." --req REQ-009 --req REQ-010

* MAJOR — the construction / part count / interfaces change.
* MINOR — something is added without breaking existing variants
  (new variant, new pattern module, new optional feature).
* PATCH — a correction that does not change the intended geometry.

Updates ``spec_version`` in parameters.yaml and in the spec.md metadata
table, regenerates the YAML mirror, appends a decision-log template to
decisions.md and refuses if that version was already released.
It never edits CHANGELOG, code or tests — those are listed as next steps.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import re
import sys
from pathlib import Path

try:
    from tools import spec_sync
    from tools._models import REPO_ROOT, get
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools import spec_sync
    from tools._models import REPO_ROOT, get

_YAML_VERSION = re.compile(r'(spec_version:\s*")(\d+)\.(\d+)\.(\d+)(")')
_MD_VERSION = re.compile(r"(Wersja specyfikacji\s*\|\s*`)(\d+\.\d+\.\d+)(`)")


def bumped(version: tuple[int, int, int], level: str) -> tuple[int, int, int]:
    major, minor, patch = version
    if level == "major":
        return major + 1, 0, 0
    if level == "minor":
        return major, minor + 1, 0
    if level == "patch":
        return major, minor, patch + 1
    raise ValueError(f"level must be major|minor|patch, got {level!r}")


def main(argv: list[str] | None = None, root: Path = REPO_ROOT,
         today: _dt.date | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model")
    ap.add_argument("level", choices=("major", "minor", "patch"))
    ap.add_argument("--reason", required=True, help="one line: why the version changes")
    ap.add_argument("--req", action="append", default=[],
                    help="requirement id(s) from requirements.yaml driving the change")
    args = ap.parse_args(argv)
    m = get(args.model, root)

    ytext = m.parameters_yaml.read_text(encoding="utf-8")
    match = _YAML_VERSION.search(ytext)
    if not match:
        print(f"{m.parameters_yaml}: no spec_version found.")
        return 1
    old = tuple(int(g) for g in match.group(2, 3, 4))
    new = bumped(old, args.level)  # type: ignore[arg-type]
    old_s, new_s = ".".join(map(str, old)), ".".join(map(str, new))

    released = list((m.output / "releases").glob(f"v{new_s}*"))
    if released:
        print(f"Refusing: v{new_s} already released at {released[0]}.")
        return 1
    if not args.req:
        print("Refusing: name the driving requirement(s) with --req (see requirements-ledger).")
        return 1

    m.parameters_yaml.write_text(
        _YAML_VERSION.sub(lambda g: f"{g.group(1)}{new_s}{g.group(5)}", ytext, count=1),
        encoding="utf-8",
    )
    mtext = m.spec_md.read_text(encoding="utf-8")
    if _MD_VERSION.search(mtext):
        m.spec_md.write_text(
            _MD_VERSION.sub(lambda g: f"{g.group(1)}{new_s}{g.group(3)}", mtext, count=1),
            encoding="utf-8",
        )
    spec_sync.write(m.parameters_yaml, m.spec_md)

    date = (today or _dt.date.today()).isoformat()
    template = (
        f"\n## {date} — v{new_s} — {args.reason}\n\n"
        f"**Wymagania**: {', '.join(args.req)} (`requirements.yaml`)\n\n"
        "**Problem**: TODO\n\n"
        "**Rozważone opcje**: TODO (skill `design-options`; wybór użytkownika)\n\n"
        "**Decyzja**: TODO\n\n"
        "**Zmienione parametry / konsekwencje**: TODO\n\n"
        "**Wartości do potwierdzenia przez użytkownika**: TODO (albo „brak”)\n"
    )
    with m.decisions_md.open("a", encoding="utf-8") as fh:
        fh.write(template)

    print(f"{args.model}: spec_version {old_s} -> {new_s}")
    print("Next steps (not automated):")
    print(f"  1. Fill the TODOs at the end of {m.decisions_md.relative_to(root)}")
    print("  2. Update spec.md prose/tables, constraints.md, requirements.yaml")
    print("  3. CHANGELOG.md entry; code + tests; make test")
    print(f"  4. python tools/check_requirements.py {args.model}")
    print("  5. release (skill release-and-commit)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
