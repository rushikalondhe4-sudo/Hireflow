import datetime as dt
import io
import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["HIREFLOW_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")
os.environ["SEMANTIC_BACKEND"] = "tfidf"

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.demo_data import DEMO  # noqa: E402
from backend.app.extract import ExtractionError, extract_text  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.parser import detect_education, estimate_years, redact, split_sections  # noqa: E402
from backend.app.scoring import DEFAULT_JOB, score_resume  # noqa: E402
from backend.app.skills import library  # noqa: E402


# ------------------------------------------------------------------ skills
def test_alias_normalisation():
    assert library.normalize("ReactJS") == ("React", True)
    assert library.normalize("k8s") == ("Kubernetes", True)
    assert library.normalize("a11y") == ("Accessibility", True)
    assert library.normalize("figma-ish") == ("figma-ish", False)


def test_java_not_matched_inside_javascript():
    found = [s.skill for s in library.find("I know JavaScript and Python")]
    assert "Java" not in found and "JavaScript" in found


def test_special_tokens():
    found = {s.skill for s in library.find("Built services in C++ and C#, plus Node.js APIs.")}
    assert {"C++", "C#", "Node.js"} <= found


def test_react_verb_is_not_a_skill():
    assert not [s for s in library.find("we react quickly to change") if s.skill == "React"]
    assert [s for s in library.find("Built apps in React.") if s.skill == "React"]


def test_tool_implies_broader_skill():
    assert "Jest" in library.sources_for("Testing")
    assert "TypeScript" in library.sources_for("JavaScript")
    assert "Next.js" in library.sources_for("JavaScript")  # transitive


# ------------------------------------------------------------------ parser
def test_redaction_masks_identifiers_and_protected_lines():
    text = "Priya Nair | priya@x.com | +1 555 210 4411\nGender: Female\nDate of Birth: 01/01/1999\nSkills: React"
    clean, info = redact(text, "Priya Nair")
    assert "priya@x.com" not in clean and "555" not in clean and "Female" not in clean
    assert "Priya" not in clean and "[email]" in clean and "[phone]" in clean
    assert info["protected_lines_removed"] == 2


def test_date_ranges_are_not_phones():
    clean, info = redact("Engineer, Acme — Mar 2020 to Apr 2024\n2016 - 2020", "")
    assert info["phones"] == 0 and "2020" in clean


def test_years_from_dates_merges_overlap():
    text = "Experience\nA — Jan 2018 to Dec 2020\nB — Jun 2019 to Jun 2021\n"
    yrs = estimate_years(text, split_sections(text), today=dt.date(2026, 1, 1))
    assert 3.4 <= yrs["years"] <= 3.6  # Jan 2018 .. Jun 2021 merged, not 5+


def test_education_levels():
    assert detect_education("B.Sc. Computer Science", {}) == 2
    assert detect_education("Diploma in Graphic Design", {}) == 1
    assert detect_education("M.Tech in AI", {}) == 3
    assert detect_education("Scrum Master certified", {}) == 0


# ----------------------------------------------------------------- scoring
def _scores():
    return {d["name"]: score_resume(DEFAULT_JOB, d["name"], d["text"]) for d in DEMO}


def test_demo_ordering_and_counts():
    s = _scores()
    assert s["Priya Nair"]["score"] > s["Marcus Webb"]["score"] > s["Elena Rossi"]["score"]
    assert (s["Priya Nair"]["skills_matched"], s["Priya Nair"]["skills_total"]) == (8, 8)
    assert s["Marcus Webb"]["skills_matched"] == 5
    assert s["Elena Rossi"]["skills_matched"] == 0
    assert s["Priya Nair"]["verdict_key"] == "strong" and s["Elena Rossi"]["verdict_key"] == "low"


def test_results_contain_evidence_and_no_identifiers():
    r = score_resume(DEFAULT_JOB, "Priya Nair", DEMO[0]["text"])
    assert all(x["evidence"] for x in r["requirements"] if x["status"] == "matched")
    assert "priya.nair@gmail.com" not in r["display_text"] and "[email]" in r["display_text"]
    assert all(0 <= v <= 100 for v in r["components"].values())


def test_related_skill_gets_partial_credit():
    job = dict(DEFAULT_JOB, must_have=["react"], min_years=0)
    r = score_resume(job, "X", "Skills\nVue, HTML, CSS and plenty of other frontend work for clients.\n" * 3)
    assert r["requirements"][0]["status"] == "related"
    assert r["components"]["skills"] == 50


