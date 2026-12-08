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
# Class demo notes (cost figures). True = shown for the Dec 8 class demo.
# For the final version for real users, change True to False: the notes disappear.
DEMO_NOTES = True


def demo_note(text: str) -> str:
    """A clearly labeled note for the class demo; empty when DEMO_NOTES is False."""
    if not DEMO_NOTES:
        return ""
    return f'\n\n<div class="sk-demo"><b>Class demo note</b> (hidden for real users): {text}</div>'
SAFETY_LOCKED = False    # becomes True if fal refuses to let this account turn off its filter


def call_model(endpoint: str, img: Image.Image, n: int, strength: float):
    """One request to fal. Returns (list of PIL images that passed, number blocked)."""
    global SAFETY_LOCKED
    if MOCK:
        if os.getenv("MOCK_BLOCK") == "all" or (os.getenv("MOCK_BLOCK") == "base" and endpoint == MODEL):
            return [], n
        time.sleep(float(os.getenv("MOCK_DELAY", "0")))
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
            gr.update(value=False, interactive=False), gr.update(interactive=False), None, None,
            gr.update(visible=False), gr.update(choices=[], value=None), gr.update(choices=[], value=None),
            None)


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
        if backup:
            msg = "✏️ Switching to the backup model for one last try…"
        elif i == 1:
            msg = "✏️ Inking your lines… this usually takes 15 to 40 seconds"
        else:
            msg = "✏️ The safety filter blocked a version, so I'm redrawing it…"
        progress(0.01, desc=msg)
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
            "false alarm on line art of people, not a problem with your drawing. Nothing was saved. "
            "You can click Generate again, or crop the sketch differently and retry."
            + demo_note(f"cost of the blocked attempts: about ${cost:.2f}."))

    candidates, gallery, notes, numbers = [], [], [], []
    paper = Image.new("RGBA", sketch.size, (255, 255, 255, 255))
    paper.alpha_composite(sketch.convert("RGBA"))
    compare = {"Your sketch": paper.convert("RGB")}
    for i, (ai, backup) in enumerate(results, 1):
        progress(0.95, desc="🔍 Checking the new lines against your sketch…")
        label = f"Version {i}" + (" (backup model)" if backup else "")
        layer = pl.lineart_layer(ai, prep)
        check = pl.faithfulness_check(ai, prep)
        candidates.append(layer)
        preview = Image.new("RGBA", layer.size, (255, 255, 255, 255))
        preview.alpha_composite(layer)
        gallery += [(preview.convert("RGB"), label), (check.overlay, f"{label}: did it follow your sketch?")]
        compare[f"Version {i}"] = preview.convert("RGB")
        if check.flag:
            notes.append(f"**{label}:** ⚠️ Look at the 🟥 red areas first: the AI may have added something "
                         "that isn't in your sketch.")
        else:
            notes.append(f"**{label}:** ✅ Follows your sketch closely.")
        numbers.append(f"{label}: {check.added_pct:.1f}% of the new lines are not in the sketch (🟥), "
                       f"{check.skipped_pct:.0f}% of the sketch lines were left out (🟦)")
    if numbers and DEMO_NOTES:
        notes[-1] += demo_note("the check's numbers (hidden for users so they don't sway the choice). "
                               + "; ".join(numbers) + ". A version is flagged ⚠️ above 3% added lines.")
    if any(b for _, b in results):
        notes.append("*The backup model scored lower in testing; review it closely.*"
                     + demo_note("the backup model costs $0.012 per megapixel vs $0.035 for the main one."))

    status = (f"Done in {seconds:.0f} s · {len(results)} version(s) · {blocked} blocked by the safety filter "
              "and retried automatically" + demo_note(f"estimated cost of this run: ${cost:.3f}."))
    choices = [f"Version {i}" for i in range(1, len(results) + 1)]
    return (gallery, "\n\n".join(notes), status,
            gr.update(choices=choices, value=None, interactive=True),
            gr.update(value=False, interactive=True), gr.update(interactive=False),
            {"candidates": candidates, "original": sketch, "compare": compare}, None,
            gr.update(visible=True), gr.update(choices=list(compare), value="Your sketch"),
            gr.update(choices=list(compare), value="Version 1"),
            (compare["Your sketch"], compare["Version 1"]))


def update_compare(left, right, state):
    if not state or left not in state.get("compare", {}) or right not in state["compare"]:
        return None
    return (state["compare"][left], state["compare"][right])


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


