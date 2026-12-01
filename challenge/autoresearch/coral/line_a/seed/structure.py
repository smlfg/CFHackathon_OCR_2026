"""Axis C (structure). Verbatim from scripts/tatr_experiment.py: TATR boxes -> grid -> cells."""
import numpy as np
import torch
from PIL import Image

SCORE_THRESHOLD = 0.5

def max_resize(img: Image.Image, max_size: int) -> Image.Image:
    w, h = img.size
    scale = max_size / max(w, h)
    if scale >= 1:
        return img
    return img.resize((int(round(scale * w)), int(round(scale * h))))


def to_tensor(img: Image.Image) -> torch.Tensor:
    arr = np.asarray(img, dtype=np.float32) / 255.0
    arr = (arr - np.array([0.485, 0.456, 0.406], dtype=np.float32)) / np.array(
        [0.229, 0.224, 0.225], dtype=np.float32
    )
    return torch.from_numpy(arr.transpose(2, 0, 1))[None]


def boxes_from_outputs(outputs, size, id2label):
    probs = outputs.logits.softmax(-1)[0]
    scores, labels = probs.max(-1)
    boxes = outputs.pred_boxes[0].detach().cpu().numpy()  # cxcywh, normalized
    w, h = size
    cx, cy, bw, bh = boxes[:, 0] * w, boxes[:, 1] * h, boxes[:, 2] * w, boxes[:, 3] * h
    xyxy = np.stack([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], axis=1)
    out = []
    for (x0, y0, x1, y1), score, label in zip(xyxy, scores.tolist(), labels.tolist()):
        name = id2label.get(int(label), "no object")
        if name == "no object" or score < SCORE_THRESHOLD:
            continue
        out.append({"label": name, "score": float(score),
                    "bbox": [float(x0), float(y0), float(x1), float(y1)]})
    return out


def area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def inter(a, b):
    return [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]


def overlap_frac(inner, outer):
    """share of `inner` covered by `outer`"""
    if area(inner) <= 0:
        return 0.0
    return area(inter(inner, outer)) / area(inner)


def iou(a, b):
    i = inter(a, b)
    ai, au = area(i), area(a) + area(b) - area(i)
    return ai / au if au > 0 else 0.0


def nms(objects, labels, threshold):
    """Greedy NMS per class. TATR's own postprocess only de-duplicates headers
    and spanning cells; off-distribution (degraded) input makes the detector
    emit 2-4 near-duplicates of the same row/column, which then explodes the
    row x column grid."""
    if threshold <= 0:
        return objects
    out = []
    for label in labels:
        group = sorted([o for o in objects if o["label"] == label],
                       key=lambda o: -o["score"])
        keep = []
        for cand in group:
            if all(iou(cand["bbox"], k["bbox"]) < threshold for k in keep):
                keep.append(cand)
        out.extend(keep)
    out.extend([o for o in objects if o["label"] not in labels])
    return out


def union(boxes):
    return [min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes)]


# ------------------------------------------------------- boxes -> grid -> cells
def structure_to_cells(objects, no_spans=False):
    rows = sorted([o for o in objects if o["label"] == "table row"], key=lambda o: o["bbox"][1])
    cols = sorted([o for o in objects if o["label"] == "table column"], key=lambda o: o["bbox"][0])
    spans = [] if no_spans else [o for o in objects
                                 if o["label"] in ("table spanning cell", "table projected row header")]
    header_objs = [o for o in objects if o["label"] == "table column header"]

    header_rows = set()
    for r, row in enumerate(rows):
        h = max(1e-6, row["bbox"][3] - row["bbox"][1])
        for hd in header_objs:
            i = inter(row["bbox"], hd["bbox"])
            if (i[3] - i[1]) / h >= 0.5:
                header_rows.add(r)

    cells, subcells = [], []
    for r, row in enumerate(rows):
        for c, col in enumerate(cols):
            rect = inter(row["bbox"], col["bbox"])
            if area(rect) <= 0:
                continue
            cell = {"bbox": rect, "rows": {r}, "cols": {c}, "header": r in header_rows}
            if any(overlap_frac(rect, s["bbox"]) > 0.5 for s in spans):
                subcells.append(cell)
            else:
                cells.append(cell)

    for s in spans:
        covered = [sc for sc in subcells if overlap_frac(sc["bbox"], s["bbox"]) > 0.5]
        if not covered:
            continue
        rows_hit = set().union(*(sc["rows"] for sc in covered))
        cols_hit = set().union(*(sc["cols"] for sc in covered))
        cells.append({
            "bbox": union([sc["bbox"] for sc in covered]),
            "rows": rows_hit,
            "cols": cols_hit,
            "header": all(sc["header"] for sc in covered),
        })

    out = []
    for cell in sorted(cells, key=lambda x: (min(x["rows"]), min(x["cols"]))):
        out.append({
            "r": min(cell["rows"]), "c": min(cell["cols"]),
            "rs": len(cell["rows"]), "cs": len(cell["cols"]),
            "header": bool(cell["header"]),
            "bbox": [round(v, 1) for v in cell["bbox"]],
        })
    return out, len(rows), len(cols), len(spans)


