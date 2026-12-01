"""Trim trailing empty space from captured page screenshots."""
import glob
import os

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))

for path in sorted(glob.glob(os.path.join(BASE, '*.png'))):
    if os.path.basename(path).startswith('_'):
        continue
    image = Image.open(path).convert('RGB')
    pixels = np.asarray(image)
    background = pixels[-1, -1]
    mask = np.any(pixels != background, axis=2)
    rows = np.where(mask.any(axis=1))[0]
    if not len(rows):
        continue
    height = min(pixels.shape[0], int(rows.max()) + 1 + 48)
    if height < pixels.shape[0]:
        image.crop((0, 0, pixels.shape[1], height)).save(path)
    print(f'{os.path.basename(path):22s} {pixels.shape[1]}x{height}')
