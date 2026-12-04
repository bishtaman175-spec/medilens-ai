import json
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .config import settings
from .database import Base, engine, get_db
from .models import User, Report
from .schemas import RegisterIn, LoginIn, TokenOut, ChatIn
from .security import hash_password, verify_password, create_access_token, current_user
from .ai_service import analyze_upload, answer_question

Base.metadata.create_all(bind=engine)
app = FastAPI(title="MediScan AI API", version="1.0.0",
              description="Educational multimodal medical report analysis prototype")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",")],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

ALLOWED = {"application/pdf","image/png","image/jpeg"}
MAX_BYTES = settings.max_upload_mb * 1024 * 1024

@app.get("/health")
def health():
    return {"status":"ok","service":"MediScan AI"}

@app.post("/auth/register", response_model=TokenOut)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(409, "An account with this email already exists.")
    user = User(email=email, full_name=payload.full_name.strip(),
                password_hash=hash_password(payload.password))
    db.add(user); db.commit(); db.refresh(user)
    return TokenOut(access_token=create_access_token(user.id), full_name=user.full_name)

@app.post("/auth/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    return TokenOut(access_token=create_access_token(user.id), full_name=user.full_name)

@app.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {"id":user.id,"email":user.email,"full_name":user.full_name}

@app.post("/reports/analyze")
async def create_analysis(file: UploadFile = File(...), user: User = Depends(current_user),
                          db: Session = Depends(get_db)):
    mime = file.content_type or ""
    if mime not in ALLOWED:
        raise HTTPException(415, "Upload a PDF, PNG, or JPEG file.")
    raw = await file.read()
    if not raw:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, f"File exceeds the {settings.max_upload_mb} MB limit.")
    try:
        result = analyze_upload(Path(file.filename or "report").name, mime, raw)
    except Exception as exc:
        raise HTTPException(502, f"AI analysis failed: {str(exc)}")
    record = Report(owner_id=user.id, filename=Path(file.filename or "report").name,
                    mime_type=mime, analysis_json=json.dumps(result))
    db.add(record); db.commit(); db.refresh(record)
    return {"id":record.id,"filename":record.filename,"created_at":record.created_at.isoformat(),
            "analysis":result}

@app.get("/reports")
def list_reports(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Report).filter(Report.owner_id == user.id).order_by(Report.created_at.desc()).all()
    return [{"id":r.id,"filename":r.filename,"created_at":r.created_at.isoformat(),
             "report_type":json.loads(r.analysis_json).get("report_type","Unknown")} for r in rows]

@app.get("/reports/{report_id}")
def get_report(report_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(Report).filter(Report.id == report_id, Report.owner_id == user.id).first()
    if not row:
        raise HTTPException(404, "Report not found.")
    return {"id":row.id,"filename":row.filename,"created_at":row.created_at.isoformat(),
            "analysis":json.loads(row.analysis_json)}

@app.delete("/reports/{report_id}")
def delete_report(report_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(Report).filter(Report.id == report_id, Report.owner_id == user.id).first()
    if not row:
        raise HTTPException(404, "Report not found.")
    db.delete(row); db.commit()
    return {"deleted":True}

@app.post("/reports/{report_id}/chat")
def report_chat(report_id: int, payload: ChatIn, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    row = db.query(Report).filter(Report.id == report_id, Report.owner_id == user.id).first()
    if not row:
        raise HTTPException(404, "Report not found.")
    try:
        answer = answer_question(json.loads(row.analysis_json), payload.question)
    except Exception as exc:
        raise HTTPException(502, f"Chat request failed: {str(exc)}")
    return {"answer":answer}
