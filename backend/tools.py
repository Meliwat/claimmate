"""Function-calling tools for ClaimMate. All offline; data is bundled."""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# ---------- legal aid lookup ----------

# A US state-to-orgs map. Loaded once.
_LEGAL_AID_CACHE: dict[str, Any] | None = None


def _load_legal_aid() -> dict[str, Any]:
    global _LEGAL_AID_CACHE
    if _LEGAL_AID_CACHE is None:
        with open(DATA_DIR / "legal_aid.json", encoding="utf-8") as f:
            _LEGAL_AID_CACHE = json.load(f)
    return _LEGAL_AID_CACHE


# Rough ZIP → state. Covers the first digit prefix bands.
# Source: USPS public ZIP code ranges. Approximation good enough for routing.
_ZIP_BANDS: list[tuple[int, int, str]] = [
    (1000, 2799, "MA"),  # 010-027 actually MA/RI/NH
    (2800, 2999, "RI"),
    (3000, 3899, "NH"),  # actually mixed VT/NH/ME
    (3900, 4999, "ME"),
    (5000, 5999, "VT"),
    (6000, 6999, "CT"),
    (7000, 8999, "NJ"),
    (10000, 14999, "NY"),
    (15000, 19699, "PA"),
    (19700, 19999, "DE"),
    (20000, 20599, "DC"),
    (20600, 21999, "MD"),
    (22000, 24699, "VA"),
    (24700, 26999, "WV"),
    (27000, 28999, "NC"),
    (29000, 29999, "SC"),
    (30000, 31999, "GA"),
    (32000, 34999, "FL"),
    (35000, 36999, "AL"),
    (37000, 38599, "TN"),
    (38600, 39799, "MS"),
    (40000, 42799, "KY"),
    (43000, 45999, "OH"),
    (46000, 47999, "IN"),
    (48000, 49999, "MI"),
    (50000, 52999, "IA"),
    (53000, 54999, "WI"),
    (55000, 56799, "MN"),
    (57000, 57799, "SD"),
    (58000, 58899, "ND"),
    (59000, 59999, "MT"),
    (60000, 62999, "IL"),
    (63000, 65999, "MO"),
    (66000, 67999, "KS"),
    (68000, 69999, "NE"),
    (70000, 71499, "LA"),
    (71600, 72999, "AR"),
    (73000, 74999, "OK"),
    (75000, 79999, "TX"),
    (80000, 81999, "CO"),
    (82000, 83199, "WY"),
    (83200, 83899, "ID"),
    (84000, 84799, "UT"),
    (85000, 86599, "AZ"),
    (87000, 88499, "NM"),
    (88900, 89899, "NV"),
    (90000, 96199, "CA"),
    (96700, 96899, "HI"),
    (97000, 97999, "OR"),
    (98000, 99499, "WA"),
    (99500, 99999, "AK"),
]


def zip_to_state(zip_code: str) -> str | None:
    """Best-effort ZIP-to-state via prefix bands."""
    digits = "".join(ch for ch in zip_code if ch.isdigit())[:5]
    if len(digits) < 3:
        return None
    n = int(digits.ljust(5, "0"))
    for lo, hi, state in _ZIP_BANDS:
        if lo <= n <= hi:
            return state
    return None


_ISSUE_TO_SERVICES: dict[str, list[str]] = {
    "eviction_notice": ["housing", "eviction"],
    "court_summons": ["civil_court", "family"],
    "immigration_notice": ["immigration"],
    "benefits_notice": ["public_benefits", "snap", "medicaid"],
    "medical_bill": ["consumer_debt", "public_benefits"],
    "school_form": ["education"],
    "utility_shutoff": ["consumer_debt", "public_benefits"],
    "tax_notice": ["consumer_debt"],
    "other": [],
}


def find_legal_aid(zip_code: str, doc_type: str = "other", limit: int = 5) -> list[dict]:
    """Return legal aid orgs matched to state + issue type."""
    data = _load_legal_aid()
    state = zip_to_state(zip_code) or ""
    wanted_services = set(_ISSUE_TO_SERVICES.get(doc_type, []))

    orgs = data.get("orgs", [])
    scored: list[tuple[int, dict]] = []
    for org in orgs:
        score = 0
        if state and state in org.get("states", []):
            score += 100
        if not org.get("states"):  # national org
            score += 10
        if wanted_services and wanted_services.intersection(org.get("services", [])):
            score += 50
        if score > 0:
            scored.append((score, org))

    scored.sort(key=lambda x: -x[0])
    return [o for _, o in scored[:limit]]


# ---------- ICS calendar export ----------

def _ics_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def _ics_dt(date_str: str) -> str | None:
    """Convert YYYY-MM-DD to YYYYMMDD for ICS DATE values."""
    try:
        d = datetime.fromisoformat(date_str[:10])
        return d.strftime("%Y%m%d")
    except (ValueError, IndexError):
        return None


def export_calendar(deadlines: list[dict], doc_type: str = "letter") -> str:
    """Generate a valid ICS file string from deadline objects."""
    now = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ClaimMate//Gemma4//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    for i, d in enumerate(deadlines):
        date = d.get("date", "")
        what = d.get("what", "Deadline")
        consequence = d.get("consequence_if_missed", "")
        dtstart = _ics_dt(date)
        if not dtstart:
            continue
        dtend_obj = datetime.strptime(dtstart, "%Y%m%d") + timedelta(days=1)
        dtend = dtend_obj.strftime("%Y%m%d")
        # Alarm 1 day prior
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:claimmate-{now}-{i}@local",
            f"DTSTAMP:{now}",
            f"DTSTART;VALUE=DATE:{dtstart}",
            f"DTEND;VALUE=DATE:{dtend}",
            f"SUMMARY:{_ics_escape(what)}",
            f"DESCRIPTION:{_ics_escape(f'If missed: {consequence}')}",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-P1D",
            f"DESCRIPTION:{_ics_escape(what)} tomorrow",
            "END:VALARM",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


# ---------- Tool-call parsing ----------

_TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)


def parse_tool_call(text: str) -> dict | None:
    """Parse a Gemma 4 tool_call block. Returns {name, arguments} or None."""
    m = _TOOL_CALL_RE.search(text)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None
