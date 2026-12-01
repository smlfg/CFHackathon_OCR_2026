"""Line A pipeline: image -> preprocess -> TATR structure -> Tesseract text -> postprocess -> cells JSON.
Usage: python predict.py <images_dir> <out_dir>   (same contract as the official entrypoint)
Baseline equals scripts/tatr_experiment.py --text tesseract --nms 0.3 --denoise."""
import json
import sys
from pathlib import Path

import torch
from PIL import Image
from transformers import TableTransformerForObjectDetection

from ocr import ocr_cells
from postprocess import postprocess
from preprocess import preprocess
from structure import boxes_from_outputs, max_resize, nms, structure_to_cells, to_tensor

MODEL, MAX_DIM, NMS = "microsoft/table-transformer-structure-recognition", 1000, 0.3


def main(images: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = TableTransformerForObjectDetection.from_pretrained(MODEL).to(device).eval()
    id2label = model.config.id2label
    for path in sorted(p for p in images.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg")):
        img = preprocess(Image.open(path).convert("RGB"))
        work = max_resize(img, MAX_DIM)
        with torch.no_grad():
            outputs = model(to_tensor(work).to(device))
        objects = nms(boxes_from_outputs(outputs, work.size, id2label), ("table row", "table column"), NMS)
        cells, *_ = structure_to_cells(objects)
        sx, sy = img.width / work.width, img.height / work.height
        for c in cells:
            c["bbox"] = [c["bbox"][0] * sx, c["bbox"][1] * sy, c["bbox"][2] * sx, c["bbox"][3] * sy]
        cells = postprocess(ocr_cells(img, cells))
        (out / f"{path.stem}.json").write_text(json.dumps(
            [{k: c.get(k, "") for k in ("text", "r", "c", "rs", "cs")} for c in cells],
            ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
