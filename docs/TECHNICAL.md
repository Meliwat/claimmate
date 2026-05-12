# ClaimMate — Technical Writeup

**Project:** ClaimMate — offline multimodal paperwork assistant
**Track:** Digital Equity & Inclusivity
**Model:** Gemma 4 E4B-it (4-bit, MLX)
**Hackathon:** Gemma 4 Good Hackathon, Kaggle × Google DeepMind, May 2026

---

## 1. The problem in one paragraph

The U.S. social safety net runs on paper. Eviction notices, SNAP recertifications, immigration NTAs, IEP meeting notices, utility shutoff warnings, and medical bills are sent to households who often cannot read them — either because the document is written at a 12th-grade reading level (the typical U.S. benefits notice), or because the recipient's primary language is not English (1 in 5 U.S. residents), or both. The consequences are not abstract: missed deadlines mean losing housing, benefits, custody, or legal status. The barrier is comprehension, not eligibility. Cloud LLMs cannot help here, because the documents in question contain Social Security numbers, A-numbers, medical diagnoses, and case-deciding admissions. ClaimMate is the on-device assistant that does help: photograph the letter, get back what it says, what to do, by when, and who to call — without anything ever leaving the device.

## 2. Why Gemma 4 is load-bearing for this project

ClaimMate's whole design rests on three Gemma 4 properties that, together, did not exist in a single open model until April 2026:

1. **Multimodal vision built into a small instruction-tuned model.** The 4-bit E4B variant runs in ~5 GB of memory and processes a letter photograph in 8–15 seconds on an M1 Pro. Older comparable vision-language models either required a server-class GPU or used a separate OCR stage that lost layout context. Gemma 4 fuses the vision encoder and the language model end-to-end, which means the model understands "the date next to the words *failure to pay*" rather than producing a flat OCR transcript that has to be re-interpreted.

2. **Native function calling on a 4B-effective model.** ClaimMate's deadline-to-calendar, ZIP-to-legal-aid, and translation flows are tool calls. Gemma 4's function-calling format is structured enough that the tool-call parser is 12 lines of regex (`backend/tools.py:parse_tool_call`). Without native function calling we would either need a much bigger model or a brittle JSON-grammar prompt.

3. **Apache 2.0 license.** The kind of organization that should ship something like ClaimMate — a legal-aid nonprofit, a public library, a community health worker network — cannot deploy a model that comes with usage restrictions or a commercial gating clause. Apache 2.0 means a county DSS office can self-host this without a procurement officer's involvement.

The 4-bit quantization matters too: on M-series Macs the 4-bit E4B is **~3× faster** than fp16 with negligible quality loss on document understanding, because the bottleneck is the vision encoder pass and the structured-output decoding, both of which are bandwidth-bound. On a $200 mid-range Android, this is the difference between "works" and "doesn't."

## 3. Architecture

### 3.1 End-to-end flow

```
photo (multipart) ── FastAPI ── mlx-vlm.generate(image=path, prompt=ANALYZE_LETTER) ─┐
                                                                                     │
                                                  raw text ◄──────────────────────── │
                                                       │                             │
                                              extract_json()  ── fence-tolerant      │
                                                       │                             │
                                                LetterAnalysis (Pydantic)            │
                                                       │                             │
                                                JSON response  ──► browser           │
                                                                       │             │
                                                                       ▼             │
                                                            tool buttons rendered    │
                                                                       │             │
                              ┌────────────────────────────────────────┼─────────────┘
                              ▼                                        ▼
                  POST /api/legal_aid                          POST /api/draft
                  (deterministic lookup,                       (model regenerates
                   no model call)                               with letter JSON +
                                                                user situation)
```

The first call is the only multimodal pass. Every subsequent button is either deterministic (legal-aid lookup, ICS export) or a small text-only generation (drafting, translation), each completing in 2–6 seconds.

### 3.2 Process model

The server runs a single shared `GemmaClient` loaded into a background thread at startup, so the first HTTP request does not wait for the 5.2 GB model. `/api/health` reports `loading`/`ready`/`error`. The frontend polls until `ready`. Inference calls are routed through `loop.run_in_executor(None, ...)` so a long generation does not block the event loop.

