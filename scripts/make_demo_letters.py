"""Generate synthetic but realistic demo letter PNGs for ClaimMate.

All names, addresses, case numbers are fictional.
Run: .venv/bin/python claimmate/scripts/make_demo_letters.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontend" / "samples"
OUT.mkdir(parents=True, exist_ok=True)

PAGE_W, PAGE_H = 1240, 1750
MARGIN = 110
CONTENT_W = PAGE_W - 2 * MARGIN


def _try_font(candidates: list[str], size: int):
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


SERIF_PATHS = [
    "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/Library/Fonts/Times New Roman.ttf",
]
SANS_PATHS = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/Library/Fonts/Arial Bold.ttf",
]
MONO_PATHS = [
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Monaco.dfont",
]


def wrap_to_width(text: str, font, draw: ImageDraw.ImageDraw, max_px: int) -> list[str]:
    """Greedy word-wrap based on actual pixel width."""
    if not text.strip():
        return [""]
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        candidate = (cur + " " + w).strip() if cur else w
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_px:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_letter(
    filename: str,
    header_lines: list[str],
    body: str,
    footer_lines: list[str],
    stamp: str | None = None,
    bg_tint: tuple[int, int, int] = (253, 251, 244),
) -> Path:
    img = Image.new("RGB", (PAGE_W, PAGE_H), bg_tint)
    d = ImageDraw.Draw(img)

    f_brand = _try_font(SANS_PATHS, 30)
    f_brand_sub = _try_font(SERIF_PATHS, 18)
    f_body = _try_font(SERIF_PATHS, 22)
    f_section = _try_font(SANS_PATHS, 22)
    f_mono = _try_font(MONO_PATHS, 19)
    f_footer = _try_font(SERIF_PATHS, 15)
    f_stamp = _try_font(SANS_PATHS, 30)

    # Header / letterhead
    y = MARGIN
    for i, line in enumerate(header_lines):
        font = f_brand if i == 0 else f_brand_sub
        d.text((MARGIN, y), line, fill=(20, 20, 20), font=font)
        bbox = d.textbbox((MARGIN, y), line, font=font)
        y = bbox[3] + (6 if i == 0 else 2)

    y += 16
    d.line([(MARGIN, y), (PAGE_W - MARGIN, y)], fill=(120, 120, 120), width=2)
    y += 28

    # Stamp (drawn first so body text doesn't overlap it — body content avoids that band)
    stamp_box = None
    if stamp:
        bbox = d.textbbox((0, 0), stamp, font=f_stamp)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pad = 14
        sw, sh = tw + pad * 2, th + pad * 2
        # Place top-right, below header
        x0 = PAGE_W - MARGIN - sw
        y0 = y - 4
        stamp_box = (x0, y0, x0 + sw, y0 + sh)
        d.rectangle(stamp_box, outline=(180, 30, 30), width=4)
        d.text((x0 + pad, y0 + pad - 4), stamp, fill=(180, 30, 30), font=f_stamp)
        y = stamp_box[3] + 24  # push body below stamp

    # Body
    body_max = CONTENT_W
    line_gap_body = 8
    line_gap_section = 12
    para_gap = 18

    for paragraph in body.strip().split("\n\n"):
        paragraph = paragraph.rstrip()
        if not paragraph:
            continue

        if paragraph.startswith("## "):
            heading = paragraph[3:].strip()
            for line in wrap_to_width(heading, f_section, d, body_max):
                d.text((MARGIN, y), line, fill=(20, 20, 20), font=f_section)
                bbox = d.textbbox((MARGIN, y), line, font=f_section)
                y = bbox[3] + line_gap_section
            y += 6
            continue

        is_monospace = paragraph.startswith("```") or paragraph.count("\n") >= 2 and any(
            c in paragraph for c in ["$", "  "]
        ) and "----" in paragraph
        font = f_mono if is_monospace else f_body
        gap = 4 if is_monospace else line_gap_body

        for raw_line in paragraph.split("\n"):
            if is_monospace:
                # No wrapping for mono blocks; truncate if too wide.
                d.text((MARGIN, y), raw_line, fill=(30, 30, 30), font=font)
                bbox = d.textbbox((MARGIN, y), raw_line, font=font)
                y = bbox[3] + gap
            else:
                for line in wrap_to_width(raw_line, font, d, body_max):
                    d.text((MARGIN, y), line, fill=(30, 30, 30), font=font)
                    bbox = d.textbbox((MARGIN, y), line, font=font)
                    y = bbox[3] + gap
        y += para_gap

        # Don't overflow into footer
        if y > PAGE_H - MARGIN - 100:
            break

    # Footer
    footer_y = PAGE_H - MARGIN - len(footer_lines) * 22 - 8
    d.line([(MARGIN, footer_y - 14), (PAGE_W - MARGIN, footer_y - 14)], fill=(180, 180, 180), width=1)
    fy = footer_y
    for line in footer_lines:
        d.text((MARGIN, fy), line, fill=(110, 110, 110), font=f_footer)
        fy += 22

    path = OUT / filename
    img.save(path)
    print("wrote", path)
    return path


# ---------- letters ----------

def make_eviction() -> None:
    body = """## TEN (10) DAY NOTICE TO PAY RENT OR SURRENDER POSSESSION

