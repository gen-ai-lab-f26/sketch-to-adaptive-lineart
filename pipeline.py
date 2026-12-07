"""Image steps for Sketch to Adaptive Lineart.

Everything here is plain code (no AI): it prepares the sketch the same way the
training data was prepared, cleans the AI's lineart, checks it against the
sketch, and builds the layered .psd file.
"""
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer

MAX_SIDE = 1024        # standard: the size the style model was trained at
HIGH_MAX_SIDE = 2048   # high detail: big or busy sketches lose less detail (costs more per image)


# ---------- 1. Prepare the sketch (same steps as the training data) ----------

def flatten_to_gray(img: Image.Image) -> np.ndarray:
    """Any image -> grayscale array on white (transparent areas become white)."""
    rgba = img.convert("RGBA")
    paper = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    paper.alpha_composite(rgba)
    return np.asarray(paper.convert("L")).astype(np.float32)


def even_out_sketch(g: np.ndarray) -> np.ndarray:
    """Darkest strokes -> ~30 gray, paper stays white (matches training)."""
    ink = g < 245
    if ink.sum() < 50:
        return g
    lo, hi = np.percentile(g[ink], 2), 250.0
    out = (g - lo) / max(hi - lo, 1) * (255 - 30) + 30
    out[g >= hi] = 255
    return np.clip(out, 0, 255)


@dataclass
class Prepared:
    model_input: Image.Image   # what we send to the AI (<= 1024 px)
    sketch_gray: np.ndarray    # evened-out sketch at model size, for checks
    canvas_size: tuple         # (w, h) of the artist's original canvas
    box: tuple                 # (x0, y0, x1, y1) drawing area on the canvas
    ink_fraction: float        # how much of the canvas has strokes


def prepare_sketch(img: Image.Image, max_side: int = MAX_SIDE) -> Prepared:
    g = even_out_sketch(flatten_to_gray(img))
    H, W = g.shape
    ink = g < 235
    ink_fraction = float(ink.mean())
    if ink.sum() < 50:  # blank page: nothing to ink
        return Prepared(None, None, (W, H), (0, 0, W, H), ink_fraction)
    ys, xs = np.where(ink)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    pad = int(0.03 * max(y1 - y0, x1 - x0))
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(W, x1 + pad + 1), min(H, y1 + pad + 1)
    crop = Image.fromarray(g[y0:y1, x0:x1].astype(np.uint8), "L")
    s = max_side / max(crop.size)
    if s < 1:
        crop = crop.resize((round(crop.width * s), round(crop.height * s)), Image.LANCZOS)
    return Prepared(crop.convert("RGB"), np.asarray(crop).astype(np.float32),
                    (W, H), (int(x0), int(y0), int(x1), int(y1)), ink_fraction)


# ---------- 2. Clean the AI's lineart ----------

def ink_alpha(gray: np.ndarray) -> np.ndarray:
    """Black-on-white lineart -> ink opacity 0..1 (keeps soft, tapered edges)."""
    ink = gray < 235
    core = np.percentile(gray[ink], 10) if ink.sum() > 50 else 0
    a = (250 - gray) / max(250 - core, 1)
    return np.clip(a, 0, 1)


def remove_specks(alpha: np.ndarray, min_pixels: int = 12) -> np.ndarray:
    """Delete only tiny ISOLATED dots. Thin lines are kept whole: pieces are grouped
    using even their faintest edges (8-connected), so a thin line never breaks into
    small 'specks' that get erased (that left gaps on crowded, small-scale drawings)."""
    labels, n = ndi.label(alpha > 0.05, structure=np.ones((3, 3)))
    if n == 0:
        return alpha
    sizes = ndi.sum(alpha > 0.05, labels, index=np.arange(1, n + 1))
    small_ids = np.where(sizes < min_pixels)[0] + 1
    out = alpha.copy()
    out[np.isin(labels, small_ids)] = 0
    return out


def lineart_layer(ai_img: Image.Image, prep: Prepared) -> Image.Image:
    """AI result -> transparent black-ink layer at the artist's full canvas size."""
    x0, y0, x1, y1 = prep.box
    g = flatten_to_gray(ai_img.resize(prep.model_input.size, Image.LANCZOS))
    alpha = remove_specks(ink_alpha(g))
    a_img = Image.fromarray((alpha * 255).astype(np.uint8), "L").resize((x1 - x0, y1 - y0), Image.LANCZOS)
    # firm up edges that got soft when scaling up
    a = np.asarray(a_img).astype(np.float32) / 255
    a = np.clip((a - 0.08) / 0.84, 0, 1)
    layer = Image.new("RGBA", prep.canvas_size, (0, 0, 0, 0))
    ink = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 255))
    ink.putalpha(Image.fromarray((a * 255).astype(np.uint8), "L"))
    layer.paste(ink, (x0, y0))
    return layer


# ---------- 3. Faithfulness check (code, not AI) ----------

@dataclass
class Check:
    overlay: Image.Image
    added_pct: float      # AI lines far from any sketch stroke (possibly invented)
    skipped_pct: float    # sketch strokes the AI didn't ink (often construction lines)
    flag: bool
    message: str


def faithfulness_check(ai_img: Image.Image, prep: Prepared, tol_px: int = 8) -> Check:
    size = prep.model_input.size
    tol_px = max(tol_px, round(tol_px * max(size) / 1024))  # same tolerance at any resolution
    ai = flatten_to_gray(ai_img.resize(size, Image.LANCZOS)) < 200   # thin, light AI lines count too
    sk = prep.sketch_gray < 235   # count light pencil strokes too (they are part of the sketch)
    far_from_sketch = ndi.distance_transform_edt(~sk) > tol_px
    far_from_ai = ndi.distance_transform_edt(~ai) > tol_px
    added = ai & far_from_sketch
    skipped = sk & far_from_ai
    added_pct = 100 * added.sum() / max(ai.sum(), 1)
    skipped_pct = 100 * skipped.sum() / max(sk.sum(), 1)

    rgb = np.full((size[1], size[0], 3), 255, np.uint8)
    rgb[sk] = (215, 215, 215)                       # sketch: light gray
    rgb[skipped] = (120, 170, 255)                  # not inked: blue
    rgb[ai] = (30, 30, 30)                          # AI lineart: black
    rgb[ndi.binary_dilation(added, iterations=2)] = (230, 40, 40)  # invented: red
    flag = added_pct > 3.0
    if flag:
        msg = (f"Check the RED areas: {added_pct:.1f}% of the AI's lines are not on your sketch "
               "(it may have invented something).")
    else:
        msg = f"Looks faithful: only {added_pct:.1f}% of the AI's lines are off your sketch."
    msg += f" BLUE = sketch lines it did not ink ({skipped_pct:.0f}%), usually construction lines; check none were needed."
    return Check(Image.fromarray(rgb), added_pct, skipped_pct, flag, msg)


# ---------- 4. Layered .psd export ----------

def build_psd(original: Image.Image, lineart: Image.Image, path: str) -> str:
    W, H = lineart.size
    psd = PSDImage.new("RGBA", (W, H))
    paper = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    sketch = original.convert("RGBA").resize((W, H))
    color = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layers = [("Paper", paper, 255), ("Sketch (reference)", sketch, 77),
              ("Color (paint here)", color, 255), ("Lineart (AI)", lineart, 255)]
    for name, img, opacity in layers:
        layer = PixelLayer.frompil(img, psd, name)
        layer.opacity = opacity
        psd.append(layer)
    psd.save(path)
    return path
