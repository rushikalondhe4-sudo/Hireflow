"""Resume parsing helpers: privacy redaction, section split, experience and education."""
from __future__ import annotations

import datetime as dt
import re

# --------------------------------------------------------------------------- privacy
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(
    r"(?<![\w])(?:\+\d[\d\s().-]{7,}\d|(?:\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4})|(?:\d{5}[\s.-]?\d{5}))(?![\w])"
)
URL_RE = re.compile(r"(?:https?://|www\.)\S+|\b(?:linkedin|github)\.com/\S+", re.I)
PROTECTED_RE = re.compile(
    r"^[ \t]*(?:date of birth|d\.?o\.?b\.?|gender|sex|marital status|nationality|religion|caste|age|"
    r"father'?s name|mother'?s name)[ \t]*[:\-–].*$",
    re.I | re.M,
)


def redact(text: str, name: str = "") -> tuple[str, dict]:
    """Remove identifiers and protected-trait lines before matching.

    Masking identifiers is a privacy measure only; it is NOT treated as proof of fairness.
    """
    clean, protected = PROTECTED_RE.subn("", text)
    clean = EMAIL_RE.sub("[email]", clean)
    clean = URL_RE.sub("[link]", clean)
    clean = PHONE_RE.sub("[phone]", clean)
    tokens = [t for t in re.split(r"\s+", name.strip()) if len(t) >= 3 and t.isalpha()]
    if tokens:
        pat = re.compile(r"\b(?:" + "|".join(map(re.escape, tokens)) + r")\b", re.I)
        clean = pat.sub("[name]", clean)
        clean = re.sub(r"(?:\[name\][ \t]*)+", "[name] ", clean)
    clean = re.sub(r"\n{3,}", "\n\n", clean).strip()
    info = {
        "emails": clean.count("[email]"),
        "phones": clean.count("[phone]"),
        "links": clean.count("[link]"),
        "protected_lines_removed": protected,
    }
    return clean, info


# -------------------------------------------------------------------------- sections
HEADINGS = {
    "summary": ["summary", "profile", "objective", "career objective", "professional summary",
                "about me", "about"],
    "experience": ["experience", "work experience", "professional experience", "employment",
                   "employment history", "work history", "internship", "internships",
                   "internship experience"],
    "education": ["education", "academic background", "academics", "qualifications",
                  "educational qualification", "academic qualifications"],
    "skills": ["skills", "technical skills", "key skills", "core skills", "core competencies",
               "technologies", "tech stack"],
    "projects": ["projects", "academic projects", "personal projects", "key projects"],
    "certifications": ["certifications", "certificates", "courses", "training"],
    "achievements": ["achievements", "awards", "honors", "honours"],
}
HEADING_LOOKUP = {alias: sec for sec, aliases in HEADINGS.items() for alias in aliases}
INLINE_RE = re.compile(r"^\s*([A-Za-z &/]{3,40}?)\s*[:\-–—]\s+(.+)$")


def split_sections(text: str) -> dict[str, str]:
    buckets: dict[str, list[str]] = {"header": []}
    current = "header"
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            buckets[current].append("")
            continue
        bare = stripped.rstrip(":").strip().lower()
        if len(stripped) <= 40 and bare in HEADING_LOOKUP:
            current = HEADING_LOOKUP[bare]
            buckets.setdefault(current, [])
            continue
        m = INLINE_RE.match(stripped)
        if m and m.group(1).strip().lower() in HEADING_LOOKUP:
            current = HEADING_LOOKUP[m.group(1).strip().lower()]
            buckets.setdefault(current, []).append(m.group(2))
            continue
        buckets[current].append(line)
    out = {}
    for key, lines in buckets.items():
        body = "\n".join(lines).strip()
        if body:
            out[key] = body
    return out


# ---------------------------------------------------------------------- experience
_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4,
    "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9,
    "sept": 9, "september": 9, "oct": 10, "october": 10, "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}