DATE OF NOTICE: April 28, 2026

TO: Maria Hernandez and all other occupants of 412 Decatur Street, Apt 3B, Brooklyn, NY 11233.

PLEASE TAKE NOTICE that you are hereby required to pay the rent of the above-described premises, now amounting to TWO THOUSAND EIGHT HUNDRED FIFTY AND 00/100 DOLLARS ($2,850.00), being for the months of MARCH and APRIL 2026, within ten (10) days from the date of service of this notice.

If you fail to pay the rent or surrender possession of the premises within ten (10) days, the undersigned will commence summary proceedings under Article 7 of the Real Property Actions and Proceedings Law (RPAPL) to recover possession of said premises.

DOCKET REFERENCE: LT-2026-04812-KI
PROPERTY OWNER: 412 Decatur Holdings LLC
MANAGING AGENT: Stoneway Property Management

Payment must be made by certified check or money order to Stoneway Property Management, P.O. Box 1280, Brooklyn, NY 11202.

If you wish to contest this notice, you have the right to consult an attorney. Free legal help is available through The Legal Aid Society of New York: 212-577-3300."""

    draw_letter(
        "eviction.png",
        [
            "STONEWAY PROPERTY MANAGEMENT LLC",
            "Managing agent for 412 Decatur Holdings LLC",
            "1180 Atlantic Avenue, Brooklyn, NY 11216  •  (718) 555-0117",
        ],
        body,
        [
            "This notice is a legal document. You should respond.",
            "Free legal help: lawhelp.org  •  Dial 211 for housing services",
        ],
        stamp="LEGAL NOTICE",
        bg_tint=(252, 250, 243),
    )


def make_snap() -> None:
    body = """## NOTICE OF SCHEDULED SNAP RECERTIFICATION INTERVIEW

Case Number: 4188-2026-A
Issued: May 5, 2026

Dear DESHAUN WILLIAMS,

Your SNAP (Supplemental Nutrition Assistance Program) benefits are scheduled to end on JUNE 30, 2026. To continue receiving benefits, you must complete a recertification interview and submit the required documents.

## YOUR INTERVIEW APPOINTMENT

Date: May 30, 2026
Time: 10:30 AM
By phone: 1-800-555-2911 (you will be called from this number — answer within 15 minutes).

## DOCUMENTS YOU MUST SUBMIT BY JUNE 5, 2026

1. Proof of all household income for the last 30 days (pay stubs, employer letter)
2. Proof of rent or mortgage (lease, rent receipt)
3. Photo ID for all household members 18 or older
4. Social Security cards for all household members
5. Proof of utility costs (gas, electric, water)

If you do not complete the interview AND submit documents by JUNE 5, 2026, your benefits will STOP on June 30, 2026.

If you need this notice in another language, call 1-877-555-7799. Interpretation is free."""

    draw_letter(
        "snap.png",
        [
            "COUNTY DEPARTMENT OF SOCIAL SERVICES",
            "Office of Temporary and Disability Assistance",
            "Recertification Unit  •  P.O. Box 2204, Albany, NY 12201",
        ],
        body,
        [
            "You have the right to an interpreter at no cost.",
            "Questions? Call 1-800-555-2911 or visit mybenefits.example.gov",
        ],
        bg_tint=(250, 252, 248),
    )


def make_nta() -> None:
    body = """## NOTICE TO APPEAR

In removal proceedings under section 240 of the Immigration and Nationality Act.

File No.: A 232-118-477
Date: April 14, 2026

TO: SAMUEL OYELARAN, Respondent

The Department of Homeland Security alleges that you:

1. Are not a citizen or national of the United States.
2. Are a native of NIGERIA and a citizen of NIGERIA.
3. Entered the United States at or near NEWARK, NJ on or about MARCH 02, 2024.
4. Were admitted as a nonimmigrant visitor with authorization to remain until SEPTEMBER 01, 2024.
5. Remained in the United States beyond September 01, 2024 without authorization.

YOU ARE ORDERED TO APPEAR before an Immigration Judge at Newark Immigration Court, 970 Broad Street, Suite 1200, Newark, NJ 07102 on JULY 22, 2026 at 9:00 AM to show why you should not be removed from the United States.

## YOUR RIGHTS

You have the right to be represented at no expense to the United States Government. A list of free or low-cost legal service providers is enclosed.

If you fail to appear, you may be ordered removed in your absence and a warrant for your arrest may be issued."""

    draw_letter(
        "nta.png",
        [
            "U.S. DEPARTMENT OF HOMELAND SECURITY",
            "U.S. Immigration and Customs Enforcement",
            "Form I-862  •  OMB No. 1653-0046",
        ],
        body,
        [
            "Free legal help: cliniclegal.org  •  immigrationadvocates.org/legaldirectory",
            "Do not miss your hearing. Failure to appear can result in deportation in absentia.",
        ],
        stamp="HEARING NOTICE",
        bg_tint=(247, 249, 253),
    )


def make_medical() -> None:
    body = """## STATEMENT OF ACCOUNT — PAST DUE

