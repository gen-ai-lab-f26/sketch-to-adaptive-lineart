"""Sketch to Adaptive Lineart: web app (Gradio).

Flow: upload a sketch -> the AI (FLUX 3 Klein + the artist's own LoRA) draws
2 versions -> code cleans them and checks them against the sketch -> the artist
picks one and approves -> download a layered .psd that opens in Clip Studio.

Secrets come from environment variables (Hugging Face Space secrets or .env):
FAL_KEY, LORA_URL, APP_PASSWORD. MOCK=1 runs without calling fal (for testing).
"""
import os
import time
import tempfile

import gradio as gr
from PIL import Image

import pipeline as pl

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MODEL = "blackforestlabs/flux-3/klein/base/edit-image/lora"   # best quality (artist's scores)
FAST_MODEL = "blackforestlabs/flux-3/klein/edit-image/lora"   # backup: filters differently, cheaper
PRICE = {MODEL: 0.035, FAST_MODEL: 0.012}  # USD per megapixel of output (fal's listed prices)
BASE_ROUNDS = 2          # tries on the main model before switching to the backup model
PROMPT = ("Turn this rough sketch into clean lineart in GRZ style. Ink only the final contour "
          "lines; ignore construction, guide and messy sketch lines; draw one clean line where "
          "the sketch has several; connect lines cleanly at intersections.")
NEGATIVE = ("sketch lines, construction lines, guide lines, doubled lines, messy strokes, "
            "broken lines, shading, gray, color")
MOCK = os.getenv("MOCK") == "1"
SAFETY_LOCKED = False    # becomes True if fal refuses to let this account turn off its filter


def call_model(endpoint: str, img: Image.Image, n: int, strength: float):
    """One request to fal. Returns (list of PIL images that passed, number blocked)."""
    global SAFETY_LOCKED
    if MOCK:
        if os.getenv("MOCK_BLOCK") == "all" or (os.getenv("MOCK_BLOCK") == "base" and endpoint == MODEL):
            return [], n
        mock = Image.open(os.getenv("MOCK_RESULT")).convert("RGB")
        return [mock] * n, 0
    import fal_client
    import requests
    from io import BytesIO
    url = fal_client.upload_image(img, format="png")
    args = {
        "prompt": PROMPT,
        "negative_prompt": NEGATIVE,
        "image_urls": [url],
        "loras": [{"path": os.environ["LORA_URL"], "scale": strength}],
        "num_images": n,
        "output_format": "png",
    }
    if not SAFETY_LOCKED:
        # Line art of clothed characters is often a false alarm. Ask fal to skip the filter;
        # if this account isn't allowed to, fal refuses and we fall back to its default.
        try:
            res = fal_client.subscribe(endpoint, arguments={**args, "enable_safety_checker": False})
        except Exception as e:
            print("Safety filter can't be turned off for this account:", e)
            SAFETY_LOCKED = True
            res = fal_client.subscribe(endpoint, arguments=args)
    else:
        res = fal_client.subscribe(endpoint, arguments=args)
    flags = res.get("has_nsfw_concepts") or [False] * len(res["images"])
    good, blocked = [], 0
    for item, flagged in zip(res["images"], flags):
        if flagged:
            blocked += 1
            continue
        good.append(Image.open(BytesIO(requests.get(item["url"], timeout=60).content)).convert("RGB"))
    return good, blocked


def nothing_to_show(message: str):
    """Clear the results area and show a friendly message (instead of red error boxes)."""
    return ([], message, message, gr.update(choices=[], value=None, interactive=False),
            gr.update(value=False, interactive=False), gr.update(interactive=False), None, None)


