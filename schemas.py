from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List

class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    full_name: str

class Marker(BaseModel):
    test_name: str
    result: str
    unit: str = ""
    reference_range: str = ""
    status: str = "unclear"
    explanation: str = ""

class AnalysisOut(BaseModel):
    report_type: str = "Unknown"
    report_date: str = "Not visible"
    summary: str
    markers: List[Marker] = []
    key_observations: List[str] = []
    questions_for_clinician: List[str] = []
    limitations: List[str] = []
    disclaimer: str

class ChatIn(BaseModel):
    question: str = Field(min_length=2, max_length=1500)
