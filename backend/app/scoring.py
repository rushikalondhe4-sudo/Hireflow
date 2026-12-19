"""Hybrid resume-to-job scoring: skills + semantic similarity + experience + education.

The score is an INDICATIVE comparison against the criteria entered, never a hiring
decision or a probability of success. Every number is traceable to evidence.
"""
from __future__ import annotations

import re

from .parser import (EDU_LABELS, detect_education, estimate_years, redact,
                     split_sections)
from .semantic import engine
from .skills import SkillLibrary, library

WEIGHTS = {"skills": 0.50, "semantic": 0.25, "experience": 0.15, "education": 0.10}
STRONG_AT, REVIEW_AT = 70, 40            # verdict thresholds (documented in README)
RELATED_CREDIT = 0.5                     # partial credit for adjacent skills
PREFERRED_WEIGHT = 0.5                   # nice-to-have skills count half as much
EDU_REQUIRED = {"any": 0, "diploma": 1, "bachelor": 2, "master": 3}
VERDICTS = {"strong": "Strong match", "review": "Review", "low": "Low match"}

DEFAULT_JOB = {
    "title": "Frontend Engineer",
    "must_have": ["react", "typescript", "javascript", "css", "testing", "rest api", "git", "accessibility"],
    "preferred": [],
    "min_years": 3,
    "education": "any",
    "jd_text": "",
}


def parse_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = re.split(r"[,;\n]", value)
    seen, out = set(), []
    for item in value:
        t = str(item).strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out


def normalize_job(job: dict) -> dict:
    return {
        "title": str(job.get("title", "")).strip(),
        "must_have": parse_list(job.get("must_have")),
        "preferred": parse_list(job.get("preferred")),
        "min_years": float(job.get("min_years") or 0),
        "education": job.get("education") if job.get("education") in EDU_REQUIRED else "any",
        "jd_text": str(job.get("jd_text", "")).strip(),
    }


def build_requirements(job: dict, lib: SkillLibrary = library) -> tuple[list[dict], bool]:
    must, auto = parse_list(job.get("must_have")), False
    if not must and job.get("jd_text"):
        must = list(dict.fromkeys(s.skill for s in lib.find(job["jd_text"])))
        auto = bool(must)
    reqs, seen = [], set()
    for kind, terms in (("must", must), ("preferred", parse_list(job.get("preferred")))):
        for t in terms:
            canon, known = lib.normalize(t)
            if canon.lower() in seen:
                continue
            seen.add(canon.lower())
            reqs.append({"term": t, "skill": canon, "known": known, "kind": kind})
    return reqs, auto