def test_custom_skill_literal_match():
    job = dict(DEFAULT_JOB, must_have=["photoshop"], min_years=0)
    r = score_resume(job, "X", DEMO[2]["text"])
    assert r["requirements"][0]["status"] == "matched"


def test_empty_requirements_warn():
    r = score_resume(dict(DEFAULT_JOB, must_have=[]), "X", DEMO[0]["text"])
    assert any("No job requirements" in w for w in r["warnings"])


# --------------------------------------------------------------- extraction
def test_extract_txt_and_errors():
    assert "React" in extract_text("a.txt", b"Skills: React and TypeScript, plus plenty more text here.")
    with pytest.raises(ExtractionError):
        extract_text("a.exe", b"x")
    with pytest.raises(ExtractionError):
        extract_text("a.txt", b"")
    with pytest.raises(ExtractionError):
        extract_text("a.pdf", b"not really a pdf")
    with pytest.raises(ExtractionError):
        extract_text("a.docx", b"not really a docx")
    with pytest.raises(ExtractionError):
        extract_text("a.txt", b"short")


def _make_pdf(text):
    import pymupdf as fitz
    doc = fitz.open()
    doc.new_page().insert_textbox(fitz.Rect(50, 50, 545, 790), text, fontsize=10)
    return doc.tobytes()


def _make_docx(text):
    from docx import Document
    d = Document()
    for line in text.splitlines():
        d.add_paragraph(line)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def test_extract_pdf_docx_roundtrip():
    txt = DEMO[0]["text"]
    assert "TypeScript" in extract_text("p.pdf", _make_pdf(txt))
    assert "TypeScript" in extract_text("p.docx", _make_docx(txt))


def test_blank_pdf_reports_no_text():
    import pymupdf as fitz
    doc = fitz.open()
    doc.new_page()
    with pytest.raises(ExtractionError, match="No readable text"):
        extract_text("scan.pdf", doc.tobytes())


# --------------------------------------------------------------------- API
@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_seeded_state(client):
    s = client.get("/api/state").json()
    assert s["stats"]["screened"] == 3 and s["job"]["title"] == "Frontend Engineer"
    assert client.get("/api/health").json()["status"] == "ok"


def test_upload_file_and_text(client):
    r = client.post("/api/candidates", files={"file": ("ananya_k.pdf", _make_pdf(DEMO[0]["text"]), "application/pdf")})
    assert r.status_code == 201
    names = [c["name"] for c in r.json()["candidates"]]
    assert "Ananya K" in names
    r = client.post("/api/candidates", data={"name": "Pasted Person", "text": DEMO[1]["text"]})
    assert r.status_code == 201


def test_upload_errors(client):
    assert client.post("/api/candidates", data={"name": "x", "text": "hi"}).status_code == 422
    r = client.post("/api/candidates", files={"file": ("bad.exe", b"zzzz", "application/octet-stream")})
    assert r.status_code == 422 and "Unsupported" in r.json()["detail"]


def test_job_update_rescoring_and_validation(client):
    before = {c["id"]: c["result"]["score"] for c in client.get("/api/state").json()["candidates"]}
    job = dict(DEFAULT_JOB, must_have="python, flask", min_years=1)
    after = client.put("/api/job", json=job).json()
    assert after["job"]["must_have"] == ["python", "flask"]
    assert {c["id"]: c["result"]["score"] for c in after["candidates"]} != before
    assert client.put("/api/job", json=dict(job, min_years=-5)).status_code == 422
    assert client.put("/api/job", json=dict(job, education="phd")).status_code == 422


def test_delete_insights_and_skills(client):
    s = client.get("/api/state").json()
    cid = s["candidates"][0]["id"]
    assert client.delete(f"/api/candidates/{cid}").status_code == 200
    assert client.delete(f"/api/candidates/{cid}").status_code == 404
    ins = client.get("/api/insights").json()
    assert ins["count"] == len(client.get("/api/state").json()["candidates"])
    assert len(client.get("/api/skills").json()["skills"]) > 100
    assert client.delete("/api/candidates").json()["stats"]["screened"] == 0
    assert client.get("/api/insights").json()["count"] == 0
    assert client.post("/api/demo").json()["stats"]["screened"] == 3


def test_stored_text_is_redacted(client):
    from backend.app import db
    for c in db.list_candidates(with_text=True):
        assert "@" not in c["text"]


def test_frontend_pages_served(client):
    for p in ["overview", "candidates", "skills", "analysis", "insights"]:
        assert client.get(f"/{p}.html").status_code == 200
    assert client.get("/js/common.js").status_code == 200
