# INTENT.md: one-page product brief

**Product:** Sketch to Adaptive Lineart · **Team:** Grace Zubieta (solo) · **Product Page:** https://gen-ai-lab-f26.github.io/sketch-to-adaptive-lineart/

## 1. Who is it for?

- **The person:** Me: a 21-year-old NYU student and illustrator who sketches and inks in Clip Studio Paint. Between classes and deadlines, I can't spend about 3 hours turning each sketch into clean lineart. Comic artists and illustrators who are short on time share the same need.
- **How you'll reach them to test:** I am the first user, working on my own sketches. Outside testers: 2–3 classmates at the December 1 build studio and one illustrator friend.

## 2. Their workflow today, and with your product

- **Today (before):** I sketch, then trace the lineart by hand on a new layer: about 3 hours per illustration, redrawing every stroke and controlling line weight. When I try general AI tools, the lines come out stiff and generic, lose my line personality, change parts of the drawing, and arrive as a flat image with a white background that I have to clean up before painting.
- **With your product (after):** I export my sketch and upload it. In a few minutes I get lineart in my own line style, check an overlay that flags anything the AI added or dropped, approve it, and download a layered .psd (sketch, lineart on a transparent layer, empty color layer) that opens in Clip Studio ready to paint. My time goes to touch-ups and painting instead of tracing.

## 3. Your core claim

On a sketch it has never seen, the tool produces lineart that viewers in a blind comparison judge closer to my own hand-made lineart than a plain AI chat does, delivered as a paint-ready layered file in under 10 minutes instead of about 3 hours.

## 4. Why not just use a plain AI chat?

A plain chat has never seen my lineart, so it draws in a generic style. It also redraws or changes parts of the composition, and returns a flattened image at a different size, with a white background and no layers. This tool uses an image model trained on my own sketch/lineart pairs, and code fixes what the model alone gets wrong: it restores the original canvas size and alignment, turns the lines into clean ink on a transparent layer, flags lines the AI invented or skipped, and exports a layered .psd.

## 5. Where a person checks the AI

Before anything is saved, the artist reviews the sketch and the lineart side by side with the faithfulness overlay, then approves it or asks for a new version. Nothing is exported without that approval. The artist also decides which pairs train the model: it only learns from the artist's own work.

## 6. What one run costs

- **Cost per run:** `$[to measure]` (expected about $0.04 per sketch based on fal.ai's listed price, plus a one-time training cost of about $2.50–5 per artist)
- **How you measured it:** [Run 10 sketches, compare the fal.ai balance before and after, divide by 10.]

## 7. Your first 50 users

Not a broadcast to every art community: many artists are wary of AI, so I start with artists who already have the problem and are open to help on their own terms. They need three things: deadline pressure, openness to assistive tools, and 10–15 finished sketch/lineart pairs (which the tool needs anyway).

- **5–10 from my own circle:** artist friends and classmates who know my work, starting with my testers. I ask each one for one referral.
- **About 20 NYU art students who already use AI in their process** and still draw their own sketches and lineart. I find them through NYU AI clubs, NYU channels and LinkedIn, and contact each one with a personalized message showing my own before/after.
- **About 20 artists who already choose assistive tools** (for example, the Krita AI Diffusion plugin community, or Clip Studio users of its auto-colorize feature). They already use AI that serves their process instead of replacing it. I reach each one personally through the contact links on their portfolios or profiles and through social media.
- **One small opt-in demo session at NYU** through an art or AI student club, for students who want to see it before deciding.

**The offer:** a free private style model trained only on their own drawings, which they can delete at any time. Their work is never reused or shared, and every result is a layered file they review and finish by hand. In exchange, I ask for feedback. **Assumption to test:** [about 1 in 3 artists I contact personally agrees to try it, so roughly 150 personal messages for 50 users].

## 8. Not building (yet)

- Self-serve training inside the app (for now, artists send their pairs and the model is trained for them)
- Coloring, flatting or painting
- Native .clip files (the .psd opens in Clip Studio instead) and vector lines

## 9. Riskiest assumption

That 12–15 of my own sketch/lineart pairs are enough for the model to learn my line personality (tapering, line weight, what I simplify) instead of producing generic lineart. Test first: train on 12 pairs and compare the results with my real lineart on 3 held-out sketches (November 28).
