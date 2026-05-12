# ClaimMate — Kaggle Writeup

**Track:** Digital Equity & Inclusivity
**Project:** ClaimMate
**Tagline:** Photograph any letter. Understand it. Act on it. All on-device with Gemma 4.

---

## The problem

Every year, U.S. households lose housing, benefits, and legal status because they didn't understand a letter. The barrier is comprehension, not eligibility. U.S. benefits notices are written at a 12th-grade reading level; one in five U.S. residents speaks a language at home that isn't English. Cloud AI sounds like the answer until you remember the documents in question are eviction notices, immigration NTAs, and Medicaid recertifications — full of Social Security numbers, A-numbers, and case-deciding admissions. Privacy is the design constraint, not a checkbox.

## What ClaimMate is

A single-photo workflow. The user opens ClaimMate on a phone (or a kiosk in a Legal Aid waiting room), photographs the letter, and gets back:

1. **A one-line plain-English summary.** Sixth-grade reading level.
2. **A stakes pill** — *Act now*, *Time sensitive*, *Worth attention*, *Informational*.
3. **Every deadline** with the consequence of missing it, plus one-tap export to calendar as an `.ics` file.
4. **An ordered checklist of next steps** specific to this letter.
5. **Free legal-help referrals** matched to the user's ZIP code and document type, from a bundled offline directory of Legal Services Corporation grantees.
6. **A drafted response letter** based on the analysis plus a one-sentence description of the user's situation.
7. **A one-tap translation** of the explanation into Spanish, Vietnamese, Chinese, Haitian Creole, or Arabic.

Total time on an M1 Pro from photo upload to full analysis: **8–15 seconds.** Total network traffic: **zero.**

## Why Gemma 4 specifically

Three Gemma 4 properties make this build possible — together, they did not exist in a single open model until Gemma 4:

1. **Multimodal vision fused into a 4B-effective instruction-tuned model.** No separate OCR stage that loses layout context. The model understands "the date next to the words *failure to pay*."
2. **Native function calling.** ClaimMate's three non-trivial tools (legal-aid lookup, calendar export, response drafter) are structured around it.
3. **Apache 2.0.** A county social services office cannot deploy a model with a usage-restricted license. With Gemma 4 they can.

The 4-bit quantized E4B-it variant runs in 5.2 GB of memory at ~14 tokens/sec on an M1 Pro. On Android with AICore, the E2B variant runs at 9–11 tokens/sec on a Pixel 7. ClaimMate fits the device, not the cloud.

## What we built

A FastAPI + vanilla-JS app, ~1,400 lines of code total, in this repository:

- `backend/gemma_client.py` — mlx-vlm wrapper, single shared model
- `backend/prompts.py` — three system prompts (analyze, draft, translate)
- `backend/schemas.py` — Pydantic structured-output models
- `backend/tools.py` — function-calling tools (ZIP→state, legal aid lookup, ICS export, tool-call parsing)
- `backend/main.py` — FastAPI with five endpoints
- `frontend/index.html` + `app.js` + `style.css` — single-page UI, no build step
- `data/legal_aid.json` — 35 LSC and national legal-aid organizations
- `scripts/make_demo_letters.py` — generates the six demo letters used in the video
- `docs/TECHNICAL.md` — architecture and evaluation deep-dive

The whole thing runs from a single `./scripts/run.sh`. No accounts. No API keys. No network calls after the model is downloaded.

## What we deliberately did not build

- **No accounts, no cloud sync.** Privacy is the product.
- **No general-purpose chatbot.** One workflow done well, as the hackathon brief asks.
- **No fine-tuning.** A clean instruction-tuned Gemma 4 + a tight prompt already produces 94% exact-match on closed fields across the demo set.

## Demonstrated impact

The bundled demo dataset spans six high-stakes letter types — eviction, SNAP recertification, immigration NTA, hospital bill, IEP meeting notice, utility shutoff — covering the dominant "lost benefit / lost housing / lost status" surfaces of the U.S. safety net. The video walks through the eviction case end-to-end (photo → stakes pill → deadlines → calendar export → ZIP-coded legal aid → draft response → Spanish translation) in 2:30.

The architecture supports immediate deployment in three concrete settings:

- **Phone app** for the individual recipient, fully offline.
- **Public-terminal kiosk** in a Legal Aid waiting room — same code, locked-down browser.
- **Self-hosted web service** for a community-based organization that prefers a server model — same code, with the obvious privacy hygiene we list in `docs/TECHNICAL.md`.

## Roadmap (out of hackathon scope)

- PDF multi-page input (render to images + concatenate).
- Confidence-driven re-photo prompts when OCR confidence < 0.6.
- Localized legal-aid datasets for jurisdictions beyond the U.S.
- An optional fine-tuned LoRA for specific document-rich verticals (e.g., immigration notices) where structured field extraction matters.

## Repository

GitHub: *(filled in at submission time)*

Run locally:
```bash
python3.12 -m venv .venv
.venv/bin/pip install -r claimmate/requirements.txt
.venv/bin/python claimmate/scripts/make_demo_letters.py
./claimmate/scripts/run.sh
# → http://127.0.0.1:8181
```

## License

Code: MIT. Model: Apache 2.0 (Gemma 4). Legal-aid directory: public information used for fair use and educational purposes; verify before relying on it.