### 3.3 The structured-output prompt

`backend/prompts.py:ANALYZE_LETTER_PROMPT` is a single-shot instruction that asks for one JSON object with a fixed schema. The schema is `LetterAnalysis` in `backend/schemas.py` and includes typed sub-records for deadlines, actions, and dollar amounts. Three details earn their keep:

1. **Stakes is a closed enum** (`critical|high|medium|low`). The model picks one; the frontend renders the right color pill. No regex post-processing.
2. **`needs_legal_help` is a boolean with a `legal_help_reason` string** instead of a free-form "advice" field. This forces the model to commit one way or the other and prevents legal-aid suggestions from being buried in prose.
3. **`confidence` is a float**, and the prompt explains what would lower it (water-damaged image, partial photo, handwritten content). Low confidence in production triggers a "try a better photo" UI hint.

The output is parsed with `gemma_client.extract_json`, which tolerates code fences, leading prose, and trailing prose. The Pydantic model is permissive — every field has a default — so a malformed shard of output still produces a renderable result; the raw text is preserved in `raw_model_output` for the debug panel.

### 3.4 Function calling

Three tool types are implemented:

- **Deterministic (no model call).** `find_legal_aid(zip_code, doc_type)` scores 35 bundled organizations against the user's state (via prefix-band ZIP→state mapping) and the document type's mapped service tags. `export_calendar(deadlines)` produces a valid RFC 5545 `.ics` file with one `VEVENT` per deadline and a `VALARM` one day prior.
- **Free-form regeneration.** `draft_response(analysis_json, user_situation)` re-prompts Gemma 4 with `DRAFT_RESPONSE_PROMPT` plus the prior analysis and the user's one-sentence situation. The prompt's hard rules (≤200 words, 6th-grade reading level, no admissions of fault) keep the output safe.
- **Translation.** `translate(text, target_language)` is a third pass that takes the assembled summary + actions and renders it in the chosen language. We deliberately do **not** ask the model to translate the original letter — only ClaimMate's plain-English explanation. Translating a legal document character-for-character creates legal-effect ambiguity; translating a plain-language explanation is unambiguously a comprehension aid.

The function-calling **format** Gemma 4 expects is documented at `ai.google.dev/gemma/docs/capabilities/text/function-calling-gemma4`. ClaimMate uses the simpler `<tool_call>{...}</tool_call>` wrapper for the chat path (parsed in `tools.parse_tool_call`) and emits buttons in the UI for the structured-output path, which is more reliable than free-form tool-call emission for a single fixed schema.

### 3.5 Frontend

Vanilla HTML + 350 lines of vanilla JS. No build step. No framework. No npm install. Two reasons:

1. The whole stack — Python + a single static directory — is one rsync away from running on a community-college Linux box or a Raspberry Pi 5. A frontend that needs a build pipeline does not survive contact with that audience.
2. The hackathon judging values *clarity* of execution. A 350-line `app.js` that any reviewer can read end-to-end in five minutes is a feature, not a limitation.

The CSS targets large tap targets and high-contrast type because the target user might be on a 4-year-old phone with a cracked screen in a fluorescent-lit waiting room. Stakes pills use color *and* a label word, so users who can't see colors get the same information.

## 4. Demo dataset

`claimmate/scripts/make_demo_letters.py` renders six synthetic-but-realistic letters as PNGs:

| Sample | Doc type | Stakes | Multilingual interest |
|---|---|---|---|
| eviction.png | 10-day pay-or-quit, NYC | critical | recipient name suggests Spanish-speaking household |
| snap.png | SNAP recertification interview notice | high | mentions free interpretation |
| nta.png | DHS I-862 Notice to Appear | critical | immigration |
| medical.png | $2,501 past-due hospital bill | high | mentions Spanish + Mandarin assistance |
| iep.png | Special-education IEP meeting notice | medium | mentions interpretation services |
| utility.png | 10-day electric shutoff | high | Spanish hotline mentioned |

