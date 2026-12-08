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

Checks 1–2 ran on 3 held-out test sketches the model never trained on (test07 messy, test13 and test14 fairly clean). "Ours" = my trained model (LoRA v1, FLUX 3 Klein base) with the improved prompt (Setting B, section 4). Line measurements are computed in code against my own real lineart for each sketch.

| # | Check | Input | Baseline result | Our result | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | Looks like my line style (thin → thick → thin variation, thickness) | test07, test13, test14 | **Fail.** ChatGPT lines are uniform and thick: width variation 0.22–0.27 vs mine 0.33–0.34; thickness 2.8–4.5 px vs mine 2–2.8 px. | **Pass (13, 14) / partial (07).** My scores 3.7 / 4 / 4 out of 5. Variation 0.27–0.37; test14 thickness matches mine exactly (2.0 px). | Outside view is mixed: in a blind comparison, testers ranked my model above ChatGPT in 2 of 4 cases (section 3). |
| 2 | Faithful to the sketch (nothing invented, lines where I'd put them) | test07, test13, test14 + a new messy sketch (Dec 5) | **Partial.** 74% / 71% / 85% of lines land where mine are; stray lines in messy areas, weak intersections. On the new messy sketch, ChatGPT simplified the hair into blobs and dropped eye details; Gemini invented an arrow, hair strands and body details that aren't in the sketch. | **Pass / partial.** 80% / 71% / 86% of lines land where mine are, equal or better than baseline. On the new messy sketch it kept the pose, hair shapes and composition; the app's check flagged 2% of lines as not in the sketch. | Still inks some construction lines and leaves a few unclosed lines on messy sketches. |
| 3 | Paint-ready file: same canvas size, transparent lines, layers | test13 original (1080×1080) and testers' sketches | **Fail.** Returned at a different size (1019×1024 → 1239×1269), white background, one flat image. | **Pass.** Layered .psd at the exact canvas size, opened in Clip Studio Paint PRO 1.13.2 with 4 layers: Paper, Sketch (30%), Color (empty), Lineart on transparent. Both outside testers downloaded and opened it. | One tester didn't recognize the .psd file type and needed it explained. |
| 4 | Speed: sketch → paint-ready file | Live app, Dec 1–7 | By hand: 45 min – 2 h per drawing. ChatGPT: 16–30 s, but not paint-ready (see 3). | **Pass.** 13–42 s per generation (2–3 versions). Full flow for outside testers, opening the app → .psd downloaded: about 3.5 min and 6 min, mostly spent comparing versions. | Safety-filter blocks add retries: one run took 34 s with 4 blocked results. |
| 5 | Meant to break it: inputs the app should refuse or that stress it | (a) a raw phone photo of a paper sketch; (b) a wide, crowded sketch (2200×1400, six characters); (c) a blank or dark image | ChatGPT, same prompt, one try each (Dec 8): (a) the phone photo and (b) the crowded sketch were inked anyway, with invented features and details (mostly in the faces); thick, uniform lines, returned at a different size as a flat image, not usable for me. (c) Blank and dark images: it warned there was no sketch to ink, like my app. | **(a) Guard worked, but too strict:** the app refused the photo with a clear "doesn't look like a sketch" message and sent nothing to the AI (no cost). It worked after I brightened the photo to a white background. **(b) Fail, then fixed (Dec 1):** thin lines came out with gaps; cleanup was erasing short line pieces. After the fix, lines are continuous. **(c)** Refused with a clear message (tested in code with blank and dark images, not with a tester). | (a) is a known limit: photos of paper sketches need a white background. |

## 3. Outside testers (2–3, no coaching)

*Two artists, December 5. Each drew her own sketch, used the app without coaching while I stayed quiet and took notes, then answered three questions. Before the app task, each did a blind comparison of two samples (my real lineart, my model, ChatGPT; letters shuffled).*

| Tester (role, not name) | Date | What they tried | Where they got stuck | What we changed |
| --- | --- | --- | --- | --- |
| Self-taught traditional artist (watercolor, draws occasionally); uses ChatGPT for painting references. Remote. | Dec 5 | Drew a sketch on paper and sent a photo; ran it through the app and downloaded the .psd in about 3.5 min with no help using the app. Ease: 5/5. | Didn't understand the check images or the blue lines. Didn't find the Options panel, and didn't understand "Style strength" once opened. Barely read the instructions and found them unclear. Didn't understand the cost in the status line. Didn't recognize the .psd file type. Took time to choose between the 2 versions. | Plain-language legend for the check (section 4). Others: see known limits. |
| Graphic design student who sketches for class; uses AI for design feedback. In person. | Dec 5 | Drew a sketch in Clip Studio (needed help exporting, as she doesn't use that program); set Options to 3 versions; downloaded the .psd in 6 min. Ease: 5/5. | Didn't understand the red/blue check and mostly ignored it, jumping between versions instead. Ignored the written instructions ("not really guiding"). Couldn't find how to exit the zoomed image view. Took a long time to choose between versions. | Plain-language legend for the check (section 4). |

**What they said:**
- Both were surprised by how fast they got a paintable file, and both liked the varied line weight. Tester 1 would not want uniform lines to finish her work; tester 2 liked "main elements thick and details thin."
- Both would clean some lines before painting, and both suggested cleaning up the sketch first for a better result. Tester 2 would draw thicker and thinner sketch lines so the app puts weight where she wants it.
- Tester 2 wanted to combine parts of two versions, but decided against a chat box: "I really like how straightforward the program is, it is simple and fast to use… for that I use ChatGPT." Also: "I can download it and make the changes manually to my likeness."
- **Would they use it if it learned their own style?** Tester 1: "definitely," and she'd also like to try other artists' styles. Tester 2 hesitated: as a graphic designer she doesn't have a lineart style, but would use the app to clean up her sketches.

**Blind style comparison** (Sample 1 = test13, clean; Sample 2 = test07, messy):

| Tester | Sample 1 ranking | Sample 2 ranking | My model vs ChatGPT |
| --- | --- | --- | --- |
| Tester 1 | My real lineart > ChatGPT > my model | My real lineart > ChatGPT > my model | Below, both times. She preferred ChatGPT's "cleanest, homogeneous" lines; on Sample 2 my model's hand "looked weird and hints AI." |
| Tester 2 | My real lineart > my model > ChatGPT | My real lineart > my model > ChatGPT | Above, both times. She liked my model's varied line thickness and called ChatGPT's "a line art from a coloring book, thick and generic." |

Both picked my real lineart first every time (4 of 4). My model beat ChatGPT in 2 of 4 comparisons, so this outside check neither confirms nor rules out my core claim yet; it splits by taste for clean, uniform lines versus varied ones.

## 4. Real failures, and the fixes

### Fix 1: the model confused guide lines with final lines (November 30)

- **What broke:** My first model (v1, short prompt) confused construction and guide lines with final lines: odd angles, doubled and unconnected lines. Lines were also too thick and their thickness varied too much on my fine-line drawings (test13 width variation 0.50 vs mine 0.34). My average score: 2.7 / 5.
- **How we found it:** A structured check on 3 held-out sketches (November 30): I scored each result 1–5 on line personality, faithfulness and cleanliness, and measured the lines in code against my real lineart.
- **What we changed:** One focused change, with the same trained model and the same strength: a clearer instruction ("ink only the final contour lines; ignore construction, guide and messy sketch lines; draw one clean line where the sketch has several; connect lines cleanly at intersections") plus a negative prompt ("sketch lines, construction lines, guide lines, doubled lines, messy strokes, broken lines, shading, gray, color").
- **How we checked the fix:** Re-ran the same 3 sketches. My average went from 2.7 to 3.9 (test07 2.3 → 3.7; test13 3.5 → 4.0; test14 2.2 → 4.0). Line placement improved or held (test07 77% → 80%; test14 86%), test14 line thickness now matches mine (2.0 px), and test13 thickness variation went from 0.50 to 0.37 (mine: 0.34). Lowering the model strength to 0.8 measured similarly but looked worse to me (2.8 / 5), so I kept 1.0.

### Fix 2: testers couldn't read the faithfulness check (December 7)

- **What broke:** The check image is the guardrail that shows where the AI added or dropped lines, but 2 of 2 outside testers didn't understand it. Tester 1 didn't know what the blue lines meant; tester 2 didn't understand red/blue and ignored the check entirely. A guardrail nobody reads protects no one.
- **How we found it:** Uncoached outside tests on December 7 (section 3).
- **What we changed:** One focused change to the wording only: a plain legend right under the results ("⬛ Black = the new lineart · 🟥 Red = lines the AI added that aren't in your sketch (look at these first) · 🟦 Blue = sketch lines it left out, usually guide lines"); each check image is now labeled "did it follow your sketch?"; and the verdict under each version is rewritten in plain words (e.g. "Follows your sketch closely: only 2.0% of the new lines are not in your sketch (🟥). It left out 14% of your sketch lines (🟦), usually guide lines.").
- **How we checked the fix:** On December 8, I showed the new results screen to tester 2, without explaining it, and asked what the red and blue lines mean. She answered: "Now it is clear: the red lines are what the AI added and the blue ones what was left out of my sketch." Before the fix, neither tester could explain them (0 of 2); after it, she explained both correctly. This is one person, so it's an early signal rather than proof.

## 5. Known limits

- **Safety filter false positives:** fal's automatic NSFW filter sometimes blocks lineart of fully clothed characters and returns a black image (test07 blocked 1 of 2 times; test14 3 of 3 times in one round; 4 of 5 results in one live run). The app retries automatically, switches to a backup model if needed, and shows a clear message if every try is blocked.
- **Mixed outside preference:** in a blind comparison, testers ranked my model above ChatGPT only 2 of 4 times. People who like clean, uniform lines may prefer a plain AI chat.
- **Messy sketches are weaker than clean ones:** construction lines are still sometimes inked, and some lines are left unclosed (test07, my messy sketch on Dec 5).
- **Line weight is not always consistent:** some runs come out thicker than my style (2.8 px vs 2.0 px on the same sketch), likely because my training pairs mix bold and fine lineart.
- **Photos of paper sketches** with gray backgrounds or shadows are refused; they need a white background first.
- **Usability still to fix:** the Options panel ("Style strength", "Detail") and the written steps aren't clear to new users. After testing I made three changes that no tester has tried yet: the cost now appears only as a labeled class-demo note, the zoomed view has clear full-screen and close buttons with a hint, and a slider lets artists wipe between versions to choose faster.
- **Check numbers hidden from users:** I hid the check's percentages (kept as class-demo notes) so numbers don't sway which version an artist picks. Users now see only "Follows your sketch closely" or "Look at the red areas first." Not tested with users yet.
- **Not everyone knows .psd:** a traditional artist didn't recognize the file type; the app also gives a transparent PNG.
- **Resolution:** the model works at up to 1024 px (Standard) or 2048 px (High detail), so large canvases are scaled down and fine details can be lost.
- **Trained only on my style** (15 pairs). Other artists can use the same recipe (`prepare_training.py`, README), but training is done for them; there is no self-serve "Train" button yet.
