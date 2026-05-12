# Kaggle submission package

This is the everything-you-need pack for the Gemma 4 Good Hackathon submission. You (the human) hit submit. Claude built the project.

## What gets submitted

The Kaggle hackathon page asks for, broadly:

| Field | What to upload | Path in this repo |
|---|---|---|
| Project write-up / description | the body of `WRITEUP.md` (below) | `docs/WRITEUP.md` |
| Public code repository | a GitHub repo containing `claimmate/` | (push this folder) |
| Demo (working) | the live web app | `scripts/run.sh` → `localhost:8181` |
| Demo video | recorded screen-capture, ~2:30 | follow `docs/VIDEO_SCRIPT.md` |
| Cover image | hero graphic | `docs/cover.png` |
| Sample assets | demo letters used in the video | `frontend/samples/*.png` |
| Technical doc | how-it-works deep-dive | `docs/TECHNICAL.md` |

## What only you can do (estimated ~45 minutes)

1. **Push the repo to GitHub** under your account.
   ```bash
   cd /Users/meliwat/gemma4/claimmate
   git init && git add -A && git commit -m "ClaimMate v1: Gemma 4 multimodal offline paperwork assistant"
   gh repo create claimmate --public --source=. --push
   ```
2. **Record the demo video** following `docs/VIDEO_SCRIPT.md`. Use QuickTime → File → New Screen Recording. Voiceover is in the script. Export H.264 1080p, ≤ 100 MB.
3. **Sign in to Kaggle**, go to the Gemma 4 Good Hackathon submission page, complete identity verification if prompted.
4. **Upload** the writeup, the video, the cover image, and the GitHub URL.
5. **Choose track**: Digital Equity & Inclusivity.
6. **Hit submit.**

## Pre-flight checklist

Before recording the video:

- [ ] `./claimmate/scripts/run.sh` succeeds and `http://127.0.0.1:8181` loads.
- [ ] `/api/health` reports `ready` (the model is loaded).
- [ ] Click each of the 6 sample tiles — each one produces a result with sensible doc_type, summary, deadlines, actions.
- [ ] Click "Find free legal help" with a real ZIP — at least one result shows up.
- [ ] Click "Add all to my calendar" — an `.ics` file downloads and opens in macOS Calendar without errors.
- [ ] Click "Draft my response" after typing a one-sentence situation — a letter appears within 5 seconds.
- [ ] Click "Español" — translation appears.
- [ ] Confirm zero network requests in browser DevTools after the model is loaded (DevTools → Network, then click a sample).

Before pushing to GitHub:

- [ ] Verify `.gitignore` excludes `.venv/` and `__pycache__/`.
- [ ] Remove any local notes/scratch files outside `claimmate/`.
- [ ] Repo README renders correctly on GitHub (preview locally with `grip` if unsure).

Before submitting:

- [ ] Video plays. Audio is audible. No system notifications or DMs visible in any frame.
- [ ] Cover image renders without compression artifacts on Kaggle's preview.
- [ ] Writeup is under any character limit Kaggle imposes (typically 10 KB plain).

## If something breaks before submission

- **Model fails to load.** Re-pull: `.venv/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('mlx-community/gemma-4-e4b-it-4bit')"`.
- **Demo analysis returns garbled JSON.** The Pydantic fallback in `main.py:analyze` keeps the UI alive; the `raw_model_output` debug pane will show what the model returned. Usually means the prompt got truncated — bump `max_tokens` in `gemma_client.generate_from_image` from 1500 to 2200.
- **Port conflict.** Pass `--port 8182` to uvicorn.
- **Out of memory.** Swap to E2B: `CLAIMMATE_MODEL=mlx-community/gemma-4-e2b-it-4bit ./scripts/run.sh`.