# ---------- Look and feel: "clean sketchbook" (colors, fonts, spacing only) ----------
INK, PAPER, CARD, MUTED, OCHRE = "#231F1C", "#F4EEE2", "#FFFCF6", "#6B6158", "#C98A2B"
THEME = gr.themes.Base(
    font=[gr.themes.GoogleFont("DM Sans"), "ui-sans-serif", "system-ui", "sans-serif"],
    radius_size=gr.themes.sizes.radius_lg,
).set(
    body_background_fill=PAPER, body_text_color=INK, body_text_color_subdued=MUTED,
    background_fill_primary=CARD, background_fill_secondary="#F8F3EA",
    block_background_fill=CARD, block_border_color="#D9CFBF", block_border_width="1px",
    block_shadow="none", block_radius="14px",
    block_label_background_fill="#F6E7C8", block_label_text_color=INK,
    block_label_border_color="#E8D4AA", block_title_text_color=INK, block_title_text_weight="600",
    border_color_primary="#D9CFBF", border_color_accent=OCHRE,
    input_background_fill="#FFFFFF", input_border_color="#D9CFBF",
    input_border_color_focus=OCHRE,
    button_primary_background_fill=INK, button_primary_background_fill_hover="#3A332D",
    button_primary_text_color=PAPER, button_primary_border_color=INK,
    button_secondary_background_fill=CARD, button_secondary_background_fill_hover="#F6E7C8",
    button_secondary_text_color=INK, button_secondary_border_color=INK,
    slider_color=OCHRE, checkbox_background_color_selected=OCHRE,
    checkbox_border_color_selected=OCHRE, color_accent=OCHRE, color_accent_soft="#F6E7C8",
    link_text_color=OCHRE,
)
for _name in list(vars(THEME)):          # same look even if the viewer's computer is in dark mode
    if _name.endswith("_dark") and hasattr(THEME, _name[:-5]):
        setattr(THEME, _name, getattr(THEME, _name[:-5]))

HEAD = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700'
        '&family=Caveat:wght@600&display=swap" rel="stylesheet">')

