"""Turn an artist's sketch/lineart pairs into a training file for their own style model.

Usage:
    python prepare_training.py PAIRS_FOLDER [OUTPUT.zip] [--trigger "Turn this rough sketch into clean lineart in GRZ style"]

PAIRS_FOLDER holds PNG (or JPG) pairs exported from the SAME canvas at 100% size:
    01_sketch.png + 01_lineart.png, 02_sketch.png + 02_lineart.png, ...
Each pair can have a different canvas size. Don't crop or resize anything by hand.

What it does, for every pair (exactly the same steps for the sketch and its lineart,
so they stay aligned):
  1. Puts transparent areas on white and works in grayscale.
  2. Evens out the sketch's contrast (faint pencil becomes readable) and makes the
     lineart's ink black (any ink color works; you can recolor it later).
  3. Crops both images to the drawing, with a small margin.
  4. Scales down to the model's size (1024 px on the longest side; never enlarges).
  5. Adds zoomed-in sections of each pair, so the model sees line details up close.
  6. Names the files the way fal's Edit LoRA trainer expects
     (0001_start.png = sketch, 0001_end.png = lineart, 0001.txt = instruction).

Then upload the zip to fal.ai's FLUX 3 Klein "Edit LoRA Trainer" (see README).
Keep 3 pairs OUT of this folder so you can test the model on drawings it never saw.
"""
import argparse
import glob
import os
import shutil
import tempfile
import zipfile

import numpy as np
from PIL import Image

MAX_SIDE = 1024
DEFAULT_TRIGGER = "Turn this rough sketch into clean lineart in GRZ style"


def load_gray(path):
    im = Image.open(path).convert("RGBA")
    paper = Image.new("RGBA", im.size, (255, 255, 255, 255))
    paper.alpha_composite(im)
    return np.asarray(paper.convert("L")).astype(np.float32)


def even_out_sketch(g):
    ink = g < 245
    if ink.sum() < 50:
        return g
    lo, hi = np.percentile(g[ink], 2), 250.0
    out = (g - lo) / max(hi - lo, 1) * (255 - 30) + 30
    out[g >= hi] = 255
    return np.clip(out, 0, 255)


def black_ink(g):
    ink = g < 235
    if ink.sum() < 50:
        return g
    core = np.percentile(g[ink], 10)
    out = (g - core) / max(250 - core, 1) * 255
    out[g >= 250] = 255
    return np.clip(out, 0, 255)


def crop_to_drawing(s, l, margin=0.03):
    H, W = s.shape
    ys, xs = np.where((s < 235) | (l < 235))
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    p = int(margin * max(y1 - y0, x1 - x0))
    y0, y1 = max(0, y0 - p), min(H, y1 + p + 1)
    x0, x1 = max(0, x0 - p), min(W, x1 + p + 1)
    return s[y0:y1, x0:x1], l[y0:y1, x0:x1]


def zoom_sections(s, l):
    """Up to 4 overlapping close-ups per pair (skipped for small drawings or empty areas)."""
    H, W = s.shape
    T = int(min(H, W) / 1.6)
    if T < 600:
        return []
    out = []
    for ty in np.linspace(0, H - T, 2 if H > T else 1).astype(int):
        for tx in np.linspace(0, W - T, 2 if W > T else 1).astype(int):
            ls = l[ty:ty + T, tx:tx + T]
            if (ls < 128).mean() >= 0.004:
                out.append((s[ty:ty + T, tx:tx + T], ls))
    return out


def to_image(a):
    im = Image.fromarray(a.astype(np.uint8), "L").convert("RGB")
    scale = MAX_SIDE / max(im.size)
    if scale < 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pairs_folder")
    ap.add_argument("output", nargs="?", default="training_pairs.zip")
    ap.add_argument("--trigger", default=DEFAULT_TRIGGER,
                    help="instruction saved with every pair; use the same words in the app's prompt")
    args = ap.parse_args()

    sketches = sorted(glob.glob(os.path.join(args.pairs_folder, "*_sketch.*")))
    if not sketches:
        raise SystemExit("No *_sketch.png files found. Name pairs like 01_sketch.png + 01_lineart.png.")

    staging = tempfile.mkdtemp()
    n, pairs_used = 0, 0
    for sk in sketches:
        stem, ext = sk.rsplit("_sketch", 1)
        matches = glob.glob(stem + "_lineart.*")
        if not matches:
            print(f"Skipped {os.path.basename(sk)}: no matching _lineart file.")
            continue
        s, l = even_out_sketch(load_gray(sk)), black_ink(load_gray(matches[0]))
        if s.shape != l.shape:
            print(f"Skipped {os.path.basename(sk)}: sketch and lineart have different sizes "
                  f"({s.shape[1]}x{s.shape[0]} vs {l.shape[1]}x{l.shape[0]}). Export both from the same canvas at 100%.")
            continue
        s, l = crop_to_drawing(s, l)
        pairs_used += 1
        for ss, ll in [(s, l)] + zoom_sections(s, l):
            n += 1
            root = f"{n:04d}"
            to_image(ss).save(os.path.join(staging, root + "_start.png"))
            to_image(ll).save(os.path.join(staging, root + "_end.png"))
            with open(os.path.join(staging, root + ".txt"), "w") as f:
                f.write(args.trigger)

    if pairs_used == 0:
        raise SystemExit("No usable pairs found.")
    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(staging)):
            z.write(os.path.join(staging, f), f)
    shutil.rmtree(staging)
    print(f"Done: {pairs_used} pairs -> {n} training examples -> {args.output}")
    if pairs_used < 10:
        print("Tip: 10-15 pairs with consistent lineart give the best results.")


if __name__ == "__main__":
    main()
