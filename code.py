import re
import shutil
import argparse
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image, ImageOps

# Windows: uncomment if tesseract is not on PATH
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Title must be between << >> only. OCR often turns "<<" into "«" and ">>" into "»",
# so those are accepted too. A single < > ‹ › or quotes are NOT accepted.
OPEN = r"(?:«)"
CLOSE = r"(?:»)"
TITLE_RE = re.compile(rf"{OPEN}\s*([^<>«»\s][^<>«»]{{2,199}}?)\s*{CLOSE}", re.S)


def find_title(text: str):
    """Title = first text found between << >> (or « »), nothing else."""
    t = TITLE_RE.search(text)
    return t.group(1) if t else None


MONTHS = r"janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[ée]cembre"
# digits class includes common OCR confusions (O->0, l/I->1, S->5, B->8)
D = r"[0-9OoIlSB]"
# One date: 20/10/2026 or "20 octobre 2026"
ONE = rf"(?:{D}{{1,2}}\s*[/.\-]\s*{D}{{1,2}}\s*[/.\-]\s*{D}{{2,4}}|{D}{{1,2}}(?:er)?\s+(?:{MONTHS})\s+{D}{{4}})"

# "du : 20/10/2026 Au : 24/10/2026"
DATE_RE = re.compile(rf"\bdu\s*[:,]?\s*({ONE})\s*au\s*[:,]?\s*({ONE})", re.I)

OCR_FIX = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "S": "5", "B": "8"})


def first_page_image(pdf: Path) -> Image.Image:
    """Render only page 1 of the PDF."""
    with pymupdf.open(pdf) as doc:
        if doc.page_count == 0:
            raise ValueError("empty PDF")
        pix = doc[0].get_pixmap(dpi=300, colorspace=pymupdf.csGRAY)
    img = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    return ImageOps.autocontrast(img)


def ocr_variants(img: Image.Image):
    """Yield OCR text: binarized first (good for scans), then plain grayscale
    (better for small/light text like 'A suivi la Formation :')."""
    cfg = "--psm 6"
    yield pytesseract.image_to_string(img.point(lambda p: 255 if p > 160 else 0), lang="fra", config=cfg)
    yield pytesseract.image_to_string(img, lang="fra", config=cfg)


def fix_date(d: str) -> str:
    d = re.sub(r"\s+", " ", d).strip()
    if re.search(MONTHS, d, re.I):                            # "12 mars 2026": fix digits only
        parts = d.split(" ")
        return " ".join(p if re.search(MONTHS, p, re.I) or p == "er" else p.translate(OCR_FIX) for p in parts)
    d = re.sub(r"\s", "", d).translate(OCR_FIX)
    return re.sub(r"[/.]", "-", d)                            # "/" not allowed in filenames


def clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip(" .,;:-'\"")
    s = re.sub(r'[\\/:*?"<>|«»]', "-", s)
    return (s[:1].upper() + s[1:])[:150]


def unique(path: Path) -> Path:
    i, p = 2, path
    while p.exists():
        p = path.with_stem(f"{path.stem} ({i})")
        i += 1
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="a PDF file or a folder of PDFs")
    ap.add_argument("-o", "--out", help="output folder (default: <input folder>/renamed)")
    ap.add_argument("--require-date", action="store_true", help="skip PDFs where no date is found")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args()

    p = Path(args.path)
    pdfs = [p] if p.is_file() else sorted(f for f in p.iterdir() if f.suffix.lower() == ".pdf")
    if not pdfs:
        print(f"No PDF found at: {p.resolve()}")
        return

    src_dir = p.parent if p.is_file() else p
    out_dir = Path(args.out) if args.out else src_dir / "renamed"
    if not args.dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)

    for pdf in pdfs:
        t = d = None
        try:
            img = first_page_image(pdf)
            for text in ocr_variants(img):
                if args.debug:
                    print("-" * 60 + f"\n{pdf.name}\n" + text + "\n" + "-" * 60)
                t = t or find_title(text)
                d = d or DATE_RE.search(text)
                if t and d:
                    break
        except Exception as e:
            print(f"[ERR ] {pdf.name}: {e}")
            continue

        if not t or (args.require_date and not d):
            print(f"[SKIP] {pdf.name}: title={'ok' if t else 'MISSING'}, date={'ok' if d else 'MISSING'}")
            continue

        name = clean(t)
        if d:
             name += f" - du {fix_date(d.group(1))} au {fix_date(d.group(2))}"
        new = unique(out_dir / f"{name}.pdf")

        print(f"[OK  ] {pdf.name}  ->  {out_dir.name}/{new.name}")
        if not args.dry_run:
            shutil.copy2(pdf, new)                             # whole PDF copied, original untouched


if __name__ == "__main__":
    main()