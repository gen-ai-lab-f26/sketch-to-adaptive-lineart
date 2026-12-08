# TEST_LOG.md: baseline, checks, testers, fixes

Log as you go. A check you ran beats a check you planned. Never invent a result, a tester or a quote, and label anything simulated or synthetic.

## 1. Baseline

*The easy option your product has to beat: doing it by hand, or pasting it into a plain AI chat.*

- **Baseline we used:** (1) Doing the lineart by hand in Clip Studio Paint, my normal workflow. (2) Pasting each sketch into a plain AI chat, with no examples of my lineart, and asking for clean lineart.
- **Model or tool:** (1) Clip Studio Paint PRO 1.13.2, by hand. (2) ChatGPT free plan, ChatGPT Images 2.6 (per OpenAI's November 4, 2026 release notes; the app doesn't show the version). One attempt per sketch.
- **Prompt used (plain AI chat):** "Turn this sketch into clean, finished lineart that is ready to color. Keep the exact same drawing, pose and composition. Black lines on a white background, no shading or color."

**Baseline runs, November 30 (3 held-out test sketches the model never trains on):**

| Test sketch | By hand (my time) | Plain AI chat: time | Size: sent → returned | Background |
| --- | --- | --- | --- | --- |
| test07 (messy sketch) | about 2 h (estimate) | 16 s | 1019×1024 → 1239×1269 | White |
| test13 (fairly clean sketch) | about 1.5 h (estimate) | 17 s | 871×971 → 1188×1324 | White |
| test14 (fairly clean sketch) | about 45 min (estimate) | 30 s | 1024×614 → 1620×971 | White |

**What the plain AI chat did (same pattern on all 3):**
- **Faithful but literal:** it traced the existing sketch lines and dropped most construction lines. It invented nothing, but it also made no artistic choices, so wobbly or crooked sketch lines stay wobbly (test13).
- **Messy areas leave errors:** some stray sketch strokes became random lines connected to nothing (test07, test14).
- **Weak at intersections:** lines overlap, meet at odd angles, or don't connect where they should (all 3).
- **Not my line style:** it tapers line ends, and some thin detail lines look close to mine. But most lines have a uniform thickness, thicker than mine. My lines vary in weight even within a single stroke (thin → thick → thin), and the AI almost never does that.
- **Not paint-ready as delivered:** a flat image on a white background, returned at a different size than the sketch I sent, so it can't be dropped onto my canvas without resizing and realigning.

## 2. Checks (at least five, one meant to break it)

Run on 3 held-out test sketches the model never trained on (test07 messy, test13 fairly clean, test14 messy). "Ours" = my trained model (LoRA v1, FLUX 3 Klein base) with the improved prompt (Setting B, see section 4). Line measurements are computed in code against my own real lineart for each sketch.

| # | Check | Input | Baseline result | Our result | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | Looks like my line style (thin → thick → thin variation, thickness) | test07, test13, test14 | **Fail.** ChatGPT lines are uniform and thick: width variation 0.22–0.27 vs mine 0.33–0.34; thickness 2.8–4.5 px vs mine 2–2.8 px. | **Pass (13, 14) / partial (07).** My scores 3.7 / 4 / 4 out of 5. Variation 0.27–0.37; test14 thickness matches mine exactly (2.0 px). | test07 lines still thicker than mine (4 px vs 2.8 px). |
| 2 | Faithful to the sketch (nothing invented, lines where I'd put them) | test07, test13, test14 | **Partial.** 74% / 71% / 85% of lines land where mine are; stray lines in messy areas, weak intersections. | **Partial.** 80% / 71% / 86%: equal or better than baseline. Smoother lines, fewer doubled lines than v1. | Still inks some construction lines on messy sketches. |
| 3 | Paint-ready file: same canvas size, transparent lines, layers | test07 | **Fail.** Returned at a different size (1019×1024 → 1239×1269), white background, one flat image. | **Partial.** Exact same canvas size as my sketch. [Transparent layered .psd: pending, built in the app on Dec 1.] | |
| 4 | Speed: sketch → lineart | test07, test13, test14 | By hand: 45 min – 2 h. ChatGPT: 16–30 s. | 10–25 s per run, plus automatic retries when the safety filter blocks a result. | [Full app time incl. .psd export: pending.] |
| 5 | Meant to break it: | [planned: very messy sketch, a photo, a blank page] | [pending] | [pending] | |

## 3. Outside testers (2–3, no coaching)

*People outside the project. They drew their own sketch, used the app without help, and I stayed quiet and took notes. Preliminary: tester 2 notes to be added December 8.*

| Tester (role, not name) | Date | What they tried | Where they got stuck | What we changed |
| --- | --- | --- | --- | --- |
| Self-taught traditional artist, draws occasionally | Dec 5 | Drew her own sketch on paper, ran it through the app and downloaded the .psd: 3 min 32 s, no help needed. Ease: 5/5. | Didn't find the extra options (Options panel). Didn't understand what the blue lines in the check meant. | [pending] |
| [Tester 2: artist] | Dec 5 | [pending] | [pending] | |

**What tester 1 said:** she likes the lineart's pressure variation and would not want uniform lines to finish her work. Before painting she would fix the facial features and clean up some lines. She would "definitely" use a version trained on her own style, and is also open to trying other artists' styles.

**Blind style comparison (tester 1):** ranked my real lineart first in both samples, then ChatGPT, then my model (Sample 1: real > ChatGPT > model; Sample 2: real > ChatGPT > model). On this outside comparison, my model did **not** beat the plain AI chat.
## 4. One real failure, and the fix

- **What broke:** My first model (v1, short prompt) confused construction and guide lines with final lines: odd angles, doubled and unconnected lines. Lines were also too thick and their thickness varied too much on my fine-line drawings (test13 width variation 0.50 vs mine 0.34). My average score: 2.7 / 5.
- **How we found it:** A structured check on 3 held-out sketches (November 30): I scored each result 1–5 on line personality, faithfulness and cleanliness, and measured the lines in code against my real lineart.
- **What we changed:** One focused change, with the same trained model and the same strength: a clearer instruction ("ink only the final contour lines; ignore construction, guide and messy sketch lines; draw one clean line where the sketch has several; connect lines cleanly at intersections") plus a negative prompt ("sketch lines, construction lines, guide lines, doubled lines, messy strokes, broken lines, shading, gray, color").
- **How we checked the fix:** Re-ran the same 3 sketches. My average went from 2.7 to 3.9 (test07 2.3 → 3.7; test13 3.5 → 4.0; test14 2.2 → 4.0). Line placement improved or held (test07 77% → 80%; test14 86%), test14 line thickness now matches mine (2.0 px), and test13 thickness variation went from 0.50 to 0.37 (mine: 0.34). Lowering the model strength to 0.8 measured similarly but looked worse to me (2.8 / 5), so I kept 1.0.

## 5. Known limits

- **Safety filter false positives:** fal's automatic NSFW filter sometimes blocks lineart of fully clothed characters and returns a black image. In testing: test07 was blocked 1 of 2 times, test14 3 of 3 times on one run of tests, and test07 6 of 6 at strength 0.8. The filter can't be turned off from my account; the app retries automatically and shows a clear message if every try is blocked.
- **Messy sketches are weaker than clean ones:** construction lines are still sometimes inked on very messy sketches (test07).
- **Lines can come out thicker than mine** on some drawings.
- **Resolution:** the model works at up to 1024 px, so large canvases (e.g., 4000×4000) are scaled down and fine details can be lost.
- **Trained only on my style** (15 pairs). Other artists would need their own training; that isn't built into the app yet.
