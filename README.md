# MediScan AI — Advanced Multimodal Medical Report Analyzer

An educational B.Tech project with Streamlit frontend, FastAPI backend, OpenAI multimodal report analysis, SQLite report history, JWT authentication, charts, report chatbot and PDF summary export.

> **Safety:** This is a student prototype, not a medical device. It does not diagnose, prescribe, or replace a qualified healthcare professional. AI can misread values. Use synthetic/demo data for presentations. Do not upload real patient data without informed consent, appropriate security, and institutional/legal review.

## 1. Features
- PDF, PNG and JPEG upload
- Multimodal analysis using OpenAI Responses API
- Structured JSON output for report type, date, markers, status, observations, limitations and clinician questions
- Lab-specific reference range interpretation when printed on the report
- User registration and login with hashed passwords and signed JWTs
- User-isolated report history (each account sees only its own records)
- Report-specific follow-up chatbot
- Interactive result table and Plotly chart
- Downloadable PDF summary
- Upload size/type validation and API error handling

## 2. Requirements
- Python 3.10 or newer
- OpenAI API key with access to a vision-capable model
- Internet connection
- Windows, macOS or Linux

## 3. Project structure
```text
MediScan_AI_Advanced/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── ai_service.py
│   │   └── main.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app.py
│   └── requirements.txt
│   └── .env.example
├── tests/
├── .gitignore
└── README.md
```

## 4. Setup on Windows (VS Code)

Open two terminals in the project root.

### Terminal 1 — Backend
```powershell
cd backend
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit `backend/.env` and set:
```env
OPENAI_API_KEY=your_real_api_key
OPENAI_MODEL=gpt-6.2-sol
SECRET_KEY=use-a-long-random-secret-value
DATABASE_URL=sqlite:///./mediscan.db
MAX_UPLOAD_MB=15
CORS_ORIGINS=http://localhost:8501
```
Start backend:
```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Backend docs: http://127.0.0.1:8000/docs
Health check: http://127.0.0.1:8000/health

### Terminal 2 — Frontend
From the project root:
```powershell
cd frontend
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```
Open the Streamlit URL shown in terminal (normally http://localhost:8501).

## 5. Setup on macOS/Linux

Backend:
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API key and a strong SECRET_KEY
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Frontend, in a second terminal from project root:
```bash
cd frontend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

## 6. How to use
1. Open the frontend URL.
2. Create an account using an email and password of at least 8 characters.
3. Sign in.
4. Upload a PDF or image report.
5. Select **Analyze report**.
6. Review extracted markers, explanations, chart, limitations and clinician questions.
7. Ask follow-up questions in the report chat.
8. Download the PDF summary or open the saved report from Report history.

## 7. API endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health |
| POST | `/auth/register` | Create user |
| POST | `/auth/login` | Login / JWT |
| GET | `/auth/me` | Current user |
| POST | `/reports/analyze` | Analyze uploaded report |
| GET | `/reports` | List own reports |
| GET | `/reports/{id}` | Read own report |
| DELETE | `/reports/{id}` | Delete own report |
| POST | `/reports/{id}/chat` | Ask report question |

Interactive API documentation is available at `/docs`.

## 8. Model configuration
The model name is configurable using `OPENAI_MODEL`. The example uses `gpt-6.2-sol`; use a vision-capable model that is enabled for your API project. The Responses API accepts PDF file inputs and image inputs. If your account does not have access to the configured model, set `OPENAI_MODEL` to an available compatible model.

## 9. Security and privacy limitations
- `.env` must never be committed to Git.
- Change the development `SECRET_KEY` before use.
- This local demo uses SQLite and does not encrypt database contents at rest.
- Report analysis JSON is stored in SQLite and remains until the user deletes it or the database is removed.
- Uploaded bytes are sent to the OpenAI API for processing; do not assume zero retention. Review applicable provider data controls and your organization's requirements.
- Use HTTPS, managed secrets, encryption at rest, audit logging, rate limiting, backups, access reviews and a production database before any real deployment.
- This demo is not HIPAA/GDPR compliant by virtue of using these components.

## 10. Troubleshooting
**401 / invalid API key:** Check `OPENAI_API_KEY` in `backend/.env`, then restart backend.

**Model not found / access denied:** Change `OPENAI_MODEL` to a vision-capable model available to your API account.

**Frontend cannot connect:** Ensure backend is running at port 8000 and `MEDISCAN_API_URL` points to it.

**Upload rejected:** Only PDF, PNG and JPEG are supported; default size limit is 15 MB.

**PDF is unreadable:** Use a clear, high-resolution scan. Image-only PDFs can be processed as PDF input; very faint or rotated pages may still be misread.

## 11. Academic extension ideas
- Add OCR comparison and confidence review
- Add clinician-reviewed reference interval catalogue with provenance
- Add FHIR interoperability in a controlled test environment
- Add role-based clinician/researcher accounts
- Add audit log and consent workflow
- Add multilingual explanations
- Add automated tests and deployment pipeline

## 12. Disclaimer
MediScan AI is an educational software demonstration. It is not intended to diagnose, prevent, monitor, predict, or treat any disease. It must not be used to make clinical decisions. All report values and interpretations must be checked against the original report and discussed with a qualified clinician.
