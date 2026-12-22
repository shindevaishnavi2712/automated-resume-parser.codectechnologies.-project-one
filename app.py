import os
import re
from datetime import datetime

import pdfplumber
from docx import Document
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

try:
    import spacy
    try:
        NLP = spacy.load("en_core_web_sm")
    except OSError:
        NLP = None
except ImportError:
    NLP = None

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf", "docx"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "resume_parser.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

db = SQLAlchemy(app)


class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, default="Not found")
    email = db.Column(db.String(150), nullable=True)
    phone = db.Column(db.String(40), nullable=True)
    skills = db.Column(db.Text, nullable=True)
    education = db.Column(db.Text, nullable=True)
    filename = db.Column(db.String(255), nullable=False)
    extracted_text = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


SKILL_KEYWORDS = [
    "python", "java", "c", "c++", "sql", "excel", "power bi", "tableau",
    "html", "css", "javascript", "flask", "django", "pandas", "numpy",
    "machine learning", "data analysis", "data visualization", "git", "github",
    "postgresql", "mysql", "mongodb", "spacy", "tensorflow", "keras"
]


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def extract_text(filepath):
    extension = filepath.rsplit(".", 1)[1].lower()
    if extension == "pdf":
        parts = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                parts.append(page.extract_text() or "")
        return "\n".join(parts)
    if extension == "docx":
        doc = Document(filepath)
        return "\n".join(p.text for p in doc.paragraphs)
    raise ValueError("Unsupported file type")


def parse_resume(text):
    clean_text = re.sub(r"\s+", " ", text).strip()

    # Email and phone are extracted using regular expressions.
    email_match = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", clean_text)
    phone_match = re.search(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)", clean_text)

    # Use spaCy for sentence processing when its English model is installed.
    # The app still works with rule-based extraction if the model is unavailable.
    if NLP:
        doc = NLP(clean_text)
        sentences = [sent.text.strip() for sent in doc.sents]
    else:
        sentences = re.split(r"(?<=[.!?])\s+", clean_text)

    # Simple first-line name heuristic; users can edit the result later if needed.
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    name = first_line[:150] if first_line else "Not found"
    if "@" in name or len(name.split()) > 5:
        name = "Not found"

    lower_text = clean_text.lower()
    found_skills = [skill for skill in SKILL_KEYWORDS if re.search(
        r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])", lower_text
    )]

    education_lines = []
    education_terms = ("education", "b.tech", "bachelor", "degree", "college",
                       "university", "diploma", "higher secondary", "12th", "10th",
                       "b.sc", "m.sc", "mba", "be ")
    for sentence in sentences:
        if any(term in sentence.lower() for term in education_terms):
            education_lines.append(sentence[:300])

    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "skills": ", ".join(found_skills),
        "education": " | ".join(education_lines[:5]),
    }


@app.route("/")
def index():
    candidates = Candidate.query.order_by(Candidate.created_at.desc()).all()
    return render_template("index.html", candidates=candidates)


@app.route("/upload", methods=["POST"])
def upload_resume():
    file = request.files.get("resume")
    if not file or not file.filename:
        flash("Please choose a PDF or DOCX resume.", "error")
        return redirect(url_for("index"))
    if not allowed_file(file.filename):
        flash("Only PDF and DOCX files are supported.", "error")
        return redirect(url_for("index"))

    filename = secure_filename(file.filename)
    # Avoid overwriting files with the same name.
    stem, ext = os.path.splitext(filename)
    filename = f"{stem}_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}{ext.lower()}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        extracted = extract_text(filepath)
        if not extracted.strip():
            raise ValueError("No readable text found. Scanned/image-only PDFs need OCR.")
        details = parse_resume(extracted)
        candidate = Candidate(
            name=details["name"],
            email=details["email"],
            phone=details["phone"],
            skills=details["skills"],
            education=details["education"],
            filename=filename,
            extracted_text=extracted
        )
        db.session.add(candidate)
        db.session.commit()
        flash("Resume parsed and saved successfully.", "success")
    except Exception as exc:
        db.session.rollback()
        if os.path.exists(filepath):
            os.remove(filepath)
        flash(f"Could not process this resume: {exc}", "error")

    return redirect(url_for("index"))


@app.route("/candidate/<int:candidate_id>")
def candidate_detail(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    return render_template("detail.html", candidate=candidate)


@app.route("/search")
def search():
    keyword = request.args.get("q", "").strip()
    if keyword:
        pattern = f"%{keyword}%"
        candidates = Candidate.query.filter(
            db.or_(
                Candidate.name.ilike(pattern),
                Candidate.email.ilike(pattern),
                Candidate.skills.ilike(pattern),
                Candidate.education.ilike(pattern)
            )
        ).order_by(Candidate.created_at.desc()).all()
    else:
        candidates = Candidate.query.order_by(Candidate.created_at.desc()).all()
    return render_template("index.html", candidates=candidates, query=keyword)


@app.route("/delete/<int:candidate_id>", methods=["POST"])
def delete_candidate(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], candidate.filename)
    db.session.delete(candidate)
    db.session.commit()
    if os.path.exists(filepath):
        os.remove(filepath)
    flash("Candidate record deleted.", "success")
    return redirect(url_for("index"))


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