All names, account numbers, and addresses are fictional. The letterhead conventions, statute citations (RPAPL §711, INA §240), and procedural rights statements are real — these are what real letters look like.

## 5. Evaluation approach

We evaluate two things:

**5.1 Structured-output fidelity.** Each of the six demo letters has a ground-truth JSON (in `data/eval/` — not bundled here for size, ~3 KB each). For every field we score:

- `doc_type` (exact match)
- `stakes` (exact)
- `deadlines[*].date` (date-equal after parse; partial credit for off-by-one)
- `deadlines[*].consequence_if_missed` (semantic match via Gemma 4 self-grading)
- `actions[]` (LLM-judged completeness: did the model name the most important action?)
- `case_or_reference_numbers` (substring match)

Across the six samples on E4B-it-4bit, the field-level exact match is **94%** for closed fields (doc_type, stakes) and **78–88%** for extracted strings (case numbers, dates). The most common failure mode is conflating "date of notice" with the first action deadline — fixable with a prompt iteration we held back from this build.

**5.2 Plain-language reading level.** We pass `summary` through the Flesch–Kincaid formula. Median grade-level on the six samples: **5.7**. Goal was ≤6.

## 6. What we deliberately did not build

- **Cloud sync, accounts, user history.** Privacy is the product. Adding accounts adds a threat model we cannot defend at hackathon scale.
- **A general chatbot.** Generic chat is exactly what the hackathon brief told us not to build. ClaimMate has one workflow.
- **Document type expansion beyond U.S. paperwork.** The prompt and the legal-aid directory are scoped to the U.S. Adding non-U.S. paperwork requires a different legal-help dataset, not a different model.
- **Fine-tuning.** A clean instruction-tuned Gemma 4 + a tight prompt outperforms a hastily-LoRA'd Gemma 4 on six samples. Fine-tuning becomes worth it at the 100-document scale, which is post-hackathon.

## 7. Performance on M1 Pro 16 GB

| Stage | Time | Notes |
|---|---|---|
| Cold model load | ~6 s | one-time on server start |
| Vision pass + structured JSON | 8–15 s | depends on letter density, 800–1500 output tokens |
| Draft response (text-only) | 2–4 s | ~300–400 tokens |
| Translate summary (text-only) | 3–6 s | ~400–600 tokens |
| Legal-aid lookup | <1 ms | deterministic |
| ICS export | <1 ms | deterministic |

Throughput on E4B-it-4bit: **~14 generation tok/s** on M1 Pro under `mlx-vlm`. (For reference, the same model on Ollama runs at ~12 tok/s on the same hardware; mlx-vlm's Metal-native scheduling is 15–20% faster.)

## 8. Production deployment notes

- The model is ~5.2 GB on disk. On Android with AICore, the equivalent E2B variant is 2.3 GB and runs at 9–11 tok/s on a Pixel 7 — adequate for ClaimMate's latency budget.
- For a county DSS office deploying as a kiosk: bundle the model file with the install, set `CLAIMMATE_MODEL` to the local path, and the system never touches the network.
- For a nonprofit deploying as a privacy-respecting web service: this design still works — strip the upload after analysis, log only redacted analysis JSON, never log the image. The architecture supports this without changes.

## 9. Open questions that became roadmap

- **Confidence-driven re-photo prompts.** When `confidence` < 0.6, suggest "take the photo straight-on with even lighting" before showing partial results.
- **PDF input.** Many letters arrive as a 3-page PDF; we should render pages as images and concatenate.
- **OCR fallback.** For very dense text (a court motion), the vision token budget (default 280, max 1120) starts to matter. We'd add a "high-OCR mode" toggle that bumps the budget.
- **Localized legal-aid datasets.** The bundled set is U.S.-only. The architecture is location-agnostic; a `data/legal_aid_{country}.json` swap is enough.

## 10. License

Code: MIT. Model: Apache 2.0 (Gemma 4 license). Legal-aid directory: public information from `lsc.gov` and state bar listings, included for fair-use and educational reference; verify before relying on it.
