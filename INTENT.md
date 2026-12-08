# INTENT.md: one-page product brief

**Product:** Sketch to Adaptive Lineart · **Team:** Grace Zubieta (solo) · **Product Page:** https://gen-ai-lab-f26.github.io/sketch-to-adaptive-lineart/

## 1. Who is it for?

- **The person:** Me: a 21-year-old NYU student and illustrator who sketches and inks in Clip Studio Paint. Between classes and deadlines, I can't spend 45 minutes to 2 hours turning each sketch into clean lineart. Comic artists and illustrators who are short on time share the same need.
- **How you'll reach them to test:** I am the first user, working on my own sketches. Outside testers: two artists I know (a self-taught traditional artist and a graphic design student), tested December 5.

## 2. Their workflow today, and with your product

- **Today (before):** I sketch, then trace the lineart by hand on a new layer: 45 minutes to 2 hours per illustration (measured on 3 of my drawings), redrawing every stroke and controlling line weight. When I try general AI tools, the lines come out stiff and generic, lose my line personality, change parts of the drawing, and arrive as a flat image with a white background that I have to clean up before painting.
- **With your product (after):** I export my sketch and upload it. In a few minutes I get lineart in my own line style, check an overlay that flags anything the AI added or dropped, approve it, and download a layered .psd (sketch, lineart on a transparent layer, empty color layer) that opens in Clip Studio ready to paint. My time goes to touch-ups and painting instead of tracing.

## 3. Your core claim

On a sketch it has never seen, the tool produces lineart that viewers in a blind comparison judge closer to my own hand-made lineart than a plain AI chat does, delivered as a paint-ready layered file in under 10 minutes instead of 45 minutes to 2 hours.

*Status, December 8:* the speed half holds (outside testers got a paint-ready .psd in about 3.5 and 6 minutes). The style half is not proven yet: in blind comparisons, two outside testers ranked my model above ChatGPT in 2 of 4 cases (see TEST_LOG.md).

## 4. Why not just use a plain AI chat?

A plain chat has never seen my lineart, so it draws in a generic style. It also redraws or changes parts of the composition, and returns a flattened image at a different size, with a white background and no layers. This tool uses an image model trained on my own sketch/lineart pairs, and code fixes what the model alone gets wrong: it restores the original canvas size and alignment, turns the lines into clean ink on a transparent layer, flags lines the AI invented or skipped, and exports a layered .psd.

## 5. Where a person checks the AI

Before anything is saved, the artist reviews the sketch and the lineart side by side with the faithfulness check (red = lines the AI added, blue = sketch lines it left out), then picks a version and approves it. Nothing is exported without that approval. The artist also decides which pairs train the model: it only learns from the artist's own work.

## 6. What one run costs

- **Cost per run:** $0.07 for a normal run (2 versions of one sketch at $0.035 each). Images blocked by fal's safety filter are billed too, so a run with blocks costs up to about $0.16 (worst case observed). One-time training per artist: $6.33 (1,500 steps, November 30).
- **How you measured it:** fal.ai's usage dashboard for December 1–8: $2.31 in total for 68.1 megapixels of output (65.1 on the main model at $0.035, 3.0 on the backup model at $0.012), across my own tests, two outside testers and demo preparation. Each image up to 1024 px is billed as 1 megapixel, which matches the cost the app shows after each run.

## 7. Your first 50 users

Not a broadcast to every art community: many artists are wary of AI, so I start with artists who already have the problem and are open to help on their own terms. They need three things: deadline pressure, openness to assistive tools, and 10–15 finished sketch/lineart pairs (which the tool needs anyway).

- **5–10 from my own circle:** artist friends and classmates who know my work, starting with my testers. I ask each one for one referral.
- **About 20 NYU art students who already use AI in their process** and still draw their own sketches and lineart. I find them through NYU AI clubs, NYU channels and LinkedIn, and contact each one with a personalized message showing my own before/after.
- **About 20 artists who already choose assistive tools** (for example, the Krita AI Diffusion plugin community, or Clip Studio users of its auto-colorize feature). They already use AI that serves their process instead of replacing it. I reach each one personally through the contact links on their portfolios or profiles and through social media.
- **One small opt-in demo session at NYU** through an art or AI student club, for students who want to see it before deciding.

**The offer:** a free private style model trained only on their own drawings, which they can delete at any time. Their work is never reused or shared, and every result is a layered file they review and finish by hand. In exchange, I ask for feedback. **Assumption to test:** about 1 in 3 artists I contact personally agrees to try it, so roughly 150 personal messages for 50 users. First signal: one of my two testers said she would "definitely" use a version trained on her own style.

## 8. Not building (yet)

- Self-serve training inside the app. The recipe exists (`prepare_training.py` and the README steps), but for now artists send their pairs and the model is trained for them.
- Coloring, flatting or painting
- Native .clip files (the .psd opens in Clip Studio instead) and vector lines

## 9. Riskiest assumption

That 12–15 of my own sketch/lineart pairs are enough for the model to learn my line personality (tapering, line weight, what I simplify) instead of producing generic lineart.

*Tested November 30* on 15 training pairs, with 3 held-out sketches: after one prompt fix my scores reached 3.9 / 5, and line weight measured closer to mine than ChatGPT's (on test14 it matches my 2.0 px exactly). Outside testers were split (2 of 4 blind comparisons in my favor), and the model is weaker on messy sketches, so the assumption holds partly: enough to be useful, not yet enough to be reliably "mine."