CSS = """
body, .gradio-container { background-color: #F4EEE2 !important;
  background-image: radial-gradient(#D8CDBA 1px, transparent 1px) !important;
  background-size: 22px 22px !important; }
.gradio-container { max-width: 1180px !important; margin: 0 auto !important; }
footer { display: none !important; }
.sk-hero { padding: 26px 6px 8px; }
.sk-kicker { font-family: 'Caveat', cursive; font-size: 1.45rem; color: #C98A2B; margin-bottom: 2px; }
.sk-hero h1 { font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 2.6rem;
  line-height: 1.1; margin: 0 0 10px; color: #231F1C; letter-spacing: -0.01em; }
.sk-hl { background: linear-gradient(transparent 58%, #F3D27A 58%, #F3D27A 88%, transparent 88%);
  padding: 0 4px; }
.sk-sub { font-size: 1.08rem; color: #4A423B; margin: 0 0 18px; max-width: 720px; }
.sk-steps { display: flex; flex-wrap: wrap; gap: 10px; list-style: none; padding: 0; margin: 0 0 12px; }
.sk-steps li { display: flex; align-items: center; gap: 8px; background: #FFFCF6;
  border: 1.5px solid #231F1C; border-radius: 999px; padding: 6px 14px 6px 6px;
  font-size: 0.93rem; box-shadow: 2px 2px 0 rgba(35,31,28,.15); }
.sk-steps li span.sk-n { display: inline-flex; align-items: center; justify-content: center;
  width: 26px; height: 26px; border-radius: 50%; background: #231F1C; color: #F4EEE2;
  font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 0.9rem;
  color: #F4EEE2 !important; line-height: 1; }
.sk-tip { font-family: 'Caveat', cursive; font-size: 1.3rem; color: #6B6158; margin: 4px 0 0; }
.sk-card { background: #FFFCF6 !important; border: 1.5px solid #231F1C !important;
  border-radius: 18px !important; padding: 18px !important;
  box-shadow: 5px 5px 0 rgba(35,31,28,.12) !important; }
.sk-legend { background: #FBF6EC; border: 1px dashed #BFAF96; border-radius: 12px;
  padding: 12px 14px; font-size: 0.93rem; color: #3A332D; }
.sk-keys { display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }
.sk-keys > span { display: flex; align-items: flex-start; gap: 8px; }
.sk-sw { flex: none; width: 16px; height: 16px; border-radius: 4px; margin-top: 2px;
  border: 1px solid rgba(0,0,0,.15); }
.sk-footer { text-align: center; font-family: 'Caveat', cursive; font-size: 1.3rem;
  color: #6B6158; padding: 14px 0 26px; }
.sk-txt { display: block; }
#sk-results .icon-button-wrapper, #sk-slider .icon-button-wrapper { background: #231F1C !important;
  border: none !important; border-radius: 10px !important; padding: 3px !important; gap: 4px !important;
  box-shadow: 2px 2px 0 rgba(35,31,28,.2) !important; }
#sk-results .icon-button-wrapper button, #sk-slider .icon-button-wrapper button {
  --bg-color: transparent !important; --border-color: transparent !important;
  background: transparent !important; color: #F4EEE2 !important; width: 40px !important; height: 40px !important;
  display: flex !important; align-items: center !important; justify-content: center !important; }
#sk-results .icon-button-wrapper button > div, #sk-slider .icon-button-wrapper button > div {
  width: 22px !important; height: 22px !important; color: #F4EEE2 !important; }
#sk-results .icon-button-wrapper button:hover, #sk-slider .icon-button-wrapper button:hover {
  background: #C98A2B !important; }
.sk-hint { font-size: 0.88rem; color: #6B6158; margin: 2px 2px 0; }
#sk-viewer { background: #FBF6EC !important; border: 1.5px solid #231F1C !important; border-radius: 14px !important;
  padding: 14px !important; gap: 8px !important; }
#sk-tabs button[role="tab"] { font-weight: 600 !important; font-size: 0.95rem !important; color: #6B6158 !important;
  border-radius: 999px !important; padding: 6px 16px !important; border: 1.5px solid transparent !important; }
#sk-tabs button[role="tab"][aria-selected="true"] { background: #231F1C !important; color: #F4EEE2 !important;
  border-color: #231F1C !important; }
#sk-tabs button[role="tab"]:not([aria-selected="true"]):hover { border-color: #231F1C !important; color: #231F1C !important; }
#sk-tabs [role="tablist"] { gap: 6px !important; border-bottom: none !important; margin-bottom: 6px; }
#sk-tabs button[role="tab"]::after { display: none !important; }
.sk-box-title { font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 1.15rem; color: #231F1C; }
#sk-export { background: #F3D27A !important; color: #231F1C !important; border: 1.5px solid #231F1C !important;
  box-shadow: 3px 3px 0 rgba(35,31,28,.18) !important; }
#sk-export:hover { background: #EBC35C !important; }
#sk-export:disabled { background: #F1EADD !important; color: #A89C8E !important; border: 1.5px dashed #C9BCA8 !important;
  box-shadow: none !important; }
.sk-demo { margin-top: 8px; padding: 8px 12px; border: 1.5px dashed #C98A2B; border-radius: 10px;
  background: #FFF6E3; color: #6B4A12; font-size: 0.88rem; }
/* loading screen on the results box: a sketchbook message + a pencil line that keeps drawing */
#sk-results .progress-level-inner { font-size: 0 !important; text-align: center; }
#sk-results .progress-level-inner::before { content: "✏️ Inking your lines…"; display: block;
  font-family: 'Caveat', cursive; font-size: 2rem; font-weight: 600; color: #231F1C; }
#sk-results .progress-level-inner::after { content: "This usually takes 15 to 40 seconds. Your versions will appear here.";
  display: block; font-family: 'DM Sans', ui-sans-serif, sans-serif; font-size: 0.95rem;
  color: #6B6158; margin-top: 4px; }
#sk-results .progress-bar-wrap { width: 220px !important; height: 4px !important; border: none !important;
  border-radius: 2px !important; overflow: hidden; background: #EFE4CF !important; margin-top: 10px; }
#sk-results .progress-bar { width: 100% !important; background: #231F1C !important; transition: none !important;
  transform-origin: left center; animation: sk-draw 1.8s ease-in-out infinite; }
@keyframes sk-draw { 0% { transform: scaleX(0); opacity: 1; } 65% { transform: scaleX(1); opacity: 1; }
  100% { transform: scaleX(1); opacity: 0; } }
#sk-results .eta-bar { display: none !important; }
#sk-results .meta-text, #sk-results .meta-text-center { font-family: 'DM Sans', ui-sans-serif, sans-serif !important;
  color: #6B6158 !important; }
button.primary, button.secondary { font-weight: 600 !important; }
"""

HEADER_HTML = """
<div class="sk-hero">
  <div class="sk-kicker">A lineart assistant for illustrators</div>
  <h1>Sketch to <span class="sk-hl">Adaptive Lineart</span></h1>
  <p class="sk-sub">Upload a sketch and get lineart in <b>your own line style</b>,
  as a layered file ready to paint.</p>
  <ol class="sk-steps">
    <li><span class="sk-n">1</span>Upload your sketch</li>
    <li><span class="sk-n">2</span>Generate lineart</li>
    <li><span class="sk-n">3</span>Compare the versions and the check</li>
    <li><span class="sk-n">4</span>Pick one and approve</li>
    <li><span class="sk-n">5</span>Download the .psd for Clip Studio, Photoshop or Krita</li>
  </ol>
  <p class="sk-tip">Tip: if your construction lines are on their own layer, hide it before exporting your sketch.</p>
</div>
"""

