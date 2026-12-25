"""Renders the pages of the B1 book PDF (scanned, no text layer) to WebP files for the "page + cells" lesson view.

    python -m app.scripts.b1_pages_extract --pdf design/VIZU-Deutsch_B1.pdf --out D:/vz_tmp/work/b1_book_store/pages [--pages 5-25] [--width 1754] [--quality 82]

Output: `NNN.webp` (PDF page number = "Seite", 3 digits) + `manifest.json` (page, width, height, bytes, sha256). Existing files are kept
(re-run with --force to render again). The PDF and the images are copyrighted paid content: they stay OUT of git and are served only through
the access-checked endpoints of `app/api/b1_book`. Needs PyMuPDF (`pymupdf`) and Pillow; both are only used by this offline tool."""

import argparse
import hashlib
import json
from pathlib import Path


def parse_pages(spec: str | None, total: int) -> list[int]:
    if not spec:
        return list(range(1, total + 1))
    pages: set[int] = set()
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        lo, hi = int(a), int(b or a)
        pages.update(range(max(1, lo), min(total, hi) + 1))
    return sorted(pages)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pages", help="e.g. 5-25,30 (default: all)")
    ap.add_argument("--width", type=int, default=1754)
    ap.add_argument("--quality", type=int, default=82)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    import pymupdf  # noqa: PLC0415 - offline tool dependency
    from PIL import Image  # noqa: PLC0415

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(args.pdf)
    manifest_path = out / "manifest.json"
    manifest: dict[str, dict] = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    done = 0
    for number in parse_pages(args.pages, doc.page_count):
        target = out / f"{number:03d}.webp"
        if target.exists() and not args.force and str(number) in manifest:
            continue
        page = doc[number - 1]
        scale = args.width / page.rect.width
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        img.save(target, "WEBP", quality=args.quality, method=6)
        data = target.read_bytes()
        manifest[str(number)] = {"width": pix.width, "height": pix.height, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        done += 1
        if done % 25 == 0:
            print(f"{done} pages ...", flush=True)
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True), "utf-8")
    total_bytes = sum(m["bytes"] for m in manifest.values())
    print(f"rendered {done}, manifest {len(manifest)} pages, {total_bytes / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
