"""
image_utils.py – Convert a raster image into a binary CA grid.

Pipeline:
  1. Open with Pillow (any format: JPEG, PNG, BMP, HEIC, etc.)
  2. Auto-crop to the face region using a simple centre-weighted crop
  3. Resize to (cols × rows) with Lanczos resampling
  4. Convert to greyscale
  5. Apply Floyd-Steinberg dithering → 1-bit image
     (dithering preserves edge detail far better than a hard threshold)
  6. Invert so dark regions → alive cells (faces are typically darker than bg)
  7. Return as uint8 numpy array shaped (rows, cols)

Usage:
  from image_utils import image_to_grid, open_image_dialog
  path = open_image_dialog()
  if path:
      grid_arr = image_to_grid(path, cols=100, rows=65)
"""

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


def image_to_gray(
    path:     str,
    cols:     int,
    rows:     int,
    contrast: float = 1.5,
    sharpen:  float = 1.3,
) -> np.ndarray:
    """
    Load an image and return a float32 array shaped (rows, cols) with
    values in [0.0, 1.0] where 0 = black, 1 = white.

    Used by the easter egg renderer to colour each grid cell by its
    original pixel brightness rather than a flat alive/dead binary colour.
    """
    img = Image.open(path)
    if img.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        bg.paste(img, mask=img.split()[-1] if img.mode.endswith("A") else None)
        img = bg
    img = img.convert("RGB")

    # Same centre-weighted square crop as image_to_grid
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top  = max(0, min((h - side) // 2 - h // 10, h - side))
    img  = img.crop((left, top, left + side, top + side))

    img = img.resize((cols, rows), Image.LANCZOS)
    img = img.convert("L")
    img = ImageEnhance.Contrast(img).enhance(contrast)
    img = ImageEnhance.Sharpness(img).enhance(sharpen)

    return np.array(img, dtype=np.float32) / 255.0


def image_to_grid(
    path:     str,
    cols:     int,
    rows:     int,
    invert:   bool  = True,
    contrast: float = 1.6,
    sharpen:  float = 1.4,
) -> np.ndarray:
    """
    Load an image and convert it to a binary (uint8) numpy array
    sized (rows, cols), suitable for use as a CA grid state.

    Parameters
    ----------
    path     : File path to any Pillow-supported image format.
    cols     : Target grid width  (number of columns).
    rows     : Target grid height (number of rows).
    invert   : If True, dark pixels → alive (1). Usually correct for faces.
    contrast : Contrast enhancement factor before dithering (>1 = more contrast).
    sharpen  : Sharpness enhancement factor (>1 = crisper edges on cells).

    Returns
    -------
    np.ndarray of shape (rows, cols) with values in {0, 1}.
    """
    img = Image.open(path)

    # Flatten alpha channel if present
    if img.mode in ("RGBA", "LA", "P"):
        background = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        background.paste(img, mask=img.split()[-1] if img.mode.endswith("A") else None)
        img = background

    img = img.convert("RGB")

    # Centre-weighted square crop — keeps the subject centred
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top  = max(0, (h - side) // 2 - h // 10)   # shift crop slightly up for faces
    top  = min(top, h - side)
    img  = img.crop((left, top, left + side, top + side))

    # Resize to grid dimensions
    img = img.resize((cols, rows), Image.LANCZOS)

    # Greyscale + enhance before dithering for better cell-level detail
    img = img.convert("L")
    img = ImageEnhance.Contrast(img).enhance(contrast)
    img = ImageEnhance.Sharpness(img).enhance(sharpen)

    # Floyd-Steinberg dither → 1-bit
    # In mode "1": 0 = black pixel, 255 = white pixel
    img_1bit = img.convert("1", dither=Image.Dither.FLOYDSTEINBERG)

    arr = np.array(img_1bit, dtype=bool)   # True = white

    if invert:
        # Dark (face) pixels → alive (1), light (background) → dead (0)
        return (~arr).astype(np.uint8)
    else:
        return arr.astype(np.uint8)


def open_image_dialog() -> str | None:
    """
    Open a native OS file-picker dialog (via tkinter) and return the
    selected file path, or None if the user cancelled.

    Tkinter root is created hidden and destroyed immediately after so it
    does not interfere with the pygame event loop.
    """
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)   # appear above pygame window

        path = filedialog.askopenfilename(
            title="Select a portrait image",
            filetypes=[
                ("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff *.webp"),
                ("All files",   "*.*"),
            ],
        )
        root.destroy()
        return path or None
    except Exception:
        return None


def preview_dither_levels(
    path: str,
    cols: int,
    rows: int,
) -> dict[str, np.ndarray]:
    """
    Return three dither variants (low / mid / high contrast) so the caller
    can let the user pick the best-looking one.  Useful for debugging.
    """
    return {
        "low":  image_to_grid(path, cols, rows, contrast=1.2, sharpen=1.0),
        "mid":  image_to_grid(path, cols, rows, contrast=1.6, sharpen=1.4),
        "high": image_to_grid(path, cols, rows, contrast=2.2, sharpen=2.0),
    }
