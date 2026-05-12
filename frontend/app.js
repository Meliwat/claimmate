// ClaimMate frontend. Pure vanilla JS for a small, fast, framework-free bundle.

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

const SAMPLES = [
  {
    title: "Eviction notice (NYC)",
    sub: "high stakes, 10-day deadline",
    path: "/static/samples/eviction.png",
  },
  {
    title: "SNAP recertification",
    sub: "benefits, 30-day deadline",
    path: "/static/samples/snap.png",
  },
  {
    title: "Immigration NTA",
    sub: "court hearing notice",
    path: "/static/samples/nta.png",
  },
  {
    title: "Medical bill",
    sub: "with payment plan option",
    path: "/static/samples/medical.png",
  },
  {
    title: "School IEP meeting",
    sub: "special education notice",
    path: "/static/samples/iep.png",
  },
  {
    title: "Utility shutoff",
    sub: "10-day disconnection notice",
    path: "/static/samples/utility.png",
  },
];

let currentAnalysis = null;
let currentRawText = "";
let currentPerf = null;

// -------- boot --------

window.addEventListener("DOMContentLoaded", () => {
  renderSamples();
  setupDropzone();
  pollHealth();
});

function renderSamples() {
  const grid = $("#sample-grid");
  grid.innerHTML = "";
  for (const s of SAMPLES) {
    const btn = document.createElement("button");
    btn.className = "sample";
    btn.innerHTML = `<div class="sample-title">${s.title}</div><div>${s.sub}</div>`;
    btn.addEventListener("click", () => loadSample(s.path));
    grid.appendChild(btn);
  }
}

async function loadSample(url) {
  const res = await fetch(url);
  if (!res.ok) {
    alert("Sample not bundled in this build. Upload your own image to try.");
    return;
  }
  const blob = await res.blob();
  const filename = url.split("/").pop();
  const file = new File([blob], filename, { type: blob.type });
  handleFile(file);
}

// -------- health polling --------

async function pollHealth() {
  while (true) {
    try {
      const r = await fetch("/api/health");
      const j = await r.json();
      const el = $("#model-status");
      if (j.status === "ready") {
        el.textContent = `model: ${j.model_id.split("/").pop()} • ready`;
        el.style.color = "var(--accent)";
        return;
      } else if (j.status === "error") {
        el.textContent = `model: error — ${j.info.error || "unknown"}`;
        el.style.color = "var(--crit)";
        return;
      } else {
        el.textContent = `model: ${j.status}…`;
      }
    } catch (e) {
      $("#model-status").textContent = "model: server not reachable";
    }
    await new Promise((r) => setTimeout(r, 1500));
  }
}

// -------- dropzone --------

function setupDropzone() {
  const drop = $("#drop");
  const input = $("#file-input");
  const clearBtn = $("#clear-btn");

  input.addEventListener("change", (e) => {
    const f = e.target.files[0];
    if (f) handleFile(f);
  });

  ["dragenter", "dragover"].forEach((ev) =>
    drop.addEventListener(ev, (e) => {
      e.preventDefault();
      drop.classList.add("drag");
    })
  );
  ["dragleave", "drop"].forEach((ev) =>
    drop.addEventListener(ev, (e) => {
      e.preventDefault();
      drop.classList.remove("drag");
    })
  );
  drop.addEventListener("drop", (e) => {
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  });

  clearBtn.addEventListener("click", () => {
    $("#preview").classList.add("hidden");
    $("#drop").classList.remove("hidden");
    $("#welcome").classList.remove("hidden");
    $("#result").classList.add("hidden");
    $("#working").classList.add("hidden");
    input.value = "";
    currentAnalysis = null;
  });
}

