"""Aggregate analytics across all screened resumes."""
from __future__ import annotations

from collections import Counter

BUCKETS = [(0, 19), (20, 39), (40, 59), (60, 79), (80, 100)]


def build_insights(job: dict, candidates: list[dict]) -> dict:
    n = len(candidates)
    results = [c["result"] for c in candidates]
    scores = sorted(r["score"] for r in results)
    hist = [{"label": f"{a}–{b}", "count": sum(a <= s <= b for s in scores)} for a, b in BUCKETS]
    verdicts = Counter(r["verdict_key"] for r in results)
    gaps, related = Counter(), Counter()
    for r in results:
        for req in r["requirements"]:
            if req["status"] == "missing":
                gaps[req["skill"]] += 1
            elif req["status"] == "related":
                related[req["skill"]] += 1
    found = Counter(s for r in results for s in r["skills_found"])
    comp_keys = ["skills", "semantic", "experience", "education"]
    avg_comp = {k: round(sum(r["components"][k] for r in results) / n) if n else 0 for k in comp_keys}
    median = (scores[n // 2] if n % 2 else (scores[n // 2 - 1] + scores[n // 2]) / 2) if n else 0
    edu = Counter(r["education_level"] for r in results)
    return {
        "count": n,
        "avg_score": round(sum(scores) / n) if n else 0,
        "median_score": round(median) if n else 0,
        "avg_years": round(sum(r["years"] for r in results) / n, 1) if n else 0,
        "all_musts": sum(1 for r in results if r["skills_total"] and r["skills_matched"] == r["skills_total"]),
        "low_confidence": sum(1 for r in results if r["confidence"] != "high"),
        "histogram": hist,
        "verdicts": {k: verdicts.get(k, 0) for k in ("strong", "review", "low")},
        "gaps": [{"skill": k, "count": v} for k, v in gaps.most_common(8)],
        "related": [{"skill": k, "count": v} for k, v in related.most_common(5)],
        "top_skills": [{"skill": k, "count": v} for k, v in found.most_common(14)],
        "avg_components": avg_comp,
        "education": dict(edu),
        "engine": results[0]["engine"] if results else "",
    }