def sentence_around(text: str, s: int, e: int, width: int = 170) -> str:
    left = max(text.rfind("\n", 0, s), text.rfind(". ", 0, s))
    start = left + 1 if left >= 0 else 0
    ends = [i for i in (text.find("\n", e), text.find(". ", e)) if i != -1]
    end = min(ends) + 1 if ends else len(text)
    snippet = text[start:end].strip(" -•*\t\n")
    if len(snippet) > width:
        rel = s - start
        a = max(0, rel - width // 2)
        snippet = ("…" if a > 0 else "") + snippet[a:a + width].strip() + "…"
    return snippet


def _reference_text(job: dict, reqs: list[dict]) -> str:
    skills = ", ".join(r["skill"] for r in reqs)
    if job.get("jd_text"):
        return f"{job.get('title', '')}. {job['jd_text']}"
    return f"{job.get('title', '')}. Skills: {skills}."


def _format_checks(clean: str, sections: dict, red: dict, words: int) -> list[dict]:
    present = [s for s in ("experience", "education", "skills") if s in sections]
    has_metrics = bool(re.search(
        r"\d+\s*%|\$\s?\d|\b\d+x\b|\b\d{2,}\+?\s*(?:users|customers|projects|teams|clients|requests)\b", clean))
    return [
        {"label": "Contact details present", "ok": (red["emails"] + red["phones"]) > 0,
         "tip": "Add an email address or phone number."},
        {"label": "Standard section headings", "ok": len(present) >= 2,
         "tip": "Use headings such as Experience, Education and Skills."},
        {"label": "Enough detail (90+ words)", "ok": words >= 90, "tip": "Add 90+ words"},
        {"label": "Quantified achievements", "ok": has_metrics,
         "tip": "Add numbers (%, users, time saved) to show impact."},
        {"label": "Reasonable length (under 1,000 words)", "ok": words <= 1000,
         "tip": "Shorten to the most relevant 1–2 pages."},
    ]


def score_resume(job: dict, name: str, text: str, lib: SkillLibrary = library) -> dict:
    job = normalize_job(job)
    clean, red = redact(text, name)
    sections = split_sections(clean)
    words = len(re.findall(r"\b\w+\b", clean))
    spans = lib.find(clean)
    reqs, auto = build_requirements(job, lib)

    # ------------------------------------------------------------ requirements
    results, highlight = [], {}
    for r in reqs:
        if r["known"]:
            sources = lib.sources_for(r["skill"])
            hits = [s for s in spans if s.skill in sources]
            hits.sort(key=lambda s: (s.skill != r["skill"], s.start))
            related = lib.related_of(r["skill"])
            rel_hits = [] if hits else [s for s in spans if s.skill in related]
        else:
            hits = lib.find_custom(clean, r["term"])
            rel_hits = []
        item = {"skill": r["skill"], "kind": r["kind"], "status": "missing",
                "evidence": "", "matched_text": "", "via": ""}
        if hits:
            first = hits[0]
            item.update(status="matched", evidence=sentence_around(clean, first.start, first.end),
                        matched_text=first.text, via=first.skill if first.skill != r["skill"] else "")
            for h in hits:
                highlight[(h.start, h.end)] = r["skill"]
        elif rel_hits:
            first = rel_hits[0]
            item.update(status="related", evidence=sentence_around(clean, first.start, first.end),
                        matched_text=first.text,
                        via=", ".join(dict.fromkeys(h.skill for h in rel_hits)))
        results.append(item)

    num = den = 0.0
    for it in results:
        w = 1.0 if it["kind"] == "must" else PREFERRED_WEIGHT
        credit = 1.0 if it["status"] == "matched" else RELATED_CREDIT if it["status"] == "related" else 0.0
        num += w * credit
        den += w
    skills_score = num / den if den else 0.0
    musts = [i for i in results if i["kind"] == "must"] or results
    skills_matched = sum(1 for i in musts if i["status"] == "matched")

    # --------------------------------------------------------------- semantic
    sem = engine.score(clean, _reference_text(job, reqs))

    # ------------------------------------------------------------- experience
    exp = estimate_years(clean, sections)
    need = job["min_years"]
    exp_score = 1.0 if need <= 0 else min(1.0, exp["years"] / need)

    # -------------------------------------------------------------- education
    level = detect_education(clean, sections)
    required = EDU_REQUIRED[job["education"]]
    if required == 0 or level >= required:
        edu_score = 1.0
    elif level == required - 1 and level > 0:
        edu_score = 0.5
    else:
        edu_score = 0.0

    comps = {"skills": skills_score, "semantic": sem["value"],
             "experience": exp_score, "education": edu_score}
    total = round(100 * sum(WEIGHTS[k] * v for k, v in comps.items()))
    key = "strong" if total >= STRONG_AT else "review" if total >= REVIEW_AT else "low"

    # ----------------------------------------------- format health, confidence
    checks = _format_checks(clean, sections, red, words)
    fmt_score = round(100 * sum(c["ok"] for c in checks) / len(checks))
    warnings = []
    if words < 60:
        warnings.append(f"Very little text was extracted ({words} words). Results may be unreliable.")
    if set(sections) <= {"header"}:
        warnings.append("No standard section headings were found, so experience and education may be missed.")
    if not reqs:
        warnings.append("No job requirements were entered, so skills could not be compared.")
    if red["protected_lines_removed"]:
        warnings.append(f"{red['protected_lines_removed']} line(s) with personal attributes "
                        "(e.g. age, gender) were ignored for scoring.")
    confidence = "low" if words < 60 else "medium" if any("section" in w for w in warnings) else "high"

    # ------------------------------------------------------------ suggestions
    sugg = []
    title = job["title"] or "this role"
    if key == "strong":
        sugg.append({"title": "Prioritise for human review", "detail": f"Strong match for {title}", "tone": "good"})
    elif key == "review":
        sugg.append({"title": "Review manually", "detail": f"Partial match for {title}", "tone": "warn"})
    else:
        sugg.append({"title": "Low alignment", "detail": f"Few of the listed requirements for {title} were found", "tone": "bad"})
    for it in [i for i in musts if i["status"] == "missing"][:2]:
        sugg.append({"title": f"Add evidence for {it['skill']}", "detail": "Not found in the resume text", "tone": "warn"})
    for it in [i for i in results if i["status"] == "related"][:1]:
        sugg.append({"title": f"Make {it['skill']} explicit",
                     "detail": f"Related experience found ({it['via']})", "tone": "warn"})
    if need and exp["years"] < need:
        sugg.append({"title": "Experience below requirement",
                     "detail": f"{exp['years']:g} yrs found vs {need:g} yrs wanted", "tone": "warn"})
    for c in checks:
        if not c["ok"]:
            sugg.append({"title": "Fix resume format", "detail": c["tip"], "tone": "warn"})
            break

    ordered = sorted(highlight.items())
    return {
        "score": total, "verdict_key": key, "verdict": VERDICTS[key],
        "components": {k: round(100 * v) for k, v in comps.items()},
        "weights": WEIGHTS,
        "requirements": results,
        "auto_requirements": auto,
        "skills_matched": skills_matched, "skills_total": len(musts),
        "keyword_pct": round(100 * skills_matched / len(musts)) if musts else 0,
        "years": exp["years"], "years_detail": exp,
        "education_level": EDU_LABELS[level], "education_required": job["education"],
        "sections": [s for s in sections if s != "header"],
        "word_count": words,
        "skills_found": list(dict.fromkeys(s.skill for s in spans)),
        "display_text": clean,
        "spans": [{"start": a, "end": b, "skill": sk} for (a, b), sk in ordered],
        "format": {"score": fmt_score, "checks": checks},
        "suggestions": sugg, "warnings": warnings, "confidence": confidence,
        "redaction": red,
        "engine": sem["engine"], "semantic_raw": sem["raw"],
    }
