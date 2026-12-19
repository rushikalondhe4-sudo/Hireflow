# About this project (Hireflow – Resume Screener and ATS Scorer)

Hireflow is a Seminar & Project Initiation prototype from the AI & Machine Learning department, Yashoda Technical Campus (Satara). It helps a recruiter compare resumes with a job's requirements and explains every score with evidence. It supports human screening; it never makes hiring decisions.

## Pages
- **Overview**: job title, must-have skills and minimum years; ATS score gauge; score-by-candidate chart; live resume scan with highlighted skills; keyword match; format health; suggestions.
- **Candidates**: role requirements (title, must-have skills, minimum years, education, nice-to-have skills, job description), ranked candidate table with search and verdict filter, CSV export, remove candidate.
- **Skills**: requirement coverage matrix across candidates, skills detected across resumes, searchable skill library (115 skills) with an alias normaliser.
- **Analysis**: one candidate's score breakdown and the resume sentence that proves each requirement. Recruiter view and Candidate feedback view.
- **Insights**: score distribution, verdict donut, common skill gaps, most detected skills, average components, responsible-use notes, delete-all-data.

## How scoring works
Score (0–100) = 50% skills match + 25% semantic similarity + 15% experience + 10% education.
- **Skills (50%)**: each must-have skill is Matched (full credit), Related (half credit, e.g. Vue when React is required) or Missing. Nice-to-have skills count half as much as must-haves. A tool can count as evidence for a broader skill (Jest counts as Testing; TypeScript counts as JavaScript). Skills are matched through an alias dictionary (ReactJS → React, k8s → Kubernetes).
- **Semantic similarity (25%)**: similarity between the resume text and the job description (or the requirement list). Default engine is TF-IDF cosine similarity (offline); Sentence-BERT is used automatically if sentence-transformers is installed.
- **Experience (15%)**: years found (stated years or employment date ranges, overlaps merged) divided by the minimum years, capped at 100%.
- **Education (10%)**: highest qualification detected (Diploma, Bachelor's, Master's, PhD) against the requirement; one level below gets half credit.
- **Verdicts**: 70 and above = Strong match; 40–69 = Review; below 40 = Low match. These are indicative groupings, not hiring decisions.

## Privacy and fairness design
- Names, emails, phone numbers, links and lines such as age, gender, date of birth, marital status or religion are masked or removed before scoring.
- Original uploaded files are never stored. Only the masked text and the scores are saved in a local SQLite database, and everything can be deleted from the Insights page.
- Masking identifiers is a privacy measure; it does not prove the system is free of bias. Weights and thresholds are design choices that have not been validated against real hiring outcomes.

## Technology
Python, FastAPI, SQLite, PyMuPDF (PDF), python-docx (DOCX), scikit-learn (TF-IDF), optional Sentence-BERT, plain HTML/CSS/JavaScript front end, Google Gemini API for this assistant.

## Known limitations
- Scanned or image-only resumes are not read (no OCR).
- Experience estimation can be wrong for unusual layouts; such resumes are flagged "check".
- The skill library is a fixed dictionary; unknown skills are matched as plain text only.
- The semantic score is a heuristic comparison of wording, not a judgement of ability.

## Possible future work
OCR for scanned resumes, a larger or learned skills taxonomy, validation against real recruiter decisions, bias audits, multi-job support, user accounts.
