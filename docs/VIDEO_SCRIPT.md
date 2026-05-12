# ClaimMate — Video Submission Script

**Target length:** 2:30 (Kaggle hackathon brief recommends "short").
**Style:** Screen-capture of the running app, with a calm voiceover.
**Recording:** macOS QuickTime → File → New Screen Recording → Selection on the browser window at 1280×800. Voiceover recorded in QuickTime audio.
**Music:** Optional, low-volume instrumental from `archive.org`'s Free Music Archive (CC-BY). Cut if music distracts.

---

## Scene 1 — The problem (0:00 – 0:25)

**On screen:** Static title card (`docs/cover.png`). Then a stack of three sample letters (`samples/eviction.png`, `samples/nta.png`, `samples/medical.png`) crossfading.

**Voiceover:**

> Every year, millions of Americans lose their housing, their benefits, or their legal status because they couldn't read a letter. Eviction notices, immigration hearings, Medicaid recertifications — these are all written at a college reading level, and one in five Americans speaks a language at home that isn't English.

*(0:08)*

> Cloud AI sounds like the answer until you remember that these letters contain Social Security numbers, A-numbers, and case-deciding admissions. Privacy isn't a nice-to-have — it's the only way this works.

*(0:20)*

> This is ClaimMate. It runs on Gemma 4, on the device, offline.

---

## Scene 2 — Live demo, the core flow (0:25 – 1:30)

**On screen:** Browser window with ClaimMate at `http://127.0.0.1:8181`. Show the landing page briefly — model status pill says `ready`.

**Voiceover (0:25):**

> Here's how it works. You photograph a letter — let's say a 10-day eviction notice in Brooklyn.

**Action:** Click the "Eviction notice (NYC)" sample tile. The image appears in the left panel; the right panel shows the spinner with "Reading your letter…".

**Voiceover (0:35):**

> Gemma 4 reads the photograph end-to-end. Vision encoder and language model, fused — there's no separate OCR step. Total time, about twelve seconds on my laptop.

*(Pause while the analysis loads — in the final video, speed this up 2× if it takes longer than 12 s.)*

**Action:** Results card appears. Pan slowly down through it.

**Voiceover (0:50):**

> One-line summary. Two-sentence plain-English explanation at a sixth-grade reading level. The agency, the date, the case number, the language of the letter.

*(Pause on the stakes pill.)*

**Voiceover (1:00):**

> A stakes pill — this one says "Act now." We're not just summarizing — we're triaging.

*(Scroll to deadlines.)*

**Voiceover (1:08):**

> Every deadline ClaimMate found, with what happens if it's missed. One tap exports them to your calendar as an ICS file with a one-day-ahead reminder.

**Action:** Click "Add all to my calendar" — show the download.

*(Scroll to actions.)*

**Voiceover (1:20):**

> A specific, ordered checklist of next steps for this letter — not a generic "consult a lawyer" platitude.

---

## Scene 3 — Function calling: legal aid + draft + translate (1:30 – 2:10)

**Action:** Type a ZIP code (`11233`) into the legal-help input. Click "Find free legal help near me."

**Voiceover (1:30):**

> Tap your ZIP code and ClaimMate uses Gemma 4's function calling to look up free legal aid near you — from an offline directory of Legal Services Corporation grantees. No API call. No network.

*(Show the results — Legal Aid Society of NYC, Legal Services NYC, etc.)*

**Action:** Scroll down to "Draft a response." Type: `I was in the hospital and just got this. I can pay $700 this week.` Click "Draft my response."

**Voiceover (1:48):**

> Tell ClaimMate your situation in your own words. It drafts a short, respectful letter you can send. Notice what it doesn't do — it doesn't make legal arguments, doesn't admit fault. It asks for help.

*(Show the drafted letter appearing.)*

**Action:** Click "Español" in the translate row.

**Voiceover (2:00):**

> And one tap — the whole explanation, in Spanish, Vietnamese, Chinese, Haitian Creole, or Arabic. Translation of the plain-language explanation, not of the legal document — because translating a legal document character-by-character creates legal-effect ambiguity, but translating an explanation is unambiguously a comprehension aid.

---

## Scene 4 — Close (2:10 – 2:30)

**On screen:** Pull up a terminal showing `tcpdump -i en0` or `Activity Monitor → Network` with the ClaimMate browser window beside it. Show **zero network activity** during a fresh analysis.

**Voiceover (2:10):**

> Nothing left this device during any of that. That's why this works on a $200 Android in a clinic waiting room with no signal. That's why a Legal Aid office can deploy it without a privacy review.

**On screen:** ClaimMate logo + GitHub URL + the words **"Built on Gemma 4 · Apache 2.0 · Runs offline."**

**Voiceover (2:22):**

> ClaimMate. Built on Gemma 4. The code is open source. Thanks.

---

## Recording checklist

- [ ] Model loaded (`/api/health` reports `ready`) before recording starts.
- [ ] Browser window sized to 1280×800 with the dev tools closed.
- [ ] Clear the browser cache between takes so the sample tiles look fresh.
- [ ] Disable system notifications (Do Not Disturb).
- [ ] Test the microphone level — voiceover should be at –12 dB peaks.
- [ ] Have the terminal pre-positioned for Scene 4 so the cut to it is fast.
- [ ] Export at 1080p H.264, < 100 MB to fit Kaggle's video upload.
- [ ] Caption file (.vtt) for accessibility — generate one from the script above.

## Backup talking points (if you re-record)

- "ClaimMate is one workflow done well, not a chatbot."
- "Gemma 4's three killer features for this build: multimodal vision in a 4B model, native function calling, Apache 2.0."
- "The whole frontend is one HTML file and 350 lines of vanilla JS — no build step. That's deliberate. Community organizations should be able to run this."