def generate(sketch, n_versions, strength, detail="Standard", progress=gr.Progress()):
    if sketch is None:
        return nothing_to_show("⬆️ Upload a sketch first (PNG or JPG exported from your drawing app).")
    t0 = time.time()
    prep = pl.prepare_sketch(sketch, pl.HIGH_MAX_SIDE if detail == "High detail" else pl.MAX_SIDE)
    if prep.model_input is None:
        return nothing_to_show("⚠️ This image looks blank: there are no strokes to ink. Nothing was sent "
                               "to the AI and nothing was charged. Try another file.")
    if prep.ink_fraction > 0.35:
        return nothing_to_show("⚠️ This doesn't look like a sketch on a light background (too much of the "
                               "image is dark: a photo or a filled painting?). Nothing was sent to the AI. "
                               "Upload a sketch with lines on white.")

    n = int(n_versions)
    results, blocked, cost = [], 0, 0.0
    plan = [MODEL] * BASE_ROUNDS + [FAST_MODEL]
    for i, endpoint in enumerate(plan, 1):
        backup = endpoint == FAST_MODEL
        progress((i - 1) / len(plan), desc=("Trying the backup model..." if backup
                                            else f"Drawing your lineart (try {i} of {BASE_ROUNDS})..."))
        want = n - len(results)
        try:
            good, b = call_model(endpoint, prep.model_input, want, strength)
        except Exception as e:
            print("Model call failed:", e)
            return nothing_to_show("⚠️ The AI service didn't accept this request" + (
                " at High detail. Open Options, switch Detail to Standard and try again." if detail == "High detail"
                else ". Please try again in a minute."))
        mp = max(1.0, prep.model_input.width * prep.model_input.height / 1_000_000)
        cost += want * PRICE[endpoint] * mp
        results += [(img, backup) for img in good]
        blocked += b
        if len(results) >= n:
            break
    seconds = time.time() - t0
    if not results:
        return nothing_to_show(
            f"⚠️ fal's automatic safety filter blocked all {blocked} results for this sketch. This is a known "
            "false alarm on line art of people, not a problem with your drawing. Nothing was saved "
            f"(cost of the attempts: about ${cost:.2f}). You can click Generate again, or crop the sketch "
            "differently and retry.")

    candidates, gallery, notes = [], [], []
    for i, (ai, backup) in enumerate(results, 1):
        progress(0.95, desc="Checking the lineart against your sketch...")
        label = f"Version {i}" + (" (backup model)" if backup else "")
        layer = pl.lineart_layer(ai, prep)
        check = pl.faithfulness_check(ai, prep)
        candidates.append(layer)
        preview = Image.new("RGBA", layer.size, (255, 255, 255, 255))
        preview.alpha_composite(layer)
        gallery += [(preview.convert("RGB"), label), (check.overlay, f"{label}: did it follow your sketch?")]
        notes.append(f"**{label}:** {'⚠️ ' if check.flag else '✅ '}{check.message}")
    if any(b for _, b in results):
        notes.append("*The backup model is faster and cheaper but scored lower in testing; review it closely.*")

    status = (f"Done in {seconds:.0f} s · {len(results)} version(s) · {blocked} blocked by the safety filter "
              f"and retried automatically · estimated cost ${cost:.3f}")
    choices = [f"Version {i}" for i in range(1, len(results) + 1)]
    return (gallery, "\n\n".join(notes), status,
            gr.update(choices=choices, value=None, interactive=True),
            gr.update(value=False, interactive=True), gr.update(interactive=False),
            {"candidates": candidates, "original": sketch}, None)


def allow_export(choice, approved):
    return gr.update(interactive=bool(choice) and bool(approved))


def export(choice, approved, state):
    if not state or not choice or not approved:
        raise gr.Error("Pick a version and tick the approval box first.")
    idx = int(choice.split()[1]) - 1
    out_dir = tempfile.mkdtemp()
    psd_path = pl.build_psd(state["original"], state["candidates"][idx], os.path.join(out_dir, "lineart.psd"))
    png_path = os.path.join(out_dir, "lineart_transparent.png")
    state["candidates"][idx].save(png_path)
    return [psd_path, png_path]


with gr.Blocks(title="Sketch to Adaptive Lineart") as demo:
    gr.Markdown(
        "# Sketch to Adaptive Lineart\n"
        "Upload a sketch and get lineart in **your own line style**, as a layered file ready to paint.\n\n"
        "**Steps:** 1) Upload your sketch → 2) **Generate lineart** → 3) Compare the versions and the check "
        "→ 4) Pick one and approve → 5) Download the .psd and open it in Clip Studio, Photoshop or Krita.\n\n"
        "*Tip: if your construction lines are on their own layer, hide it before exporting your sketch.*")
    with gr.Row():
        with gr.Column(scale=1):
            sketch = gr.Image(label="1. Your sketch (PNG or JPG)", type="pil", image_mode="RGBA")
            with gr.Accordion("Options", open=False):
                n_versions = gr.Slider(1, 3, value=2, step=1, label="Versions to compare")
                strength = gr.Slider(0.5, 1.5, value=1.0, step=0.1, label="Style strength (1.0 recommended)")
                detail = gr.Radio(["Standard", "High detail"], value="Standard", label="Detail",
                                  info="High detail keeps lines clean on big or busy sketches; Standard is cheaper.")
            go = gr.Button("2. Generate lineart", variant="primary")
            status = gr.Markdown()
        with gr.Column(scale=2):
            gallery = gr.Gallery(label="3. Your lineart versions, each next to its check", columns=2,
                                 height="auto", object_fit="contain")
            gr.Markdown(
                "**How to read each check image (right):** it lays the new lineart over your sketch so you can see "
                "whether the AI followed it.  \n"
                "⬛ **Black** = the new lineart  ·  🟥 **Red** = lines the AI *added* that aren't in your sketch "
                "(look at these first)  ·  🟦 **Blue** = sketch lines it *left out*, usually guide lines "
                "(make sure nothing you need is missing)")
            notes = gr.Markdown()
            choice = gr.Radio([], label="4. Pick the version you want", interactive=False)
            approved = gr.Checkbox(label="I reviewed this version and approve it for export", interactive=False)
            export_btn = gr.Button("5. Download layered .psd", interactive=False)
            files = gr.File(label="Your files", file_count="multiple")
    state = gr.State()

    go.click(generate, [sketch, n_versions, strength, detail],
             [gallery, notes, status, choice, approved, export_btn, state, files])
    choice.change(allow_export, [choice, approved], export_btn)
    approved.change(allow_export, [choice, approved], export_btn)
    export_btn.click(export, [choice, approved, state], files)

if __name__ == "__main__":
    password = os.getenv("APP_PASSWORD")
    demo.launch(auth=("artist", password) if password else None)
