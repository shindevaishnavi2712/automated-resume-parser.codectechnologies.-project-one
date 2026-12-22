# Automated Resume Parser

A beginner-friendly Python web application that extracts candidate information from PDF and DOCX resumes, saves it in a database, and provides a searchable dashboard.

## Features

- Upload PDF and DOCX resumes
- Extract text using PDFPlumber and python-docx
- Detect email and phone using regular expressions
- Identify common skills using a configurable keyword list
- Find education-related lines
- Use spaCy sentence processing when the English model is installed
- Save candidate records and search them from a Flask dashboard
- View extracted text and delete records

## Technology stack

- Python
- Flask
- PDFPlumber
- spaCy (optional English model: `en_core_web_sm`)
- Flask-SQLAlchemy
- SQLite by default; PostgreSQL supported through `DATABASE_URL`
- HTML and CSS

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Create and activate a virtual environment (recommended).
4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Optional: install the spaCy English model:

   ```bash
   python -m spacy download en_core_web_sm
   ```

   The application still runs without this model and uses basic sentence splitting.

6. Start the app:

   ```bash
   python app.py
   ```

7. Open `http://127.0.0.1:5000` in your browser.

## PostgreSQL setup (optional)

Create a PostgreSQL database named `resume_parser`, then set the environment variable:

```bash
DATABASE_URL=postgresql+psycopg2://USERNAME:PASSWORD@localhost:5432/resume_parser
```

On Windows PowerShell:

```powershell
$env:DATABASE_URL="postgresql+psycopg2://USERNAME:PASSWORD@localhost:5432/resume_parser"
python app.py
```

On macOS/Linux:

```bash
export DATABASE_URL="postgresql+psycopg2://USERNAME:PASSWORD@localhost:5432/resume_parser"
python app.py
```

SQLite is used automatically when `DATABASE_URL` is not set.

## How it works

1. The user uploads a PDF or DOCX file through the Flask form.
2. PDFPlumber reads PDF pages; python-docx reads DOCX paragraphs.
3. Regular expressions identify email and phone numbers.
4. A keyword list identifies skills; education-related terms identify likely education lines.
5. spaCy can split text into sentences if its English model is installed.
6. SQLAlchemy saves extracted fields in the database.
7. The dashboard lists candidates and supports searching.

## Limitations and future improvements

- This is a learning/demo project, not a production hiring system.
- Extraction uses rules and keyword matching; it may miss information or misidentify a name.
- Scanned/image-only PDFs need OCR, which is not included.
- Resume layouts vary, so extracted fields should be reviewed by a person.
- Before real deployment, add authentication, file-size limits, malware scanning, stronger secret management, privacy/consent controls, and tests.
- Add a trained NER/model or configurable skill taxonomy for better extraction accuracy.

## GitHub upload

Create a public repository named `automated-resume-parser`, then upload the project files. Do not upload real resumes, `.env` files, database files, or private candidate data.
