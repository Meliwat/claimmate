# ClaimMate

**Photograph any letter. Understand it. Act on it. All on your phone, offline.**

ClaimMate is a privacy-first multimodal assistant for people navigating the paperwork of the U.S. safety net — eviction notices, SNAP recertification, immigration hearings, medical bills, special-education meetings, utility shutoffs. You photograph the letter; ClaimMate reads it, explains it at a 6th-grade reading level, finds the deadlines, tells you the next steps, and connects you to free legal help.

Everything runs on-device with **Gemma 4**. Nothing leaves your phone.

Submitted to the **Gemma 4 Good Hackathon** (Kaggle × Google DeepMind, May 2026), track: **Digital Equity & Inclusivity**.

---

## Why this exists

Every year, U.S. households lose billions of dollars in safety-net benefits because they didn't understand a letter. They miss a SNAP recertification interview, an eviction "answer" deadline, or an immigration court hearing — and the consequences compound. The barrier is comprehension, not eligibility:

- Average reading level of U.S. federal benefits notices: **12th grade.**
- Average reading level of the 90 million U.S. adults with low literacy: **5th–8th grade.**
- Languages spoken at home by ~1 in 5 U.S. residents that are **not English**.
- Number of these households who can afford a lawyer to translate a letter: **near zero.**

Cloud LLMs sound like the answer until you realize the documents in question contain Social Security numbers, addresses, immigration A-numbers, medical diagnoses, and case-deciding admissions. **Privacy is not a nice-to-have.** It is the design constraint.

That is exactly what Gemma 4 unlocks: a 4B-parameter multimodal model with native function calling that runs at conversational speed on a $200 Android phone. ClaimMate is what happens when you build for that constraint instead of against it.

## What ClaimMate does

Given a photo of any letter, ClaimMate produces:

1. **A one-line explanation.** What this letter is telling you, in one sentence, 6th-grade English.
2. **A 2–4 sentence plain-English summary** that strips the legal jargon.
3. **Every deadline** with the consequence of missing it.
4. **An ordered checklist of next steps** specific to this letter.
5. **A stakes pill** — `Act now` / `Time sensitive` / `Worth attention` / `Informational` — so the user knows whether to drop everything.
6. **A free legal-help directory** matched to the user's ZIP code and document type, pulled from a bundled offline dataset of Legal Services Corporation grantees.
7. **A drafted response letter** the user can adapt and send, based on the analysis plus their own one-sentence description of the situation.
8. **A one-tap translation** of everything into Spanish, Vietnamese, Simplified Chinese, Haitian Creole, or Arabic.
9. **An `.ics` calendar export** of every deadline with a 1-day-prior reminder built in.

All from a single photo, in under 20 seconds on an M1 Pro.

## Architecture

```
                ┌─────────────────────────────────────────┐
                │  Browser / Phone (drag-drop UI, vanilla │
                │  HTML+JS — no framework, no build step) │
                └──────────────────┬──────────────────────┘
                                   │  POST /api/analyze (multipart image)
                                   ▼
                ┌─────────────────────────────────────────┐
                │  FastAPI server (Python 3.12)           │
                │                                         │
                │  ┌──────────────────────────────────┐   │
                │  │  gemma_client.py                 │   │
                │  │  mlx-vlm + Gemma 4 E4B-it-4bit   │   │
                │  │  loaded once, served from RAM    │   │
                │  └──────────────┬───────────────────┘   │
                │                 │                       │
                │  vision encoder → text decoder → JSON   │
                │                 │                       │
                │                 ▼                       │
                │  ┌──────────────────────────────────┐   │
                │  │  tools.py                        │   │
                │  │  • find_legal_aid(zip, type)     │   │
                │  │  • export_calendar(deadlines)    │   │
                │  │  • draft_response(situation)     │   │
                │  │  • translate(text, lang)         │   │
                │  └──────────────────────────────────┘   │
                │                                         │
                │  data/legal_aid.json  ←  35 LSC orgs    │
                └─────────────────────────────────────────┘

                       no network calls. ever.
```

