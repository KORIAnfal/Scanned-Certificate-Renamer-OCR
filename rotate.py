r"""
Rotate every page of PDF(s) by 180° (lossless: no re-scan, no quality loss).

Usage:
    python rotate_pdf.py file.pdf                 # -> rotated\file.pdf
    python rotate_pdf.py .\pdfs\                  # all PDFs in folder -> .\pdfs\rotated\
    python rotate_pdf.py .\pdfs\ --overwrite      # replace the originals
    python rotate_pdf.py file.pdf --angle 90      # 90 / 180 / 270
"""
import argparse
from pathlib import Path

import pymupdf


def rotate(pdf: Path, out: Path, angle: int):
    with pymupdf.open(pdf) as doc:
        for page in doc:
            page.set_rotation((page.rotation + angle) % 360)
        if out == pdf:
            doc.saveIncr()                       # overwrite in place
        else:
            doc.save(out, garbage=3, deflate=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="a PDF file or a folder of PDFs")
    ap.add_argument("--angle", type=int, default=180, choices=[90, 180, 270])
    ap.add_argument("--overwrite", action="store_true", help="replace originals")
    args = ap.parse_args()

    p = Path(args.path)
    pdfs = [p] if p.is_file() else sorted(p.glob("*.pdf"))
    if not pdfs:
        print(f"No PDF found at: {p.resolve()}")
        return

    for pdf in pdfs:
        if args.overwrite:
            out = pdf
        else:
            out_dir = pdf.parent / "rotated"
            out_dir.mkdir(exist_ok=True)
            out = out_dir / pdf.name
        try:
            rotate(pdf, out, args.angle)
            print(f"[OK ] {pdf.name}  ->  {out}")
        except Exception as e:
            print(f"[ERR] {pdf.name}: {e}")


if __name__ == "__main__":
    main()