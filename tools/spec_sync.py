"""Keep the fenced ```yaml mirror in spec.md identical to parameters.yaml.

    python tools/spec_sync.py planter --check   # exit 1 if they differ
    python tools/spec_sync.py planter --write   # regenerate the mirror

The mirror is everything from the line ``project:`` to the end of
parameters.yaml (the file's header comment is not copied). Never edit the
mirror by hand.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

try:
    from tools._models import REPO_ROOT, get
except ImportError:  # executed as a script: python tools/spec_sync.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools._models import REPO_ROOT, get

FENCE = "```yaml\n"


def mirror_body(parameters_text: str) -> str:
    start = parameters_text.find("project:")
    if start == -1:
        raise ValueError("parameters.yaml has no top-level 'project:' key.")
    return parameters_text[start:].rstrip("\n") + "\n"


def _block_span(spec_text: str) -> tuple[int, int]:
    start = spec_text.find(FENCE)
    if start == -1:
        raise ValueError("spec.md has no fenced ```yaml block.")
    start += len(FENCE)
    end = spec_text.find("```", start)
    if end == -1:
        raise ValueError("spec.md fenced ```yaml block is not closed.")
    return start, end


def in_sync(parameters_yaml: Path, spec_md: Path) -> bool:
    start, end = _block_span(spec_md.read_text(encoding="utf-8"))
    mirror = yaml.safe_load(spec_md.read_text(encoding="utf-8")[start:end])
    return mirror == yaml.safe_load(parameters_yaml.read_text(encoding="utf-8"))


def write(parameters_yaml: Path, spec_md: Path) -> bool:
    """Regenerate the mirror; return True if spec.md changed."""
    text = spec_md.read_text(encoding="utf-8")
    start, end = _block_span(text)
    new = text[:start] + mirror_body(parameters_yaml.read_text(encoding="utf-8")) + text[end:]
    if new != text:
        spec_md.write_text(new, encoding="utf-8")
        return True
    return False


def main(argv: list[str] | None = None, root: Path = REPO_ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    m = get(args.model, root)
    if args.write:
        changed = write(m.parameters_yaml, m.spec_md)
        print(f"{m.spec_md}: {'mirror regenerated' if changed else 'already in sync'}")
        return 0
    ok = in_sync(m.parameters_yaml, m.spec_md)
    print(f"{m.spec_md}: {'IN SYNC' if ok else 'OUT OF SYNC — run with --write'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