**Model:** [`mlx-community/gemma-4-e4b-it-4bit`](https://huggingface.co/mlx-community/gemma-4-e4b-it-4bit) — Gemma 4 E4B (4.5B effective / 8B total params, dense, multimodal text+image+audio+video, 128K context), instruction-tuned, 4-bit quantized for Apple Silicon via MLX.

**Serving stack:** `mlx-vlm` 0.5.x on Apple Silicon. Cold-load takes ~6 s on M1 Pro; vision-pass analysis runs ~12–18 tokens/s and produces a complete structured analysis in 8–15 s end-to-end.

**Why this stack over alternatives:**

| | mlx-vlm + Gemma 4 E4B | Cloud GPT-4o/Claude | Ollama Gemma 4 | llama.cpp/GGUF |
|---|---|---|---|---|
| Privacy of legal documents | ✅ on-device | ❌ leaves device | ✅ on-device | ✅ on-device |
| Apple Silicon throughput | ✅ Metal-native | n/a | 🟡 ~85% of MLX | 🟡 |
| Native function calling | ✅ | ✅ | ✅ | ✅ |
| Offline-only deployment | ✅ | ❌ | ✅ | ✅ |
| Bundle size | 5.2 GB | n/a | 9.6 GB | 5–8 GB |

## Running locally

Prereqs: macOS on Apple Silicon (M1+), 16 GB RAM, ~10 GB free disk.

```bash
# 1. set up the venv (one-time)
python3.12 -m venv .venv
.venv/bin/pip install -r claimmate/requirements.txt

# 2. generate demo letters (one-time)
.venv/bin/python claimmate/scripts/make_demo_letters.py

# 3. start the server
./claimmate/scripts/run.sh
# open http://127.0.0.1:8181
```

On first run, the server downloads the 5.2 GB Gemma 4 model into `~/.cache/huggingface/`. The frontend stays responsive and shows `model: loading…` until ready.

## What's in this repo

```
claimmate/
├── backend/
│   ├── main.py            FastAPI server, endpoints, model lifecycle
│   ├── gemma_client.py    mlx-vlm wrapper — generate_from_image / generate_text
│   ├── prompts.py         ANALYZE_LETTER, DRAFT_RESPONSE, TRANSLATE prompts
│   ├── schemas.py         Pydantic models for structured analysis output
│   └── tools.py           legal-aid lookup, ICS export, ZIP-to-state, tool parsing
├── frontend/
│   ├── index.html         single-page UI, drag-drop, results panel
│   ├── app.js             pure JS, no build step
│   ├── style.css          calm, high-contrast, mobile-first
│   └── samples/           6 generated demo letters (PNG)
├── data/
│   └── legal_aid.json     35 LSC-affiliated and national legal-aid orgs
├── scripts/
│   ├── make_demo_letters.py  PIL-based renderer for synthetic letters
│   └── run.sh                start script
├── docs/
│   └── TECHNICAL.md       deep-dive on prompting, function calling, eval
└── requirements.txt
```

## The 30-second pitch

> Photograph any letter from the government, the court, the school, the hospital, or the landlord. ClaimMate reads it in your language, tells you what it's actually saying, finds the deadlines, gives you the next steps, and connects you to free legal help — all without sending anything to the cloud. Built on Gemma 4. Runs on a $200 phone.

## Limitations and what we are not

- **ClaimMate is not a lawyer.** It explains what a letter says and routes the user to free legal help. The disclaimer is in the footer of every screen.
- **It is not a translator of legal effect** — translations are for understanding, not for legal substitution.
- **The legal-aid directory is a starting point**, not exhaustive. It is bundled to work offline, refreshed by repo update. Phone numbers and websites should be verified before relying on them.
- **Vision OCR has limits** on heavily handwritten, water-damaged, or partial photos. The `confidence` field surfaces this; low confidence triggers a "try a better photo" hint.

## Credits

- Gemma 4 — Google DeepMind, Apache 2.0
- mlx-vlm — Apple ML Research community
- Legal Services Corporation — public org listings used to seed the legal-aid directory
- Hackathon: **Gemma 4 Good Hackathon**, Kaggle × Google DeepMind, May 2026
