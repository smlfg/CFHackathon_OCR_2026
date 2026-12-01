"""Axis A (image preprocessing). Baseline = 3x3 median denoise (tatr_experiment.py --denoise)."""
from PIL import Image, ImageFilter


def preprocess(img: Image.Image) -> Image.Image:
    return img.filter(ImageFilter.MedianFilter(3))
