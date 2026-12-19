"""Skill detection and normalisation (dictionary + alias matching)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .skills_data import SKILLS

# A skill must not be glued to other word characters (so "java" does not match inside
# "javascript"), and '+', '#', '.' are treated as part of a token (c++, c#, node.js).
_LB = r"(?<![A-Za-z0-9_+#.])"
_LA = r"(?![A-Za-z0-9_+#])"


@dataclass(frozen=True)
class Span:
    skill: str
    start: int
    end: int
    text: str


def _compile(words, flags):
    words = sorted(set(words), key=len, reverse=True)
    if not words:
        return None
    return re.compile(_LB + "(" + "|".join(re.escape(w) for w in words) + ")" + _LA, flags)


class SkillLibrary:
    def __init__(self, skills=SKILLS):
        self.skills = {s["name"]: s for s in skills}
        names = set(self.skills)
        for s in skills:
            for ref in s["implies"] + s["related"]:
                if ref not in names:
                    raise ValueError(f"{s['name']} references unknown skill {ref}")

        self._norm: dict[str, str] = {}
        self._map_i: dict[str, str] = {}
        self._map_s: dict[str, str] = {}
        for s in skills:
            name = s["name"]
            self._norm[name.lower()] = name
            for a in s["aliases"]:
                if a.startswith("="):
                    a = a[1:]
                    self._map_s[a] = name
                else:
                    self._map_i[a.lower()] = name
                self._norm[a.lower()] = name
        self._re_i = _compile(self._map_i.keys(), re.I)
        self._re_s = _compile(self._map_s.keys(), 0)

        # transitive "implied by" index: Jest implies Testing -> sources_for(Testing) includes Jest
        implies = {n: set(s["implies"]) for n, s in self.skills.items()}
        self._implied_by: dict[str, set[str]] = {n: set() for n in self.skills}
        for n in self.skills:
            stack, seen = list(implies[n]), set()
            while stack:
                p = stack.pop()
                if p in seen:
                    continue
                seen.add(p)
                self._implied_by[p].add(n)
                stack.extend(implies.get(p, ()))

    # ------------------------------------------------------------------ lookup
    def normalize(self, term: str) -> tuple[str, bool]:
        key = re.sub(r"\s+", " ", term.strip().lower())
        if key in self._norm:
            return self._norm[key], True
        return term.strip(), False

    def sources_for(self, canonical: str) -> set[str]:
        return {canonical} | self._implied_by.get(canonical, set())

    def related_of(self, canonical: str) -> set[str]:
        return set(self.skills.get(canonical, {}).get("related", []))

    # --------------------------------------------------------------- detection
    def find(self, text: str) -> list[Span]:
        raw: list[Span] = []
        if self._re_i:
            for m in self._re_i.finditer(text):
                raw.append(Span(self._map_i[m.group(1).lower()], m.start(1), m.end(1), m.group(1)))
        if self._re_s:
            for m in self._re_s.finditer(text):
                raw.append(Span(self._map_s[m.group(1)], m.start(1), m.end(1), m.group(1)))
        raw.sort(key=lambda s: (s.start, -(s.end - s.start)))
        out, last_end = [], -1
        for s in raw:
            if s.start >= last_end:
                out.append(s)
                last_end = s.end
        return out

    @staticmethod
    def find_custom(text: str, term: str) -> list[Span]:
        term = term.strip()
        if not term:
            return []
        pat = re.compile(_LB + "(" + re.escape(term) + r"s?)" + _LA, re.I)
        return [Span(term, m.start(1), m.end(1), m.group(1)) for m in pat.finditer(text)]

    def catalog(self) -> list[dict]:
        return [
            {"name": s["name"], "category": s["category"],
             "aliases": [a.lstrip("=") for a in s["aliases"]],
             "implies": s["implies"], "related": s["related"]}
            for s in self.skills.values()
        ]


library = SkillLibrary()