function handleFile(file) {
  // show preview
  const url = URL.createObjectURL(file);
  $("#preview-img").src = url;
  $("#preview").classList.remove("hidden");
  $("#drop").classList.add("hidden");
  $("#welcome").classList.add("hidden");
  $("#result").classList.add("hidden");
  $("#working").classList.remove("hidden");
  $("#working-sub").textContent = "Vision pass on Gemma 4 (this runs locally on your device).";

  // upload
  const fd = new FormData();
  fd.append("file", file);
  fetch("/api/analyze", { method: "POST", body: fd })
    .then((r) => {
      if (!r.ok) return r.text().then((t) => Promise.reject(t));
      return r.json();
    })
    .then(renderResult)
    .catch((err) => {
      $("#working").classList.add("hidden");
      $("#result").classList.remove("hidden");
      $("#result").innerHTML = `<div class="card"><div class="card-title">Could not analyze</div><pre style="white-space:pre-wrap; font-size:13px">${escapeHtml(String(err))}</pre></div>`;
    });
}

// -------- result rendering --------

function escapeHtml(s) {
  if (s == null) return "";
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function fmtDate(s) {
  if (!s) return "—";
  try {
    const d = new Date(s + (s.length === 10 ? "T00:00:00" : ""));
    if (Number.isNaN(d.getTime())) return s;
    return d.toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
  } catch {
    return s;
  }
}

function daysUntil(s) {
  try {
    const d = new Date(s + "T00:00:00");
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    return Math.round((d - today) / 86400000);
  } catch {
    return null;
  }
}

function renderResult(payload) {
  currentAnalysis = payload.analysis;
  currentRawText = payload.raw_model_output;
  currentPerf = payload.perf;

  $("#working").classList.add("hidden");
  const tpl = $("#result-template").content.cloneNode(true);
  const root = $("#result");
  root.innerHTML = "";
  root.appendChild(tpl);
  root.classList.remove("hidden");

  const a = currentAnalysis;

  // stakes
  const pill = $("[data-stakes-pill]", root);
  pill.textContent = a.stakes === "critical" ? "Act now" : a.stakes === "high" ? "Time sensitive" : a.stakes === "medium" ? "Worth attention" : "Informational";
  pill.classList.add(a.stakes || "medium");
  $("[data-doc-type]", root).textContent = (a.doc_type || "letter").replaceAll("_", " ");

  $("[data-one-line]", root).textContent = a.one_line || "—";
  $("[data-summary]", root).textContent = a.summary || "—";

  $("[data-sender]", root).textContent = a.sender || "—";
  $("[data-issued]", root).textContent = fmtDate(a.issued_date);
  $("[data-refs]", root).textContent = (a.case_or_reference_numbers || []).join(", ") || "—";
  $("[data-lang]", root).textContent = (a.language_of_letter || "en").toUpperCase();

  // deadlines
  const deadlines = a.deadlines || [];
  if (deadlines.length) {
    const card = $("[data-deadlines-card]", root);
    card.classList.remove("hidden");
    const list = $("[data-deadlines-list]", card);
    for (const d of deadlines) {
      const row = document.createElement("div");
      row.className = "deadline-row";
      const days = daysUntil(d.date);
      const soonCls = days != null && days <= 14 ? "deadline-soon" : "";
      row.innerHTML = `
        <div class="deadline-date ${soonCls}">${fmtDate(d.date)}${
          days != null ? ` <span style="font-weight:400;color:var(--ink-3)">(${days >= 0 ? "in " + days + "d" : Math.abs(days) + "d ago"})</span>` : ""
        }</div>
        <div>
          <div class="deadline-what">${escapeHtml(d.what)}</div>
          ${d.consequence_if_missed ? `<div class="deadline-consequence">If missed: ${escapeHtml(d.consequence_if_missed)}</div>` : ""}
        </div>`;
      list.appendChild(row);
    }
    $("[data-export-cal]", card).addEventListener("click", () => exportCalendar(deadlines, a.doc_type));
  }

  // actions
  const actions = a.actions || [];
  if (actions.length) {
    const card = $("[data-actions-card]", root);
    card.classList.remove("hidden");
    const list = $("[data-actions-list]", card);
    for (const act of actions) {
      const li = document.createElement("li");
      li.innerHTML = `<b>${escapeHtml(act.do_this)}</b>${act.why ? `<div class="action-why">${escapeHtml(act.why)}</div>` : ""}`;
      list.appendChild(li);
    }
  }

  // legal aid
  if (a.needs_legal_help) {
    const card = $("[data-legal-card]", root);
    card.classList.remove("hidden");
    $("[data-legal-reason]", card).textContent = a.legal_help_reason || "";
    $("[data-find-legal]", card).addEventListener("click", () => findLegalAid(a.doc_type, $("#zip-input").value, $("[data-legal-results]", card)));
  }

  // draft
  const draftCard = $("[data-draft-card]", root);
  $("[data-draft-btn]", draftCard).addEventListener("click", () => draftResponse($("[data-draft-input]", draftCard).value, $("[data-draft-output]", draftCard)));

  // translate
  const trCard = $("[data-translate-card]", root);
  $$("[data-lang-btn]", trCard).forEach((b) =>
    b.addEventListener("click", () => translateSummary(b.dataset.langBtn, $("[data-translate-output]", trCard)))
  );

  // raw + perf
  $("[data-raw]", root).textContent = currentRawText;
  $("[data-perf]", root).textContent = `wall=${currentPerf.wall_s}s • generated ${currentPerf.generation_tokens} tokens at ${currentPerf.generation_tps} tok/s • prompt ${currentPerf.prompt_tokens} tokens`;
}

// -------- tool actions --------

async function exportCalendar(deadlines, doc_type) {
  const r = await fetch("/api/calendar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ deadlines, doc_type }),
  });
  const blob = await r.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "claimmate-deadlines.ics";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

async function findLegalAid(doc_type, zip, target) {
  target.innerHTML = `<div style="color:var(--ink-3); font-size:13px">Looking up...</div>`;
  if (!zip || zip.length < 3) {
    target.innerHTML = `<div style="color:var(--warn); font-size:13px">Enter your 5-digit ZIP code.</div>`;
    return;
  }
  const r = await fetch("/api/legal_aid", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ zip_code: zip, doc_type }),
  });
  const j = await r.json();
  if (!j.orgs || !j.orgs.length) {
    target.innerHTML = `<div style="color:var(--ink-3); font-size:13px">No matches found for ${escapeHtml(zip)}.</div>`;
    return;
  }
  target.innerHTML = `<div style="font-size:13px; color:var(--ink-3); margin-bottom:8px;">Showing results for state: <b>${escapeHtml(j.state || "—")}</b></div>` +
    j.orgs.map((o) => `
      <div class="legal-org">
        <div class="legal-org-name">${escapeHtml(o.name)}</div>
        <div class="legal-org-meta">
          ${o.phone ? `📞 <a href="tel:${escapeHtml(o.phone)}">${escapeHtml(o.phone)}</a> &nbsp;` : ""}
          ${o.website ? `🔗 <a href="${escapeHtml(o.website)}" target="_blank" rel="noopener">${escapeHtml(o.website.replace(/^https?:\/\//, ""))}</a>` : ""}
        </div>
        ${o.notes ? `<div class="legal-org-meta">${escapeHtml(o.notes)}</div>` : ""}
      </div>`).join("");
}

async function draftResponse(situation, target) {
  if (!currentAnalysis) return;
  if (!situation || situation.trim().length < 3) {
    target.classList.remove("hidden");
    target.textContent = "Tell ClaimMate a sentence or two about your situation, then try again.";
    return;
  }
  target.classList.remove("hidden");
  target.textContent = "Drafting...";
  const r = await fetch("/api/draft", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ analysis: currentAnalysis, user_situation: situation }),
  });
  if (!r.ok) {
    target.textContent = "Could not draft: " + (await r.text());
    return;
  }
  const j = await r.json();
  target.textContent = j.letter;
}

async function translateSummary(lang, target) {
  if (!currentAnalysis) return;
  target.classList.remove("hidden");
  target.textContent = `Translating to ${lang}...`;
  const body = `${currentAnalysis.one_line}\n\n${currentAnalysis.summary}\n\nWhat to do next:\n${(currentAnalysis.actions || []).map((a, i) => `${i + 1}. ${a.do_this}`).join("\n")}`;
  const r = await fetch("/api/translate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: body, target_language: lang }),
  });
  if (!r.ok) {
    target.textContent = "Could not translate: " + (await r.text());
    return;
  }
  const j = await r.json();
  target.textContent = j.translation;
}
