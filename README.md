# Scanned Certificate Renamer
 
Automatically renames scanned PDF certificates by their course title and training period. Runs fully offline.
 
## Files
 
| File | Description |
|---|---|
| `code.py` | Command-line batch renaming of a PDF or a folder of PDFs |
| `rotate.py` | Command-line page rotation (90°, 180°, 270°), used to fix upside-down or sideways scans before renaming |
 
## OCR
 
[Tesseract OCR](https://github.com/tesseract-ocr/tesseract) with the French model (`fra`), called through `pytesseract`.
 
## How it works
 
1. **Render** page 1 only at 300 DPI in grayscale (PyMuPDF).
2. **Preprocess** with auto-contrast and binarization (Pillow).
3. **Read** the text with Tesseract. If something is missing, retry on the grayscale image.
4. **Extract** with regular expressions:
   - the course title: first text between `« »`
   - the training period: `du <start date> au <end date>`
5. **Save** the whole PDF as `Title - du start au end.pdf` in a separate folder. `code.py` does not modify the originals.
 
## Supported certificates
 
- Scanned or digital PDF certificates, mainly in **French**
- Course title written between `« »` (OCR must read the marks as `«` and `»`)
- Period written as `du : 20/10/2026 au : 24/10/2026` (month names such as `20 octobre 2026` also work)
 
## Result
 
```
scan_001.pdf  ->  Data Science - du 20-10-2026 au 24-10-2026.pdf
```
 
A file with no readable title is skipped and reported. A file with no period is named by its title only, unless `--require-date` is used.
 
## Installation
 
Install Tesseract with French language data, then:
 
```bash
pip install pymupdf pytesseract pillow
```
 
## Usage
 
```bash
python code.py "path/to/pdfs"              # output in path/to/pdfs/renamed
python code.py "path/to/pdfs" -o "output"  # custom output folder
python code.py "path/to/pdfs" --dry-run    # preview only
python code.py "path/to/pdfs" --require-date  # skip files without a period
python code.py "path/to/pdfs" --debug      # show OCR text
 
# rotate first if scans are upside down or sideways
python rotate.py file.pdf                  # 180°, saved in rotated/
python rotate.py "path/to/pdfs" --angle 90 # all PDFs in a folder
python rotate.py file.pdf --overwrite      # replace the original
python code.py "path/to/pdfs/rotated"      # then rename
```
 
Rotation changes only the page orientation, so there is no quality loss.
 
## Limitations
 
OCR can misread letters (for example `I` as `l`), especially on low-quality scans. Check the new names.
 