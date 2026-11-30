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

| # | Check | Input | Baseline result | Our result | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | Meant to break it: | | | | |

## 3. Outside testers (2–3, no coaching)

*People outside your team. Hand it over, stay quiet, and write down what happens.*

| Tester (role, not name) | Date | What they tried | Where they got stuck | What we changed |
| --- | --- | --- | --- | --- |
| | | | | |
| | | | | |
| | | | | |

## 4. One real failure, and the fix

- **What broke:**
- **How we found it:**
- **What we changed:**
- **How we checked the fix:**

## 5. Known limits

*What it still can't do, or does badly. Say it before someone else finds it.*