DATE_RANGE_RE = re.compile(
    r"(?:(?P<sm>[A-Za-z]{3,9})\.?,?\s+)?(?P<sy>(?:19|20)\d{2})\s*(?:-|–|—|to|until|till)\s*"
    r"(?:(?:(?P<em>[A-Za-z]{3,9})\.?,?\s+)?(?P<ey>(?:19|20)\d{2})|"
    r"(?P<pres>present|current|now|ongoing|till date|to date|today))",
    re.I,
)
STATED_1 = re.compile(
    r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\.?\s*(?:of\s+)?(?:[A-Za-z/&\- ]{0,35}?)\bexperience\b", re.I)
STATED_2 = re.compile(
    r"\bexperience\b[^.\n]{0,25}?(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)", re.I)
EDU_WORDS = re.compile(
    r"\b(b\.?\s?tech|b\.?\s?sc|m\.?\s?sc|bachelor|master|diploma|degree|university|college|school|"
    r"polytechnic|m\.?tech|mba|phd|education|cgpa|gpa|graduat)", re.I)


def _month_index(year: int, month: str | None, default_month0: int) -> int:
    m = _MONTHS.get((month or "").lower().rstrip("."))
    return year * 12 + ((m - 1) if m else default_month0)


def _computed_months(text: str, today: dt.date) -> float:
    now = today.year * 12 + today.month - 1
    intervals = []
    for m in DATE_RANGE_RE.finditer(text):
        start = _month_index(int(m.group("sy")), m.group("sm"), 5)
        if m.group("pres"):
            end = now
        else:
            end = _month_index(int(m.group("ey")), m.group("em"), 5)
        end = min(end, now)
        if end > start:
            intervals.append((start, end))
    intervals.sort()
    merged: list[list[int]] = []
    for s, e in intervals:
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return float(sum(e - s for s, e in merged))


def estimate_years(text: str, sections: dict[str, str], today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    stated = 0.0
    for pat in (STATED_1, STATED_2):
        for m in pat.finditer(text):
            stated = max(stated, float(m.group(1)))
    if "experience" in sections:
        date_text = sections["experience"]
    elif set(sections) <= {"header"}:
        date_text = "\n".join(l for l in text.splitlines() if not EDU_WORDS.search(l))
    else:
        date_text = ""
    computed = round(_computed_months(date_text, today) / 12.0, 1)
    stated = min(stated, 45.0)
    years = max(stated, computed)
    return {
        "years": round(years, 1),
        "stated": stated,
        "from_dates": computed,
        "source": "stated in resume" if stated >= computed and stated > 0
        else ("employment dates" if computed > 0 else "not found"),
    }


# ----------------------------------------------------------------------- education
EDU_LABELS = {0: "Not detected", 1: "Diploma", 2: "Bachelor's", 3: "Master's", 4: "PhD"}
_EDU_PATTERNS = [
    (4, [re.compile(r"\bph\.?\s?d\b|\bdoctorate\b", re.I)]),
    (3, [re.compile(r"\bm\.?\s?tech\b|\bm\.?\s?sc\b|\bmba\b|\bmca\b|\bmaster'?s\b|"
                    r"\bmasters?\s+(?:of|in|degree)\b|\bpost[- ]?graduate\b", re.I),
         re.compile(r"\bM\.E\b|\bM\.S\b")]),
    (2, [re.compile(r"\bb\.?\s?tech\b|\bb\.?\s?sc\b|\bbca\b|\bbba\b|\bb\.?\s?com\b|"
                    r"\bbachelor'?s?\b|\bundergraduate\b", re.I),
         re.compile(r"\bB\.E\b|\bBE\b|\bB\.A\b")]),
    (1, [re.compile(r"\bdiploma\b|\bpolytechnic\b", re.I)]),
]


def detect_education(text: str, sections: dict[str, str]) -> int:
    scope = sections.get("education") or text
    for level, pats in _EDU_PATTERNS:
        if any(p.search(scope) for p in pats):
            return level
    return 0
