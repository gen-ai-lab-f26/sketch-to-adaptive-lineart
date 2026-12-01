# AGENTS.md: rules for your coding agent

Your agent reads this file first. Keep it short and current.

## Project

- **What this builds:** A web app that turns an artist's sketch into lineart in their own line style. An image-edit model fine-tuned (LoRA) on the artist's own sketch/lineart pairs draws the lineart; code then cleans it, checks it against the sketch, and exports a layered .psd after the artist approves.
- **Who it's for:** see `INTENT.md`
- **Stack:** Python 3.12, a Gradio web app hosted on Hugging Face Spaces, the fal.ai API (LoRA training and image generation), Pillow and NumPy for image cleanup, psd-tools for the .psd export.
- **Product Page:** `docs/index.md`, plain Markdown that GitHub Pages turns into the team's public page. Fill it only with facts from `INTENT.md` and `TEST_LOG.md`, and leave a [bracket] where the team has no answer yet.

## Commands

- **Install:** `pip install gradio -r requirements.txt`
- **Run:** `python app.py` (needs `FAL_KEY`, `LORA_URL`, `APP_PASSWORD` in `.env`)
- **Check:** `MOCK=1 MOCK_RESULT=path/to/any_lineart.png python app.py` (runs the whole flow without calling fal)

## Rules

1. **Plan first.** Before changing more than one file, propose a short plan and wait for a yes.
2. **Small changes.** One change at a time, small enough to explain in a sentence.
3. **Explain it.** Say what changed, why, what could break, and how you checked it.
4. **Check your work.** Run the checks and record the results in `TEST_LOG.md`. Never invent a result.
5. **No secrets in code.** Read keys from `.env`. Add new variable names to `.env.example`, never their values.
6. **Ask before acting on the world.** Don't send messages, spend money or publish anything without a person's OK.
7. **Stop when stuck.** If a fix fails twice, stop, say what failed, and ask before trying a third way.
8. **The artist's drawings stay private.** Don't add sketches, lineart or training files to this public repo unless the artist says so. Train only on the artist's own drawings.
