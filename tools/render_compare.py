"""Side-by-side comparison of current previews vs an archived release.

    python tools/render_compare.py planter --variant medium --against 2.0.0

Writes ``<output>/<variant>/review/compare-<preview>.png`` for every preview
present in both (gitignored, for review only) and prints which previews
are new / missing. Exit 1 if the release or current previews are missing.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

try:
    from tools._models import REPO_ROOT, get
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools._models import REPO_ROOT, get


def side_by_side(left: Path, right: Path, out: Path, labels: tuple[str, str]) -> None:
    a, b = Image.open(left).convert("RGB"), Image.open(right).convert("RGB")
    h = max(a.height, b.height)
    canvas = Image.new("RGB", (a.width + b.width, h + 40), "white")
    canvas.paste(a, (0, 40))
    canvas.paste(b, (a.width, 40))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 10), labels[0], fill="black")
    draw.text((a.width + 10, 10), labels[1], fill="black")
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)


def main(argv: list[str] | None = None, root: Path = REPO_ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model")
    ap.add_argument("--variant", default=None, help="variant id (planter only)")
    ap.add_argument("--against", required=True, help="released spec_version, e.g. 2.0.0")
    args = ap.parse_args(argv)
    m = get(args.model, root)
    current = m.output / args.variant if args.variant else m.output
    release = m.output / "releases" / f"v{args.against}"
    if args.variant:
        release = release / args.variant
    cur_dir, rel_dir = current / "previews", release / "previews"
    if not cur_dir.is_dir() or not rel_dir.is_dir():
        print(f"Missing previews: current={cur_dir.is_dir()} release={rel_dir.is_dir()}")
        return 1
    cur = {p.name for p in cur_dir.glob("*.png")}
    rel = {p.name for p in rel_dir.glob("*.png")}
    for name in sorted(cur & rel):
        out = current / "review" / f"compare-{name}"
        side_by_side(rel_dir / name, cur_dir / name, out, (f"v{args.against}", "current"))
        print(f"  compare  {out.relative_to(root)}")
    for name in sorted(cur - rel):
        print(f"  new      {name}")
    for name in sorted(rel - cur):
        print(f"  missing  {name} (was in v{args.against})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