Patient: ANGELA CHEN
Account #: 88-4421-A
Visit dates: February 11 to 13, 2026
Statement date: May 1, 2026

Subtotal of services:        $9,501.00
Insurance adjustment:       -$5,800.00
Insurance payment:          -$1,200.00
BALANCE DUE:                 $2,501.00

PAYMENT IS PAST DUE. PLEASE REMIT WITHIN 30 DAYS (BY JUNE 1, 2026).

If the balance is not paid or arranged by JUNE 1, 2026, your account will be referred to a third-party collection agency. This may affect your credit.

## OPTIONS AVAILABLE TO YOU

- Apply for our Financial Assistance Program — many patients qualify for a full or partial discount.
- Set up an interest-free monthly payment plan as low as $50 per month.
- Request an itemized bill review for billing errors.

To discuss your bill, please call Patient Financial Services at 1-877-555-0820, Monday through Friday 8 AM to 7 PM. Spanish and Mandarin assistance available."""

    draw_letter(
        "medical.png",
        [
            "RIVERSIDE REGIONAL MEDICAL CENTER",
            "Patient Financial Services",
            "P.O. Box 7741, Riverside, CA 92513  •  1-877-555-0820",
        ],
        body,
        [
            "You may qualify for Financial Assistance. Ask before paying.",
            "Disputes: write to the address above within 30 days of this notice.",
        ],
        bg_tint=(254, 252, 248),
    )


def make_iep() -> None:
    body = """## NOTICE OF IEP TEAM MEETING

Student: JADEN BROOKS-MILLER     Grade: 4
School: Lincoln Elementary       Student ID: 7720-118-K
Date of Notice: May 6, 2026

Dear Parent or Guardian,

You are invited to attend an Individualized Education Program (IEP) team meeting to discuss your child's special education program.

## MEETING DETAILS

Date: Wednesday, May 27, 2026
Time: 3:30 PM to 4:30 PM
Location: Lincoln Elementary, Conference Room 204, 830 Maple Avenue, Detroit, MI 48202

You may also join by phone: 1-313-555-4400, code 7188#

## PURPOSE OF THIS MEETING

Annual IEP review, review of progress on current goals, and discuss services for the next school year.

## YOUR RIGHTS

You are an equal member of the IEP team. You have the right to bring an advocate or attorney at your own expense, request the meeting be rescheduled, receive interpretation services at no cost, request a copy of all evaluations before the meeting, and disagree with any part of the IEP and request mediation or a due process hearing.

To confirm attendance, request interpretation, or reschedule, contact Ms. Tanaka at 313-555-4288 by MAY 22, 2026."""

    draw_letter(
        "iep.png",
        [
            "DETROIT PUBLIC SCHOOLS — LINCOLN ELEMENTARY",
            "Office of Special Education Services",
            "830 Maple Avenue, Detroit, MI 48202  •  313-555-4288",
        ],
        body,
        [
            "Procedural Safeguards are available at any time on request.",
            "Federal IDEA rights apply to this meeting.",
        ],
        bg_tint=(248, 252, 254),
    )


def make_utility() -> None:
    body = """## FINAL NOTICE BEFORE DISCONNECTION

Account: 0428-118-9912
Service Address: 2814 Oak Ridge Drive, Cleveland, OH 44106
Issued: May 8, 2026

Dear ROBERT JOHNSON,

Our records show that your electric service account has a past-due balance.

Previous balance:        $487.42
Current month charges:   $112.30
TOTAL AMOUNT DUE:        $599.72

To avoid disconnection of your electric service, you must pay at least $487.42 (past-due balance) or arrange a payment plan by MAY 22, 2026.

If we do not receive payment or a signed payment agreement by 5:00 PM on May 22, 2026, your electric service will be disconnected on or after MAY 23, 2026.

## HELP IS AVAILABLE

The Home Energy Assistance Program (HEAP) and the Percentage of Income Payment Plan (PIPP Plus) can help reduce your monthly bill. You may qualify even if you were turned down before.

You cannot be disconnected if anyone in your home has a serious medical condition (doctor's note required within 30 days), is over 65 with a bill under $175, or is an infant under 12 months old.

Call Customer Assistance: 1-800-555-2240 (Spanish available, 24/7) before the deadline."""

    draw_letter(
        "utility.png",
        [
            "MIDWEST ELECTRIC & POWER",
            "Customer Assistance Office",
            "P.O. Box 5500, Cleveland, OH 44101  •  1-800-555-2240",
        ],
        body,
        [
            "You have the right to a payment plan. Call us before May 22, 2026.",
            "PUCO consumer hotline: 1-800-686-7826  •  energyhelp.example.org",
        ],
        stamp="SHUTOFF NOTICE",
        bg_tint=(254, 250, 245),
    )


if __name__ == "__main__":
    make_eviction()
    make_snap()
    make_nta()
    make_medical()
    make_iep()
    make_utility()
    print("\nAll demo letters written to", OUT)
