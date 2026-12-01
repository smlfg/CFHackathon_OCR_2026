"""Axis B (text recognition). Verbatim from scripts/tatr_experiment.py ocr_cells: Tesseract per cell crop."""
from PIL import Image


def ocr_cells(img, cells):
    import pytesseract

    for c in cells:
        x0, y0, x1, y1 = [int(round(v)) for v in c["bbox"]]
        pad = 2
        crop = img.crop((max(0, x0 - pad), max(0, y0 - pad),
                         min(img.width, x1 + pad), min(img.height, y1 + pad)))
        if crop.width < 40:
            crop = crop.resize((crop.width * 3, crop.height * 3), Image.LANCZOS)
        try:
            text = pytesseract.image_to_string(crop, config="--psm 7").strip()
        except Exception:
            text = ""
        c["text"] = " ".join(text.split())
    return cells