LEGEND_HTML = """
<div class="sk-legend"><b>How to read each check image:</b>
<div class="sk-keys">
  <span><i class="sk-sw" style="background:#1E1E1E"></i><span class="sk-txt"><b>Black</b> = the new lineart</span></span>
  <span><i class="sk-sw" style="background:#E62828"></i><span class="sk-txt"><b>Red</b> = lines the AI <em>added</em>
  that aren't in your sketch</span></span>
  <span><i class="sk-sw" style="background:#78AAFF"></i><span class="sk-txt"><b>Blue</b> = sketch lines it <em>left out</em>,
  usually guide lines</span></span>
</div></div>
"""

with gr.Blocks(title="Sketch to Adaptive Lineart") as demo:
    gr.HTML(HEADER_HTML)
    with gr.Row():
        with gr.Column(scale=1, elem_classes="sk-card"):
            sketch = gr.Image(label="1. Your sketch (PNG or JPG)", type="pil", image_mode="RGBA")
            with gr.Accordion("Options", open=False):
                n_versions = gr.Slider(1, 3, value=2, step=1, label="Versions to compare")
                strength = gr.Slider(0.5, 1.5, value=1.0, step=0.1, label="Style strength (1.0 recommended)")
                detail = gr.Radio(["Standard", "High detail"], value="Standard", label="Detail",
                                  info="High detail keeps lines clean on big or busy sketches."
                                       + (" Class demo note: Standard costs less per run." if DEMO_NOTES else ""))
            go = gr.Button("2. Generate lineart", variant="primary")
            status = gr.Markdown()
        with gr.Column(scale=2, elem_classes="sk-card"):
            with gr.Column(elem_id="sk-viewer"):
                gr.HTML('<div class="sk-box-title">3. Compare your lineart versions</div>')
                with gr.Tabs(elem_id="sk-tabs"):
                    with gr.Tab("▦ Side by side"):
                        gallery = gr.Gallery(label="Each version next to its check", columns=2,
                                             elem_id="sk-results", height=460, object_fit="contain",
                                             buttons=["fullscreen", "download"])
                        gr.HTML('<div class="sk-hint">🔍 <b>Zoom:</b> click any image to see it big, '
                                'then ⛶ for full screen. ✕ (or Esc) takes you back.</div>')
                    with gr.Tab("↔️ Slider"):
                        gr.HTML('<div class="sk-hint">Pick two images, then drag the handle to wipe between them. '
                                '🔍 <b>Zoom:</b> scroll on the image to zoom in and out, drag to move around, '
                                '↺ resets, ⛶ full screen.</div>')
                        with gr.Column(visible=False) as compare_box:
                            with gr.Row():
                                left_pick = gr.Dropdown([], label="Left side", interactive=True)
                                right_pick = gr.Dropdown([], label="Right side", interactive=True)
                            slider = gr.ImageSlider(label="Drag to compare", type="pil", max_height=440,
                                                    buttons=["fullscreen"], interactive=False,
                                                    elem_id="sk-slider")
            gr.HTML(LEGEND_HTML)
            notes = gr.Markdown()
            choice = gr.Radio([], label="4. Pick the version you want", interactive=False)
            approved = gr.Checkbox(label="I reviewed this version and approve it for export", interactive=False)
            export_btn = gr.Button("5. Download layered .psd", interactive=False, elem_id="sk-export")
            files = gr.File(label="Your files", file_count="multiple")
    gr.HTML('<div class="sk-footer">The AI drafts the lines. You make the final call.</div>')
    state = gr.State()

    go.click(generate, [sketch, n_versions, strength, detail],
             [gallery, notes, status, choice, approved, export_btn, state, files,
              compare_box, left_pick, right_pick, slider],
             show_progress_on=[gallery])
    left_pick.change(update_compare, [left_pick, right_pick, state], slider, show_progress="hidden")
    right_pick.change(update_compare, [left_pick, right_pick, state], slider, show_progress="hidden")
    choice.change(allow_export, [choice, approved], export_btn)
    approved.change(allow_export, [choice, approved], export_btn)
    export_btn.click(export, [choice, approved, state], files)

if __name__ == "__main__":
    password = os.getenv("APP_PASSWORD")
    demo.launch(auth=("artist", password) if password else None,
                theme=THEME, css=CSS, head=HEAD)
