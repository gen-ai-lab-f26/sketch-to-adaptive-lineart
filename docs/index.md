# Sketch to Adaptive Lineart

For illustrators and comic artists short on time: an AI that learns an artist's own line style from their sketch/lineart pairs and turns new sketches into paint-ready lineart, as a layered file.

[See it work](#see-it-work) · [Try it](https://huggingface.co/spaces/GraceZH/sketch-to-adaptive-lineart) (password protected; ask me for access) · [Code](https://github.com/gen-ai-lab-f26/sketch-to-adaptive-lineart)

## Who it's for

**The person:** Me, a 21-year-old NYU student and illustrator who sketches and inks in Clip Studio Paint, and artists like me who are short on time. Two artists tested it on December 5.

**Today:** Turning one sketch into lineart by hand takes me 45 minutes to 2 hours. Plain AI chats are faster but draw generic, uniform lines, change parts of the drawing, and return a flat image at the wrong size that has to be cleaned up before painting.

**With Sketch to Adaptive Lineart:** Upload a sketch, compare two versions in my line style next to a check that shows what the AI added or left out, approve one, and download a layered .psd that opens in Clip Studio ready to paint, in a few minutes.

## See it work

![The app: a sketch, two lineart versions, and the check for each](demo.png)

[Watch the 90-second demo video]([[VIDEO LINK]](https://drive.google.com/file/d/1AANhvIXq51v8GRUAm-NbwmnWQPXLYifr/view?usp=sharing)

## How it works

1. **What goes in:** a sketch exported from any drawing app (PNG or JPG, any size).
2. **What the AI does:** FLUX 3 Klein, fine-tuned on 15 of my own sketch/lineart pairs (a LoRA trained on fal.ai), redraws the sketch as lineart in my style, with instructions to ink only final lines and skip guide lines. It makes 2 versions to compare.
3. **What code checks, where a model on its own slips:** code prepares the sketch exactly like the training data, restores the original canvas size and position, turns the lines into clean black ink on a transparent layer without breaking thin lines, retries automatically when the safety filter blocks a result, refuses blank pages and photos it can't read, and builds a check that marks lines the AI added (red) and sketch lines it left out (blue).
4. **Where a person reviews or approves:** the artist compares the versions and their checks, picks one, and ticks "I reviewed this version and approve it for export." Nothing downloads without that approval.
5. **What comes out:** a layered .psd at the original canvas size (Paper, Sketch at 30%, an empty Color layer, Lineart on transparent), plus a transparent PNG.

## Evidence

Baseline: doing the lineart by hand (45 min – 2 h) and a plain AI chat (ChatGPT, no examples of my lineart). The full log is in [TEST_LOG.md](https://github.com/gen-ai-lab-f26/sketch-to-adaptive-lineart/blob/main/TEST_LOG.md).

| Check | Baseline (ChatGPT) | Sketch to Adaptive Lineart |
| --- | --- | --- |
| 1. Looks like my line style (varied line weight, thickness) | Fail: uniform, thick lines | Pass on 2 of 3 test sketches, partial on 1 (my scores 3.7–4 / 5); outside testers split 2 of 4 |
| 2. Faithful to the sketch (nothing invented) | Partial: 71–85% of lines where mine are; Gemini invented objects on a messy sketch | Pass / partial: 71–86% of lines where mine are; kept the pose and composition |
| 3. Paint-ready file (same size, transparent, layers) | Fail: different size, flat, white background | Pass: layered .psd at the exact canvas size, opened in Clip Studio |
| 4. Speed: sketch → paint-ready file | Fail: 16–30 s, but not paint-ready (by hand: 45 min – 2 h) | Pass: 13–42 s per run; testers finished in about 3.5 and 6 min |
| 5. Meant to break it (photo of a paper sketch, crowded wide sketch, blank page) | Not tested | Pass after fixes: refuses unreadable inputs at no cost; gaps on a crowded sketch found and fixed; paper photos still need a white background |

### Outside testers

Two artists, a self-taught traditional artist and a graphic design student, each drew a sketch and used the app with no coaching. Both got a paint-ready .psd (in about 3.5 and 6 minutes) and rated it 5 / 5 for ease. Both liked the varied line weight; one said: "I really like how straightforward the program is, it is simple and fast to use." Both got stuck on the same thing: neither understood the red and blue check. They also skipped the written steps, found the Options panel unclear, and took a long time choosing between versions. In a blind comparison, both picked my real lineart first; one ranked my model above ChatGPT, the other preferred ChatGPT's cleaner, uniform lines.

### What broke, and what we changed

**The check that guards against AI changes was unreadable.** Two of two testers couldn't say what the red and blue lines meant, so the guardrail protected no one. I changed only the wording: a plain legend under the results ("🟥 Red = lines the AI added… 🟦 Blue = sketch lines it left out"), clearer labels and plain-language verdicts. When I showed the new screen to a tester, she explained both colors correctly.

Earlier fixes: a clearer prompt raised my own scores from 2.7 to 3.9 / 5 (November 30), and a cleanup bug that left gaps in thin lines on crowded sketches was fixed (December 1).

## What it costs

**Per run:** $0.07 for one sketch with 2 versions ($0.035 per image), up to about $0.16 when the safety filter blocks images and the app retries. Measured on fal.ai's usage dashboard: $2.31 for 68.1 megapixels of output from December 1 to 8. Training a new artist's style costs $6.33 once.

**At 50 users:** if each artist inks about 10 sketches a week, that's $35–80 a week in generation, plus $316 once to train 50 styles, plus $9 a month to host the app on Hugging Face. These are estimates, not measured use.

## Our call

**Needs another round**

It works end to end on real sketches: two outside artists got a paint-ready file in minutes, rated it 5 / 5 for ease, and the check is now understandable. But the core claim isn't proven: outside testers preferred my model over ChatGPT only 2 of 4 times, messy sketches still come out weaker, and line weight isn't always consistent. Next: retrain with separate bold and fine line styles, train a second artist's style to prove the recipe works beyond me, and simplify the screen.

## Build log

### Ideation & build studio · November 24

Started from my own problem: inking takes me up to 2 hours per drawing, and AI tools erase my line personality. Set up the repo and the Product Page, and wrote the brief. Riskiest assumption: whether 12–15 of my own sketch/lineart pairs are enough to learn my style.

### Build studio · December 1

Exported 18 of my pairs (15 to train, 3 held out), trained a style model on fal.ai ($6.33), measured it against ChatGPT and my real lineart, and fixed the prompt (2.7 → 3.9 / 5). Built the app with automatic cleanup, a faithfulness check, approval before export and a layered .psd, and put it online. Fixed thin-line gaps on crowded sketches.

### Final demo · December 8

Shipped: the live app, a training recipe any artist can follow (`prepare_training.py` + README), and outside tests with two artists, which led to the plain-language check. Next: bold/fine style training, a second artist's style, a self-serve "Train" button, and a simpler screen.

## Who did what

Grace Zubieta: idea, product decisions, all drawings and training data, testing, scoring and outside tests. Claude (AI assistant) helped write the code and drafts of the docs; I reviewed, tested and edited everything.

Models and tools used: FLUX 3 Klein Edit LoRA trainer and FLUX 3 Klein (base and fast) on fal.ai · Gradio app on Hugging Face Spaces · Python (Pillow, NumPy, SciPy, psd-tools) · Clip Studio Paint PRO · ChatGPT (Images 2.6) and Gemini as baselines · Claude for code and writing · GitHub.
